"""Automated tests for QuizArena backend, quiz generation, and multiplayer flow."""

from __future__ import annotations

import io
import json
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import server  # noqa: E402


class _FakeSocket:
    """In-memory socket replacement for testing QuizRequestHandler without OS ports."""

    def __init__(self, raw_request: bytes) -> None:
        self._rfile = io.BytesIO(raw_request)
        self._wfile = io.BytesIO()

    def makefile(self, mode: str, *args, **kwargs):
        return self._rfile if "r" in mode else self._wfile

    def sendall(self, data: bytes) -> None:
        self._wfile.write(data)

    def close(self) -> None:
        pass

    @property
    def raw_response(self) -> bytes:
        return self._wfile.getvalue()


class QuizGeneratorTests(unittest.TestCase):
    def test_build_wiki_questions_from_articles(self) -> None:
        articles = [
            {
                "title": "Black hole",
                "extract": (
                    "A black hole is a region of spacetime where gravity is so strong "
                    "that nothing can escape from it. In 1916 Karl Schwarzschild found the first solution."
                ),
            },
            {
                "title": "Neutron star",
                "extract": "A neutron star is the collapsed core of a massive supergiant star.",
            },
            {
                "title": "Supernova",
                "extract": "A supernova is a powerful and luminous explosion of a star.",
            },
            {
                "title": "Quasar",
                "extract": "A quasar is an extremely luminous active galactic nucleus.",
            },
        ]
        questions = server._build_wiki_questions_from_articles(articles, "Astrophysics", 4)
        self.assertGreaterEqual(len(questions), 3)
        for q in questions:
            self.assertEqual(len(q["options"]), 4)
            self.assertEqual(len(set(q["options"])), 4)
            self.assertIn(q["correct_index"], {0, 1, 2, 3})
            self.assertTrue(q["explanation"])

    def test_generate_quiz_fallback_matches_topic_and_count(self) -> None:
        with patch.object(server, "generate_via_wikipedia", side_effect=RuntimeError("offline")):
            quiz = server.generate_quiz("Python Programming", count=5, difficulty="medium")
        self.assertEqual(len(quiz["questions"]), 5)
        self.assertEqual(quiz["source"], "curated")
        # At least one Python question should rank near the top
        all_text = " ".join(q["question"].lower() for q in quiz["questions"])
        self.assertIn("python", all_text)


class MultiplayerRoomTests(unittest.TestCase):
    def _sample_quiz(self) -> dict:
        return {
            "topic": "Space",
            "difficulty": "medium",
            "source": "curated",
            "notice": "",
            "questions": [
                {
                    "id": "q_1",
                    "question": "Closest planet to the Sun?",
                    "options": ["Mercury", "Venus", "Earth", "Mars"],
                    "correct_index": 0,
                    "explanation": "Mercury orbits closest to the Sun.",
                },
                {
                    "id": "q_2",
                    "question": "Red Planet?",
                    "options": ["Jupiter", "Mars", "Saturn", "Neptune"],
                    "correct_index": 1,
                    "explanation": "Iron oxide gives Mars its reddish color.",
                },
            ],
        }

    def test_multiplayer_flow_hides_answers_until_reveal_and_reviews_wrong_ones(self) -> None:
        mgr = server.RoomManager()
        created = mgr.create_room("Alice", "🚀", self._sample_quiz(), time_per_question=20)
        code = created["code"]
        host_id, host_token = created["player_id"], created["token"]

        joined = mgr.join_room(code, "Bob", "⚡")
        guest_id, guest_token = joined["player_id"], joined["token"]

        # Non-host cannot start
        with self.assertRaises(PermissionError):
            mgr.start_room(code, guest_id, guest_token)

        active = mgr.start_room(code, host_id, host_token)
        self.assertEqual(active["status"], "active")
        # Security: correct_index must not leak during active question
        self.assertNotIn("correct_index", active["current_question"])
        self.assertNotIn("explanation", active["current_question"])

        # Host picks right (0), guest picks wrong (2) -> auto-reveals
        mgr.submit_answer(code, host_id, host_token, 0)
        revealed = mgr.submit_answer(code, guest_id, guest_token, 2)
        self.assertEqual(revealed["status"], "reveal")
        self.assertEqual(revealed["current_question"]["correct_index"], 0)
        self.assertIn("Mercury", revealed["current_question"]["explanation"])

        # Advance to Q2
        q2_state = mgr.next_step(code, host_id, host_token)
        self.assertEqual(q2_state["status"], "active")
        self.assertEqual(q2_state["current_index"], 1)

        # Host picks wrong (0), guest picks right (1)
        mgr.submit_answer(code, host_id, host_token, 0)
        mgr.submit_answer(code, guest_id, guest_token, 1)

        # Finish quiz
        mgr.next_step(code, host_id, host_token)

        host_final = mgr.get_room_state(code, host_id)
        guest_final = mgr.get_room_state(code, guest_id)
        self.assertEqual(host_final["status"], "finished")

        # Verify host review shows Q1 correct and Q2 wrong with correct answer
        self.assertTrue(host_final["review"][0]["is_correct"])
        self.assertFalse(host_final["review"][1]["is_correct"])
        self.assertEqual(host_final["review"][1]["selected_text"], "Jupiter")
        self.assertEqual(host_final["review"][1]["correct_text"], "Mars")

        # Verify guest review shows Q1 wrong with correct answer
        self.assertFalse(guest_final["review"][0]["is_correct"])
        self.assertEqual(guest_final["review"][0]["selected_text"], "Earth")
        self.assertEqual(guest_final["review"][0]["correct_text"], "Mercury")
        self.assertTrue(guest_final["review"][1]["is_correct"])

        # Rematch resets room to lobby with new topic
        rematched = mgr.rematch(code, host_id, host_token, self._sample_quiz())
        self.assertEqual(rematched["status"], "lobby")
        self.assertEqual(len(rematched["players"]), 2)
        self.assertTrue(all(p["score"] == 0 for p in rematched["players"]))

    def test_timeout_marks_unanswered_player_wrong_and_reveals(self) -> None:
        mgr = server.RoomManager()
        created = mgr.create_room("Solo", "🧠", self._sample_quiz(), time_per_question=1)
        code = created["code"]
        mgr.start_room(code, created["player_id"], created["token"])
        time.sleep(1.5)
        state = mgr.get_room_state(code, created["player_id"])
        self.assertEqual(state["status"], "reveal")
        self.assertFalse(state["viewer_answer"]["is_correct"])
        self.assertIsNone(state["viewer_answer"]["selected_index"])


class HttpHandlerTests(unittest.TestCase):
    def _dispatch(self, method: str, path: str, body: dict | None = None) -> tuple[int, str]:
        payload = json.dumps(body).encode("utf-8") if body is not None else b""
        headers = f"{method} {path} HTTP/1.1\r\nHost: localhost\r\n"
        if body is not None:
            headers += f"Content-Type: application/json\r\nContent-Length: {len(payload)}\r\n"
        raw = headers.encode("ascii") + b"\r\n" + payload
        sock = _FakeSocket(raw)

        # Suppress stderr request logs during test run
        with patch.object(server.QuizRequestHandler, "log_message", lambda *a, **kw: None):
            server.QuizRequestHandler(sock, ("127.0.0.1", 50000), None)

        raw_resp = sock.raw_response.decode("utf-8", errors="replace")
        head, _, resp_body = raw_resp.partition("\r\n\r\n")
        status_line = head.splitlines()[0]
        status_code = int(status_line.split()[1])
        return status_code, resp_body

    def test_static_homepage_and_api_lifecycle(self) -> None:
        status, html_body = self._dispatch("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("QuizArena", html_body)

        with patch.object(server, "generate_via_wikipedia", side_effect=RuntimeError("offline")):
            status, body = self._dispatch(
                "POST",
                "/api/rooms",
                {
                    "player_name": "HostPlayer",
                    "topic": "Science",
                    "count": 3,
                    "difficulty": "easy",
                    "time_per_question": 15,
                },
            )
        self.assertEqual(status, 201)
        created = json.loads(body)
        code = created["code"]

        status, join_body = self._dispatch(
            "POST",
            f"/api/rooms/{code}/join",
            {"player_name": "GuestPlayer", "avatar": "🦊"},
        )
        self.assertEqual(status, 200)
        joined = json.loads(join_body)
        self.assertEqual(joined["room"]["player_count"], 2)

        status, start_body = self._dispatch(
            "POST",
            f"/api/rooms/{code}/start",
            {"player_id": created["player_id"], "token": created["token"]},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(start_body)["status"], "active")


if __name__ == "__main__":
    unittest.main(verbosity=2)
