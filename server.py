"""QuizArena - Topic-based Quiz Generator & Real-time Multiplayer Challenge Server."""

from __future__ import annotations

import html
import json
import os
import queue
import random
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

# Curated fallback bank covering diverse topics for instant offline play
CURATED_BANK: list[dict[str, Any]] = [
    {
        "tags": ["science", "physics", "space", "astronomy", "universe", "planet"],
        "question": "Which planet in our solar system has the most confirmed moons?",
        "options": ["Jupiter", "Saturn", "Uranus", "Neptune"],
        "correct_index": 1,
        "explanation": "Saturn leads the solar system with over 140 confirmed moons, surpassing Jupiter.",
        "difficulty": "medium",
    },
    {
        "tags": ["science", "physics", "space", "astronomy", "light"],
        "question": "Approximately how long does light from the Sun take to reach Earth?",
        "options": ["8 seconds", "8 minutes", "8 hours", "80 minutes"],
        "correct_index": 1,
        "explanation": "Sunlight travels ~150 million km at 299,792 km/s, taking about 8 minutes and 20 seconds.",
        "difficulty": "easy",
    },
    {
        "tags": ["science", "physics", "energy", "quantum"],
        "question": "What particle is the fundamental quantum of electromagnetic radiation?",
        "options": ["Electron", "Gluon", "Photon", "Neutrino"],
        "correct_index": 2,
        "explanation": "A photon is the massless elementary particle that carries electromagnetic force and light.",
        "difficulty": "easy",
    },
    {
        "tags": ["science", "chemistry", "elements", "biology"],
        "question": "Which chemical element has the symbol 'Au' on the periodic table?",
        "options": ["Silver", "Aluminum", "Gold", "Argon"],
        "correct_index": 2,
        "explanation": "'Au' comes from the Latin word for gold, 'aurum'.",
        "difficulty": "easy",
    },
    {
        "tags": ["science", "biology", "human", "body", "medicine"],
        "question": "Which organelle is known as the powerhouse of the eukaryotic cell because it generates ATP?",
        "options": ["Ribosome", "Golgi apparatus", "Mitochondrion", "Lysosome"],
        "correct_index": 2,
        "explanation": "Mitochondria produce most of a cell's supply of adenosine triphosphate (ATP).",
        "difficulty": "easy",
    },
    {
        "tags": ["science", "biology", "dna", "genetics"],
        "question": "Which nitrogenous base is found in RNA instead of thymine (which is in DNA)?",
        "options": ["Cytosine", "Uracil", "Guanine", "Adenine"],
        "correct_index": 1,
        "explanation": "RNA uses uracil (U) to pair with adenine, whereas DNA uses thymine (T).",
        "difficulty": "medium",
    },
    {
        "tags": ["science", "physics", "relativity", "einstein"],
        "question": "What phenomenon causes a clock in a stronger gravitational field to tick more slowly?",
        "options": [
            "Quantum tunneling",
            "Gravitational time dilation",
            "Doppler blueshift",
            "Photoelectric effect",
        ],
        "correct_index": 1,
        "explanation": "General relativity predicts that time passes slower in deeper gravitational wells.",
        "difficulty": "medium",
    },
    {
        "tags": ["science", "chemistry", "water", "molecules"],
        "question": "What type of bond holds the two hydrogen atoms to the oxygen atom within a single water molecule?",
        "options": ["Ionic bond", "Polar covalent bond", "Metallic bond", "Van der Waals force"],
        "correct_index": 1,
        "explanation": "Oxygen and hydrogen share electrons unequally, forming polar covalent bonds.",
        "difficulty": "medium",
    },
    {
        "tags": ["python", "programming", "coding", "software", "tech", "computer"],
        "question": "In Python, which keyword is used to define a generator function that yields values lazily?",
        "options": ["return", "async", "yield", "lambda"],
        "correct_index": 2,
        "explanation": "A function containing 'yield' becomes a generator that produces items on demand.",
        "difficulty": "easy",
    },
    {
        "tags": ["python", "programming", "coding", "software", "tech", "data"],
        "question": "Which built-in Python data structure is immutable and preserves insertion order?",
        "options": ["list", "set", "tuple", "dict"],
        "correct_index": 2,
        "explanation": "A tuple is an ordered, immutable sequence in Python.",
        "difficulty": "easy",
    },
    {
        "tags": ["python", "programming", "algorithms", "computer", "tech"],
        "question": "What is the average-case time complexity of looking up a key in a Python dictionary (hash table)?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
        "correct_index": 0,
        "explanation": "Hash table lookups take constant O(1) time on average.",
        "difficulty": "medium",
    },
    {
        "tags": ["programming", "web", "javascript", "http", "tech", "software"],
        "question": "Which HTTP status code indicates that a request succeeded and a new resource was created?",
        "options": ["200 OK", "201 Created", "204 No Content", "301 Moved Permanently"],
        "correct_index": 1,
        "explanation": "HTTP 201 Created means the request was fulfilled and resulted in a new resource.",
        "difficulty": "medium",
    },
    {
        "tags": ["programming", "git", "software", "tech", "devops"],
        "question": "Which Git command creates a new commit that undoes the changes of a specific earlier commit without rewriting history?",
        "options": ["git reset", "git rebase", "git revert", "git cherry-pick"],
        "correct_index": 2,
        "explanation": "'git revert' safely adds a new inverse commit rather than altering existing commit history.",
        "difficulty": "medium",
    },
    {
        "tags": ["programming", "ai", "machine learning", "tech", "data"],
        "question": "In neural networks, what does the 'ReLU' activation function output for negative inputs?",
        "options": ["-1", "0", "The input squared", "1"],
        "correct_index": 1,
        "explanation": "ReLU(x) = max(0, x), so any negative input becomes 0.",
        "difficulty": "medium",
    },
    {
        "tags": ["history", "world", "ancient", "civilization", "war"],
        "question": "In what year did the Berlin Wall fall, marking a pivotal moment toward the end of the Cold War?",
        "options": ["1985", "1989", "1991", "1993"],
        "correct_index": 1,
        "explanation": "The Berlin Wall opened on November 9, 1989.",
        "difficulty": "easy",
    },
    {
        "tags": ["history", "ancient", "rome", "egypt", "world"],
        "question": "Which ancient wonder was located in the Egyptian city of Alexandria to guide sailors?",
        "options": [
            "Colossus of Rhodes",
            "Hanging Gardens",
            "Lighthouse of Alexandria",
            "Temple of Artemis",
        ],
        "correct_index": 2,
        "explanation": "The Pharos (Lighthouse) of Alexandria stood on the island of Pharos in Egypt.",
        "difficulty": "easy",
    },
    {
        "tags": ["history", "renaissance", "printing", "europe"],
        "question": "Who introduced mechanical movable-type printing to Europe around 1440?",
        "options": ["Johannes Gutenberg", "Galileo Galilei", "Leonardo da Vinci", "Martin Luther"],
        "correct_index": 0,
        "explanation": "Johannes Gutenberg's printing press revolutionized the spread of knowledge in Europe.",
        "difficulty": "easy",
    },
    {
        "tags": ["geography", "world", "countries", "earth", "rivers"],
        "question": "Which country has the longest total coastline in the world?",
        "options": ["Russia", "Indonesia", "Canada", "Australia"],
        "correct_index": 2,
        "explanation": "Canada's coastline stretches over 202,080 km, the longest of any country.",
        "difficulty": "medium",
    },
    {
        "tags": ["geography", "world", "mountains", "earth"],
        "question": "Which mountain range separates Europe from Asia?",
        "options": ["Alps", "Carpathians", "Ural Mountains", "Pyrenees"],
        "correct_index": 2,
        "explanation": "The Ural Mountains run north-to-south through western Russia, forming a traditional boundary.",
        "difficulty": "easy",
    },
    {
        "tags": ["geography", "oceans", "earth", "water"],
        "question": "What is the deepest known point in Earth's oceans?",
        "options": ["Java Trench", "Puerto Rico Trench", "Challenger Deep", "Tonga Trench"],
        "correct_index": 2,
        "explanation": "Challenger Deep in the Mariana Trench reaches nearly 11,000 meters deep.",
        "difficulty": "easy",
    },
    {
        "tags": ["movies", "pop culture", "cinema", "music", "entertainment"],
        "question": "Which 2019 South Korean film became the first non-English language movie to win the Academy Award for Best Picture?",
        "options": ["Oldboy", "Minari", "Parasite", "Train to Busan"],
        "correct_index": 2,
        "explanation": "Bong Joon-ho's 'Parasite' won four Oscars at the 92nd Academy Awards, including Best Picture.",
        "difficulty": "easy",
    },
    {
        "tags": ["movies", "music", "pop culture", "animation"],
        "question": "Which Studio Ghibli film features the spirit world bathhouse run by Yubaba?",
        "options": [
            "My Neighbor Totoro",
            "Howl's Moving Castle",
            "Spirited Away",
            "Princess Mononoke",
        ],
        "correct_index": 2,
        "explanation": "In Hayao Miyazaki's 'Spirited Away' (2001), Chihiro works at Yubaba's bathhouse.",
        "difficulty": "easy",
    },
    {
        "tags": ["math", "mathematics", "numbers", "geometry", "logic"],
        "question": "What is the only even prime number?",
        "options": ["0", "2", "4", "6"],
        "correct_index": 1,
        "explanation": "2 is divisible only by 1 and itself; every larger even number is divisible by 2.",
        "difficulty": "easy",
    },
    {
        "tags": ["math", "mathematics", "geometry", "calculus"],
        "question": "What is the sum of the interior angles of any Euclidean triangle?",
        "options": ["90 degrees", "180 degrees", "270 degrees", "360 degrees"],
        "correct_index": 1,
        "explanation": "In flat Euclidean geometry, a triangle's three interior angles always add up to 180 degrees.",
        "difficulty": "easy",
    },
    {
        "tags": ["literature", "books", "writing", "english"],
        "question": "Who wrote the dystopian novel '1984'?",
        "options": ["Aldous Huxley", "Ray Bradbury", "George Orwell", "H.G. Wells"],
        "correct_index": 2,
        "explanation": "George Orwell published 'Nineteen Eighty-Four' in 1949.",
        "difficulty": "easy",
    },
    {
        "tags": ["sports", "olympics", "football", "games"],
        "question": "How many players from one team are on the field at the start of a standard soccer (association football) match?",
        "options": ["9", "10", "11", "12"],
        "correct_index": 2,
        "explanation": "Each soccer team fields 11 players, including the goalkeeper.",
        "difficulty": "easy",
    },
]


def normalize_questions(raw_questions: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    """Validate, sanitize, and shuffle answer positions cleanly."""
    cleaned: list[dict[str, Any]] = []
    seen_q: set[str] = set()

    for item in raw_questions:
        q_text = str(item.get("question", "")).strip()
        options = [str(opt).strip() for opt in item.get("options", []) if str(opt).strip()]
        if not q_text or len(options) < 4:
            continue
        options = options[:4]
        try:
            correct_idx = int(item.get("correct_index", 0))
        except (TypeError, ValueError):
            continue
        if not (0 <= correct_idx < len(options)):
            continue
        key = q_text.lower()
        if key in seen_q:
            continue
        seen_q.add(key)

        correct_text = options[correct_idx]
        # Ensure 4 unique option strings
        if len(set(options)) < 4:
            continue

        # Shuffle options so correct answer isn't stuck in one slot
        indexed = list(enumerate(options))
        random.shuffle(indexed)
        shuffled_options = [opt for _, opt in indexed]
        new_correct_index = shuffled_options.index(correct_text)

        cleaned.append(
            {
                "id": f"q_{len(cleaned) + 1}",
                "question": q_text,
                "options": shuffled_options,
                "correct_index": new_correct_index,
                "explanation": str(item.get("explanation", "")).strip()
                or f"The correct answer is: {correct_text}.",
            }
        )
        if len(cleaned) >= count:
            break

    return cleaned


def generate_via_gemini(
    topic: str, count: int, difficulty: str, api_key: str
) -> list[dict[str, Any]]:
    """Generate custom quiz questions using Google Gemini REST API."""
    prompt = (
        f"Create {count} high-quality {difficulty}-difficulty multiple-choice quiz questions "
        f"about the topic: \"{topic}\".\n"
        "Return ONLY valid JSON (no markdown fences) as an array of objects. "
        "Each object must have:\n"
        '  "question": string (clear, self-contained question),\n'
        '  "options": array of exactly 4 distinct plausible strings,\n'
        '  "correct_index": integer 0..3 pointing to the right option,\n'
        '  "explanation": concise 1-sentence explanation of why the answer is correct.'
    )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={urllib.parse.quote(api_key)}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json",
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
    parsed = json.loads(text)
    if isinstance(parsed, dict) and "questions" in parsed:
        parsed = parsed["questions"]
    if not isinstance(parsed, list):
        raise ValueError("Unexpected Gemini JSON shape")
    return normalize_questions(parsed, count)


def _http_get_json(url: str, timeout: float = 8.0) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "QuizArena/1.0 (Educational Quiz App)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _clean_wiki_text(text: str) -> str:
    text = html.unescape(text)
    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _build_wiki_questions_from_articles(
    articles: list[dict[str, str]], topic: str, count: int
) -> list[dict[str, Any]]:
    """Convert fetched Wikipedia article summaries into genuine MCQ items."""
    questions: list[dict[str, Any]] = []
    all_titles = [a["title"] for a in articles if a.get("title")]

    # Pattern 1: "Which concept/entity is described as: <definition>?"
    for idx, art in enumerate(articles):
        title = art["title"]
        extract = _clean_wiki_text(art["extract"])
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", extract) if len(s.strip()) > 25]
        if not sentences:
            continue

        # Build a clean clue by masking the article title inside the first informative sentence
        first_sentence = sentences[0]
        clue = re.sub(
            re.escape(title),
            "_____",
            first_sentence,
            flags=re.IGNORECASE,
        )
        # Also mask partial first word if multi-word title leaked
        if "_____" not in clue and len(sentences) > 1:
            clue = re.sub(re.escape(title), "_____", sentences[1], flags=re.IGNORECASE)

        if "_____" not in clue:
            clue = f"Which {topic} subject is described here: {first_sentence}"
            # Avoid giving the title away directly in the prompt
            if title.lower() in clue.lower():
                clue = re.sub(re.escape(title), "[this subject]", clue, flags=re.IGNORECASE)
        else:
            clue = f"Fill in the blank related to {topic}: \"{clue}\""

        distractors = [t for t in all_titles if t.lower() != title.lower()]
        random.shuffle(distractors)
        if len(distractors) < 3:
            continue

        options = [title] + distractors[:3]
        questions.append(
            {
                "question": clue,
                "options": options,
                "correct_index": 0,
                "explanation": first_sentence,
            }
        )

        # Pattern 2: Extract a year-based question if a clear 4-digit historical year appears
        for sent in sentences[1:4]:
            year_match = re.search(r"\b(1[0-9]{3}|20[0-2][0-9])\b", sent)
            if year_match and len(sent) < 220:
                year_val = int(year_match.group(1))
                masked_sent = sent.replace(str(year_val), "____", 1)
                offsets = [-12, -5, -2, 3, 7, 14]
                random.shuffle(offsets)
                fake_years = []
                for off in offsets:
                    cand = year_val + off
                    if 1000 <= cand <= 2026 and cand != year_val and str(cand) not in fake_years:
                        fake_years.append(str(cand))
                    if len(fake_years) == 3:
                        break
                if len(fake_years) == 3:
                    questions.append(
                        {
                            "question": f"Regarding {title}, which year completes this fact? \"{masked_sent}\"",
                            "options": [str(year_val)] + fake_years,
                            "correct_index": 0,
                            "explanation": sent,
                        }
                    )
                break

        if len(questions) >= count * 2:
            break

    return normalize_questions(questions, count)


def generate_via_wikipedia(topic: str, count: int) -> list[dict[str, Any]]:
    """Search Wikipedia for the topic and synthesize factual multiple-choice questions."""
    search_url = (
        "https://en.wikipedia.org/w/api.php?"
        + urllib.parse.urlencode(
            {
                "action": "query",
                "list": "search",
                "srsearch": topic,
                "srlimit": min(max(count + 4, 8), 14),
                "format": "json",
            }
        )
    )
    search_data = _http_get_json(search_url)
    hits = search_data.get("query", {}).get("search", [])
    titles = [h["title"] for h in hits if "(disambiguation)" not in h.get("title", "").lower()]
    if len(titles) < 4:
        return []

    extract_url = (
        "https://en.wikipedia.org/w/api.php?"
        + urllib.parse.urlencode(
            {
                "action": "query",
                "prop": "extracts",
                "exintro": "1",
                "explaintext": "1",
                "exsentences": "4",
                "titles": "|".join(titles[:12]),
                "format": "json",
            }
        )
    )
    extract_data = _http_get_json(extract_url)
    pages = extract_data.get("query", {}).get("pages", {}).values()
    articles = [
        {"title": p["title"], "extract": p["extract"]}
        for p in pages
        if p.get("title") and p.get("extract") and len(p["extract"]) > 60
    ]
    if len(articles) < 4:
        return []

    return _build_wiki_questions_from_articles(articles, topic, count)


def generate_via_curated_fallback(
    topic: str, count: int, difficulty: str
) -> list[dict[str, Any]]:
    """Select topic-relevant questions from the built-in curated bank."""
    tokens = [t for t in re.findall(r"[a-z0-9]+", topic.lower()) if len(t) > 2]

    def score_item(item: dict[str, Any]) -> tuple[int, int, float]:
        haystack = " ".join(item["tags"]) + " " + item["question"].lower()
        tag_hits = sum(2 if tok in item["tags"] else (1 if tok in haystack else 0) for tok in tokens)
        diff_match = 1 if item.get("difficulty") == difficulty else 0
        return (tag_hits, diff_match, random.random())

    ranked = sorted(CURATED_BANK, key=score_item, reverse=True)
    return normalize_questions(ranked, count)


def generate_quiz(
    topic: str,
    count: int = 5,
    difficulty: str = "medium",
    api_key: str | None = None,
) -> dict[str, Any]:
    """Generate a quiz for any topic using Gemini AI -> Wikipedia -> Curated fallback."""
    clean_topic = topic.strip() or "General Knowledge"
    count = max(3, min(15, int(count)))
    difficulty = difficulty.lower() if difficulty.lower() in {"easy", "medium", "hard"} else "medium"
    effective_key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()

    questions: list[dict[str, Any]] = []
    source = "curated"
    notice = ""

    if effective_key:
        try:
            questions = generate_via_gemini(clean_topic, count, difficulty, effective_key)
            if questions:
                source = "gemini_ai"
        except Exception as exc:  # noqa: BLE001
            notice = f"Gemini AI unavailable ({exc}); fell back to live knowledge generator."

    if len(questions) < count:
        try:
            wiki_qs = generate_via_wikipedia(clean_topic, count)
            if len(wiki_qs) >= min(count, 3):
                questions = wiki_qs
                source = "wikipedia"
        except Exception:  # noqa: BLE001
            if not notice:
                notice = "Online topic lookup unavailable; using built-in curated question bank."

    if len(questions) < count:
        fallback_qs = generate_via_curated_fallback(clean_topic, count, difficulty)
        existing_texts = {q["question"] for q in questions}
        for fq in fallback_qs:
            if fq["question"] not in existing_texts:
                questions.append(fq)
            if len(questions) >= count:
                break
        if source != "wikipedia" and source != "gemini_ai":
            source = "curated"

    # Re-index IDs cleanly
    for idx, q in enumerate(questions):
        q["id"] = f"q_{idx + 1}"

    return {
        "topic": clean_topic,
        "difficulty": difficulty,
        "source": source,
        "notice": notice,
        "questions": questions[:count],
    }


class RoomManager:
    """Thread-safe in-memory multiplayer challenge room coordinator with SSE broadcasts."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._rooms: dict[str, dict[str, Any]] = {}
        self._timers: dict[str, threading.Timer] = {}

    def _new_code(self) -> str:
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        while True:
            code = "".join(secrets.choice(alphabet) for _ in range(6))
            if code not in self._rooms:
                return code

    def create_room(
        self,
        host_name: str,
        avatar: str,
        quiz_data: dict[str, Any],
        time_per_question: int = 20,
        mode: str = "multiplayer",
    ) -> dict[str, Any]:
        with self._lock:
            code = self._new_code()
            player_id = secrets.token_hex(6)
            token = secrets.token_hex(12)
            clean_name = (host_name or "Player 1").strip()[:24]
            room = {
                "code": code,
                "mode": mode,
                "topic": quiz_data["topic"],
                "difficulty": quiz_data["difficulty"],
                "source": quiz_data["source"],
                "notice": quiz_data.get("notice", ""),
                "time_per_question": max(0, min(90, int(time_per_question))),
                "status": "lobby",  # lobby | active | reveal | finished
                "host_id": player_id,
                "questions": quiz_data["questions"],
                "current_index": -1,
                "question_started_at": 0.0,
                "players": {
                    player_id: {
                        "id": player_id,
                        "token": token,
                        "name": clean_name,
                        "avatar": avatar or "🚀",
                        "score": 0,
                        "streak": 0,
                        "best_streak": 0,
                        "answers": {},  # q_index -> {selected, is_correct, points, elapsed}
                    }
                },
                "subscribers": [],  # list[queue.Queue]
                "created_at": time.time(),
            }
            self._rooms[code] = room
            return {
                "code": code,
                "player_id": player_id,
                "token": token,
                "room": self._serialize_room_locked(room, player_id),
            }

    def join_room(self, code: str, player_name: str, avatar: str) -> dict[str, Any]:
        with self._lock:
            room = self._get_room_locked(code)
            if room["status"] != "lobby":
                raise ValueError("Challenge has already started. Ask the host for a rematch.")
            if len(room["players"]) >= 20:
                raise ValueError("Room is full (maximum 20 players).")

            clean_name = (player_name or "Challenger").strip()[:24]
            existing_names = {p["name"].lower() for p in room["players"].values()}
            if clean_name.lower() in existing_names:
                suffix = len(room["players"]) + 1
                clean_name = f"{clean_name[:20]} #{suffix}"

            player_id = secrets.token_hex(6)
            token = secrets.token_hex(12)
            room["players"][player_id] = {
                "id": player_id,
                "token": token,
                "name": clean_name,
                "avatar": avatar or "⚡",
                "score": 0,
                "streak": 0,
                "best_streak": 0,
                "answers": {},
            }
            self._broadcast_locked(room, "lobby_update")
            return {
                "code": room["code"],
                "player_id": player_id,
                "token": token,
                "room": self._serialize_room_locked(room, player_id),
            }

    def get_room_state(self, code: str, player_id: str | None = None) -> dict[str, Any]:
        with self._lock:
            room = self._get_room_locked(code)
            return self._serialize_room_locked(room, player_id)

    def start_room(self, code: str, player_id: str, token: str) -> dict[str, Any]:
        with self._lock:
            room = self._get_room_locked(code)
            self._require_host_locked(room, player_id, token)
            if room["status"] != "lobby":
                raise ValueError("Challenge is already underway.")
            self._advance_to_question_locked(room, 0)
            return self._serialize_room_locked(room, player_id)

    def submit_answer(
        self, code: str, player_id: str, token: str, selected_index: int
    ) -> dict[str, Any]:
        with self._lock:
            room = self._get_room_locked(code)
            player = self._require_player_locked(room, player_id, token)
            if room["status"] != "active":
                raise ValueError("No active question right now.")

            q_idx = room["current_index"]
            if q_idx in player["answers"]:
                return self._serialize_room_locked(room, player_id)

            question = room["questions"][q_idx]
            if not (0 <= selected_index < len(question["options"])):
                raise ValueError("Invalid answer choice.")

            elapsed = max(0.0, time.time() - room["question_started_at"])
            is_correct = selected_index == question["correct_index"]
            points = 0
            if is_correct:
                limit = room["time_per_question"] or 20
                ratio = max(0.0, 1.0 - (elapsed / max(limit, 1)))
                streak_bonus = min(player["streak"] * 100, 300)
                points = int(1000 + round(500 * ratio) + streak_bonus)
                player["score"] += points
                player["streak"] += 1
                player["best_streak"] = max(player["best_streak"], player["streak"])
            else:
                player["streak"] = 0

            player["answers"][q_idx] = {
                "selected_index": selected_index,
                "is_correct": is_correct,
                "points": points,
                "elapsed": round(elapsed, 2),
            }

            all_answered = all(q_idx in p["answers"] for p in room["players"].values())
            if all_answered:
                self._enter_reveal_locked(room)
            else:
                self._broadcast_locked(room, "answer_progress")

            return self._serialize_room_locked(room, player_id)

    def next_step(self, code: str, player_id: str, token: str) -> dict[str, Any]:
        with self._lock:
            room = self._get_room_locked(code)
            self._require_host_locked(room, player_id, token)
            if room["status"] == "active":
                self._enter_reveal_locked(room)
            elif room["status"] == "reveal":
                next_idx = room["current_index"] + 1
                if next_idx < len(room["questions"]):
                    self._advance_to_question_locked(room, next_idx)
                else:
                    self._finish_room_locked(room)
            return self._serialize_room_locked(room, player_id)

    def rematch(
        self,
        code: str,
        player_id: str,
        token: str,
        quiz_data: dict[str, Any],
        time_per_question: int | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            room = self._get_room_locked(code)
            self._require_host_locked(room, player_id, token)
            self._cancel_timer_locked(room["code"])
            room["topic"] = quiz_data["topic"]
            room["difficulty"] = quiz_data["difficulty"]
            room["source"] = quiz_data["source"]
            room["notice"] = quiz_data.get("notice", "")
            if time_per_question is not None:
                room["time_per_question"] = max(0, min(90, int(time_per_question)))
            room["questions"] = quiz_data["questions"]
            room["current_index"] = -1
            room["status"] = "lobby"
            for p in room["players"].values():
                p["score"] = 0
                p["streak"] = 0
                p["best_streak"] = 0
                p["answers"] = {}
            self._broadcast_locked(room, "lobby_update")
            return self._serialize_room_locked(room, player_id)

    def subscribe(self, code: str) -> queue.Queue[str]:
        with self._lock:
            room = self._get_room_locked(code)
            q: queue.Queue[str] = queue.Queue(maxsize=32)
            room["subscribers"].append(q)
            return q

    def unsubscribe(self, code: str, q: queue.Queue[str]) -> None:
        with self._lock:
            room = self._rooms.get(code.upper())
            if room and q in room["subscribers"]:
                room["subscribers"].remove(q)

    def _get_room_locked(self, code: str) -> dict[str, Any]:
        room = self._rooms.get(code.strip().upper())
        if not room:
            raise KeyError("Room not found. Check the room code and try again.")
        return room

    def _require_player_locked(
        self, room: dict[str, Any], player_id: str, token: str
    ) -> dict[str, Any]:
        player = room["players"].get(player_id)
        if not player or not secrets.compare_digest(player["token"], token or ""):
            raise PermissionError("Invalid player session.")
        return player

    def _require_host_locked(self, room: dict[str, Any], player_id: str, token: str) -> None:
        self._require_player_locked(room, player_id, token)
        if room["host_id"] != player_id:
            raise PermissionError("Only the room host can perform this action.")

    def _cancel_timer_locked(self, code: str) -> None:
        existing = self._timers.pop(code, None)
        if existing:
            existing.cancel()

    def _schedule_timer_locked(
        self, code: str, delay_seconds: float, expected_status: str, expected_index: int
    ) -> None:
        self._cancel_timer_locked(code)
        if delay_seconds <= 0:
            return

        def on_timeout() -> None:
            with self._lock:
                room = self._rooms.get(code)
                if not room:
                    return
                if room["status"] != expected_status or room["current_index"] != expected_index:
                    return
                if expected_status == "active":
                    self._enter_reveal_locked(room)
                elif expected_status == "reveal":
                    next_idx = room["current_index"] + 1
                    if next_idx < len(room["questions"]):
                        self._advance_to_question_locked(room, next_idx)
                    else:
                        self._finish_room_locked(room)

        timer = threading.Timer(delay_seconds, on_timeout)
        timer.daemon = True
        self._timers[code] = timer
        timer.start()

    def _advance_to_question_locked(self, room: dict[str, Any], q_idx: int) -> None:
        room["status"] = "active"
        room["current_index"] = q_idx
        room["question_started_at"] = time.time()
        self._broadcast_locked(room, "question_start")
        if room["time_per_question"] > 0:
            self._schedule_timer_locked(
                room["code"],
                float(room["time_per_question"]) + 0.3,
                "active",
                q_idx,
            )

    def _enter_reveal_locked(self, room: dict[str, Any]) -> None:
        self._cancel_timer_locked(room["code"])
        q_idx = room["current_index"]
        # Mark unanswered players as timed out / missed
        for player in room["players"].values():
            if q_idx not in player["answers"]:
                player["streak"] = 0
                player["answers"][q_idx] = {
                    "selected_index": None,
                    "is_correct": False,
                    "points": 0,
                    "elapsed": float(room["time_per_question"]),
                }
        room["status"] = "reveal"
        self._broadcast_locked(room, "question_reveal")

    def _finish_room_locked(self, room: dict[str, Any]) -> None:
        self._cancel_timer_locked(room["code"])
        room["status"] = "finished"
        self._broadcast_locked(room, "quiz_finished")

    def _broadcast_locked(self, room: dict[str, Any], event_name: str) -> None:
        payload = json.dumps({"event": event_name, "ts": time.time()})
        msg = f"event: {event_name}\ndata: {payload}\n\n"
        dead: list[queue.Queue[str]] = []
        for sub in room["subscribers"]:
            try:
                sub.put_nowait(msg)
            except queue.Full:
                dead.append(sub)
        for d in dead:
            room["subscribers"].remove(d)

    def _serialize_room_locked(
        self, room: dict[str, Any], viewer_id: str | None
    ) -> dict[str, Any]:
        q_idx = room["current_index"]
        status = room["status"]
        total_questions = len(room["questions"])

        leaderboard = sorted(
            [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "avatar": p["avatar"],
                    "score": p["score"],
                    "streak": p["streak"],
                    "best_streak": p["best_streak"],
                    "is_host": p["id"] == room["host_id"],
                    "answered_current": q_idx >= 0 and q_idx in p["answers"],
                    "correct_count": sum(1 for a in p["answers"].values() if a["is_correct"]),
                    "wrong_count": sum(1 for a in p["answers"].values() if not a["is_correct"]),
                }
                for p in room["players"].values()
            ],
            key=lambda item: (-item["score"], -item["correct_count"], item["name"].lower()),
        )

        current_question = None
        if 0 <= q_idx < total_questions and status in {"active", "reveal"}:
            raw_q = room["questions"][q_idx]
            current_question = {
                "index": q_idx,
                "id": raw_q["id"],
                "question": raw_q["question"],
                "options": raw_q["options"],
            }
            if status == "reveal":
                current_question["correct_index"] = raw_q["correct_index"]
                current_question["explanation"] = raw_q["explanation"]

        viewer_answer = None
        if viewer_id and viewer_id in room["players"] and q_idx >= 0:
            viewer_answer = room["players"][viewer_id]["answers"].get(q_idx)

        review = None
        if status == "finished":
            viewer_answers = (
                room["players"][viewer_id]["answers"]
                if viewer_id and viewer_id in room["players"]
                else {}
            )
            review = []
            for idx, q in enumerate(room["questions"]):
                ans = viewer_answers.get(idx, {})
                sel = ans.get("selected_index")
                review.append(
                    {
                        "index": idx,
                        "question": q["question"],
                        "options": q["options"],
                        "correct_index": q["correct_index"],
                        "correct_text": q["options"][q["correct_index"]],
                        "selected_index": sel,
                        "selected_text": q["options"][sel] if sel is not None else None,
                        "is_correct": bool(ans.get("is_correct", False)),
                        "points": ans.get("points", 0),
                        "explanation": q["explanation"],
                    }
                )

        remaining_seconds = 0
        if status == "active" and room["time_per_question"] > 0:
            elapsed = time.time() - room["question_started_at"]
            remaining_seconds = max(0, int(round(room["time_per_question"] - elapsed)))

        return {
            "code": room["code"],
            "mode": room["mode"],
            "topic": room["topic"],
            "difficulty": room["difficulty"],
            "source": room["source"],
            "notice": room["notice"],
            "status": status,
            "host_id": room["host_id"],
            "time_per_question": room["time_per_question"],
            "remaining_seconds": remaining_seconds,
            "total_questions": total_questions,
            "current_index": q_idx,
            "answered_count": sum(
                1 for p in room["players"].values() if q_idx >= 0 and q_idx in p["answers"]
            ),
            "player_count": len(room["players"]),
            "players": leaderboard,
            "current_question": current_question,
            "viewer_answer": viewer_answer,
            "review": review,
        }


ROOM_MANAGER = RoomManager()


class QuizRequestHandler(SimpleHTTPRequestHandler):
    """Serves static UI files and JSON/SSE API endpoints."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Keep server console tidy while showing key requests
        super().log_message(format, *args)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path.startswith("/api/rooms/"):
            parts = [p for p in path.split("/") if p]
            # /api/rooms/<code>/events
            if len(parts) == 4 and parts[3] == "events":
                self._handle_sse(parts[2])
                return
            # /api/rooms/<code>
            if len(parts) == 3:
                player_id = qs.get("player_id", [None])[0]
                try:
                    state = ROOM_MANAGER.get_room_state(parts[2], player_id)
                    self._send_json(HTTPStatus.OK, state)
                except KeyError as exc:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
                return

        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return

        if path == "/" or path == "":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json()
        except Exception:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON body."})
            return

        try:
            if path == "/api/rooms":
                quiz_data = generate_quiz(
                    topic=body.get("topic", "General Knowledge"),
                    count=int(body.get("count", 5)),
                    difficulty=body.get("difficulty", "medium"),
                    api_key=body.get("api_key"),
                )
                result = ROOM_MANAGER.create_room(
                    host_name=body.get("player_name", "Host"),
                    avatar=body.get("avatar", "🚀"),
                    quiz_data=quiz_data,
                    time_per_question=int(body.get("time_per_question", 20)),
                    mode=body.get("mode", "multiplayer"),
                )
                self._send_json(HTTPStatus.CREATED, result)
                return

            parts = [p for p in path.split("/") if p]
            if len(parts) == 4 and parts[0] == "api" and parts[1] == "rooms":
                code, action = parts[2], parts[3]
                if action == "join":
                    res = ROOM_MANAGER.join_room(
                        code, body.get("player_name", "Challenger"), body.get("avatar", "⚡")
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return
                if action == "start":
                    res = ROOM_MANAGER.start_room(
                        code, body.get("player_id", ""), body.get("token", "")
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return
                if action == "answer":
                    res = ROOM_MANAGER.submit_answer(
                        code,
                        body.get("player_id", ""),
                        body.get("token", ""),
                        int(body.get("selected_index", -1)),
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return
                if action == "next":
                    res = ROOM_MANAGER.next_step(
                        code, body.get("player_id", ""), body.get("token", "")
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return
                if action == "rematch":
                    quiz_data = generate_quiz(
                        topic=body.get("topic", "General Knowledge"),
                        count=int(body.get("count", 5)),
                        difficulty=body.get("difficulty", "medium"),
                        api_key=body.get("api_key"),
                    )
                    res = ROOM_MANAGER.rematch(
                        code,
                        body.get("player_id", ""),
                        body.get("token", ""),
                        quiz_data,
                        time_per_question=(
                            int(body["time_per_question"])
                            if "time_per_question" in body
                            else None
                        ),
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown API endpoint."})
        except KeyError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
        except PermissionError as exc:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": str(exc)})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def _handle_sse(self, code: str) -> None:
        try:
            sub_queue = ROOM_MANAGER.subscribe(code)
        except KeyError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        try:
            self.wfile.write(b"event: connected\ndata: {}\n\n")
            self.wfile.flush()
            while True:
                try:
                    msg = sub_queue.get(timeout=15)
                    self.wfile.write(msg.encode("utf-8"))
                    self.wfile.flush()
                except queue.Empty:
                    self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            ROOM_MANAGER.unsubscribe(code, sub_queue)


def run_server(host: str = "0.0.0.0", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), QuizRequestHandler)
    server.daemon_threads = True
    print(f"QuizArena server running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down QuizArena server.")
        server.shutdown()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    run_server(port=port)
