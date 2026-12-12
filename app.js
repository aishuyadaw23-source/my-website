(() => {
  "use strict";

  const state = {
    code: null,
    playerId: null,
    token: null,
    avatar: localStorage.getItem("qa_avatar") || "🚀",
    room: null,
    eventSource: null,
    timerInterval: null,
    pollInterval: null,
    localDeadlineMs: 0,
    reviewTab: "wrong",
    lastQuestionIdx: -1,
  };

  const els = {
    views: {
      home: document.getElementById("viewHome"),
      lobby: document.getElementById("viewLobby"),
      quiz: document.getElementById("viewQuiz"),
      results: document.getElementById("viewResults"),
    },
    brandHome: document.getElementById("brandHome"),
    roomPill: document.getElementById("roomPill"),
    roomPillCode: document.getElementById("roomPillCode"),
    leaveBtn: document.getElementById("leaveBtn"),
    toast: document.getElementById("toast"),

    playerNameInput: document.getElementById("playerNameInput"),
    avatarPicker: document.getElementById("avatarPicker"),
    createForm: document.getElementById("createForm"),
    topicInput: document.getElementById("topicInput"),
    topicChips: document.getElementById("topicChips"),
    modeSelect: document.getElementById("modeSelect"),
    difficultySelect: document.getElementById("difficultySelect"),
    countSelect: document.getElementById("countSelect"),
    timerSelect: document.getElementById("timerSelect"),
    apiKeyInput: document.getElementById("apiKeyInput"),
    createBtn: document.getElementById("createBtn"),

    joinForm: document.getElementById("joinForm"),
    roomCodeInput: document.getElementById("roomCodeInput"),
    joinBtn: document.getElementById("joinBtn"),

    lobbySourceBadge: document.getElementById("lobbySourceBadge"),
    lobbyTopicTitle: document.getElementById("lobbyTopicTitle"),
    lobbyMeta: document.getElementById("lobbyMeta"),
    lobbyNotice: document.getElementById("lobbyNotice"),
    lobbyRoomCode: document.getElementById("lobbyRoomCode"),
    copyCodeBtn: document.getElementById("copyCodeBtn"),
    copyLinkBtn: document.getElementById("copyLinkBtn"),
    hostLobbyControls: document.getElementById("hostLobbyControls"),
    startChallengeBtn: document.getElementById("startChallengeBtn"),
    guestLobbyWait: document.getElementById("guestLobbyWait"),
    lobbyPlayerCount: document.getElementById("lobbyPlayerCount"),
    lobbyPlayerList: document.getElementById("lobbyPlayerList"),

    hudProgress: document.getElementById("hudProgress"),
    hudTimerText: document.getElementById("hudTimerText"),
    hudTimerBar: document.getElementById("hudTimerBar"),
    hudScore: document.getElementById("hudScore"),
    hudStreak: document.getElementById("hudStreak"),
    arenaTopicBadge: document.getElementById("arenaTopicBadge"),
    arenaAnsweredCounter: document.getElementById("arenaAnsweredCounter"),
    questionText: document.getElementById("questionText"),
    optionsGrid: document.getElementById("optionsGrid"),
    revealPanel: document.getElementById("revealPanel"),
    revealBanner: document.getElementById("revealBanner"),
    revealExplanation: document.getElementById("revealExplanation"),
    nextQuestionBtn: document.getElementById("nextQuestionBtn"),
    guestNextWait: document.getElementById("guestNextWait"),
    liveStandingsList: document.getElementById("liveStandingsList"),

    resultsHeadline: document.getElementById("resultsHeadline"),
    resultsTopicSub: document.getElementById("resultsTopicSub"),
    finalScoreValue: document.getElementById("finalScoreValue"),
    finalAccuracyValue: document.getElementById("finalAccuracyValue"),
    finalRatioValue: document.getElementById("finalRatioValue"),
    finalLeaderboard: document.getElementById("finalLeaderboard"),
    rematchBtn: document.getElementById("rematchBtn"),
    rematchPanel: document.getElementById("rematchPanel"),
    rematchForm: document.getElementById("rematchForm"),
    rematchTopic: document.getElementById("rematchTopic"),
    rematchCount: document.getElementById("rematchCount"),
    newQuizHomeBtn: document.getElementById("newQuizHomeBtn"),
    tabWrong: document.getElementById("tabWrong"),
    tabAll: document.getElementById("tabAll"),
    wrongCountBadge: document.getElementById("wrongCountBadge"),
    allCountBadge: document.getElementById("allCountBadge"),
    reviewList: document.getElementById("reviewList"),
  };

  let toastTimer = null;
  function showToast(msg, isError = false) {
    els.toast.textContent = msg;
    els.toast.classList.toggle("error", isError);
    els.toast.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => els.toast.classList.add("hidden"), 3500);
  }

  function showView(name) {
    const target = els.views[name];
    const changed = target && !target.classList.contains("active");
    Object.entries(els.views).forEach(([key, node]) => {
      node.classList.toggle("active", key === name);
    });
    if (changed) {
      window.scrollTo({ top: 0, behavior: "instant" });
    }
  }

  async function api(path, method = "GET", body = null) {
    const opts = { method, headers: {} };
    if (body !== null) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(path, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  function sourceLabel(src) {
    if (src === "gemini_ai") return "Gemini AI Generated";
    if (src === "wikipedia") return "Live Knowledge Generator";
    return "Curated Topic Bank";
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
  }

  function initProfile() {
    const savedName = localStorage.getItem("qa_name");
    if (savedName) els.playerNameInput.value = savedName;
    const savedKey = localStorage.getItem("qa_gemini_key");
    if (savedKey) els.apiKeyInput.value = savedKey;

    els.avatarPicker.querySelectorAll(".avatar-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.avatar === state.avatar);
      btn.addEventListener("click", () => {
        state.avatar = btn.dataset.avatar;
        localStorage.setItem("qa_avatar", state.avatar);
        els.avatarPicker.querySelectorAll(".avatar-btn").forEach((b) => {
          b.classList.toggle("active", b === btn);
        });
      });
    });

    els.topicChips.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        els.topicInput.value = chip.dataset.topic;
        els.topicInput.focus();
      });
    });

    const params = new URLSearchParams(window.location.search);
    const roomParam = params.get("room");
    if (roomParam) {
      els.roomCodeInput.value = roomParam.toUpperCase().slice(0, 6);
    }
  }

  function persistProfileInputs() {
    const name = els.playerNameInput.value.trim() || "Player";
    localStorage.setItem("qa_name", name);
    const key = els.apiKeyInput.value.trim();
    if (key) {
      localStorage.setItem("qa_gemini_key", key);
    } else {
      localStorage.removeItem("qa_gemini_key");
    }
    return { name, key };
  }

  function connectRoomStream(code) {
    disconnectRoomStream();
    const es = new EventSource(`/api/rooms/${encodeURIComponent(code)}/events`);
    state.eventSource = es;

    const refresh = () => refreshRoomState();
    ["lobby_update", "question_start", "answer_progress", "question_reveal", "quiz_finished"].forEach(
      (evt) => es.addEventListener(evt, refresh)
    );
    es.onerror = () => {
      // EventSource automatically retries; keep lightweight polling backup
    };

    state.pollInterval = setInterval(() => {
      if (state.code) refreshRoomState();
    }, 4000);
  }

  function disconnectRoomStream() {
    if (state.eventSource) {
      state.eventSource.close();
      state.eventSource = null;
    }
    if (state.pollInterval) {
      clearInterval(state.pollInterval);
      state.pollInterval = null;
    }
    if (state.timerInterval) {
      clearInterval(state.timerInterval);
      state.timerInterval = null;
    }
  }

  async function refreshRoomState() {
    if (!state.code) return;
    try {
      const qs = state.playerId ? `?player_id=${encodeURIComponent(state.playerId)}` : "";
      const room = await api(`/api/rooms/${encodeURIComponent(state.code)}${qs}`);
      applyRoomState(room);
    } catch {
      // Ignore transient refresh hiccups
    }
  }

  function applyRoomState(room) {
    state.room = room;
    els.roomPill.classList.remove("hidden");
    els.roomPillCode.textContent = room.code;
    els.leaveBtn.classList.remove("hidden");

    if (room.status === "lobby") {
      renderLobby(room);
      showView("lobby");
    } else if (room.status === "active" || room.status === "reveal") {
      renderArena(room);
      showView("quiz");
    } else if (room.status === "finished") {
      renderResults(room);
      showView("results");
    }
  }

  function renderLobby(room) {
    const isHost = room.host_id === state.playerId;
    els.lobbySourceBadge.textContent = sourceLabel(room.source);
    els.lobbyTopicTitle.textContent = room.topic;
    const timerTxt = room.time_per_question > 0 ? `${room.time_per_question}s per question` : "Untimed";
    els.lobbyMeta.textContent = `${room.total_questions} questions • ${room.difficulty} difficulty • ${timerTxt}`;
    els.lobbyRoomCode.textContent = room.code;
    els.lobbyPlayerCount.textContent = String(room.player_count);

    if (room.notice) {
      els.lobbyNotice.textContent = room.notice;
      els.lobbyNotice.classList.remove("hidden");
    } else {
      els.lobbyNotice.classList.add("hidden");
    }

    els.hostLobbyControls.classList.toggle("hidden", !isHost);
    els.guestLobbyWait.classList.toggle("hidden", isHost);

    els.lobbyPlayerList.innerHTML = room.players
      .map((p) => {
        const isMe = p.id === state.playerId;
        return `
          <li class="player-row ${isMe ? "me" : ""}">
            <div class="player-identity">
              <span class="player-avatar">${escapeHtml(p.avatar)}</span>
              <span class="player-name">${escapeHtml(p.name)}${isMe ? " (You)" : ""}</span>
            </div>
            ${p.is_host ? '<span class="host-tag">HOST</span>' : '<span class="muted small">Ready</span>'}
          </li>
        `;
      })
      .join("");
  }

  function startLocalTimer(room) {
    if (state.timerInterval) {
      clearInterval(state.timerInterval);
      state.timerInterval = null;
    }
    if (room.status !== "active" || room.time_per_question <= 0) {
      els.hudTimerText.textContent = room.time_per_question <= 0 ? "Untimed" : "0s";
      els.hudTimerBar.style.width = room.status === "reveal" ? "0%" : "100%";
      els.hudTimerBar.classList.remove("danger");
      return;
    }

    state.localDeadlineMs = Date.now() + room.remaining_seconds * 1000;
    const updateTick = () => {
      const remSec = Math.max(0, Math.ceil((state.localDeadlineMs - Date.now()) / 1000));
      const pct = Math.max(0, Math.min(100, (remSec / room.time_per_question) * 100));
      els.hudTimerText.textContent = `${remSec}s`;
      els.hudTimerBar.style.width = `${pct}%`;
      els.hudTimerBar.classList.toggle("danger", remSec <= 5);
    };
    updateTick();
    state.timerInterval = setInterval(updateTick, 250);
  }

  function renderArena(room) {
    const q = room.current_question;
    if (!q) return;

    const isHost = room.host_id === state.playerId;
    const me = room.players.find((p) => p.id === state.playerId);
    const myAnswer = room.viewer_answer;

    els.hudProgress.textContent = `${q.index + 1} / ${room.total_questions}`;
    els.hudScore.textContent = me ? me.score.toLocaleString() : "0";
    els.hudStreak.textContent = `🔥 ${me ? me.streak : 0}`;
    els.arenaTopicBadge.textContent = room.topic;
    els.arenaAnsweredCounter.textContent = `${room.answered_count} / ${room.player_count} answered`;
    els.questionText.textContent = q.question;

    if (state.lastQuestionIdx !== q.index || room.status === "reveal") {
      startLocalTimer(room);
      state.lastQuestionIdx = q.index;
    }

    const keys = ["A", "B", "C", "D"];
    const locked = room.status === "reveal" || Boolean(myAnswer);
    els.optionsGrid.innerHTML = q.options
      .map((opt, idx) => {
        const classes = ["option-btn"];
        if (myAnswer && myAnswer.selected_index === idx) classes.push("selected");
        if (room.status === "reveal") {
          if (idx === q.correct_index) {
            classes.push("correct");
          } else if (myAnswer && myAnswer.selected_index === idx) {
            classes.push("wrong");
          }
        }
        return `
          <button type="button" class="${classes.join(" ")}" data-index="${idx}" ${locked ? "disabled" : ""}>
            <span class="option-key">${keys[idx]}</span>
            <span>${escapeHtml(opt)}</span>
          </button>
        `;
      })
      .join("");

    els.optionsGrid.querySelectorAll(".option-btn").forEach((btn) => {
      btn.addEventListener("click", () => submitChoice(Number(btn.dataset.index)));
    });

    if (room.status === "reveal") {
      els.revealPanel.classList.remove("hidden");
      const gotRight = myAnswer && myAnswer.is_correct;
      const timedOut = !myAnswer || myAnswer.selected_index === null;
      els.revealBanner.className = `reveal-banner ${gotRight ? "correct" : "wrong"}`;
      if (gotRight) {
        els.revealBanner.textContent = `✅ Correct! +${myAnswer.points.toLocaleString()} pts`;
      } else if (timedOut) {
        els.revealBanner.textContent = `⏱️ Time's up! Correct answer: ${q.options[q.correct_index]}`;
      } else {
        els.revealBanner.textContent = `❌ Incorrect — Correct answer: ${q.options[q.correct_index]}`;
      }
      els.revealExplanation.textContent = q.explanation || "";
      const isLast = q.index + 1 >= room.total_questions;
      els.nextQuestionBtn.textContent = isLast ? "See Final Results →" : "Next Question →";
      els.nextQuestionBtn.classList.toggle("hidden", !isHost);
      els.guestNextWait.classList.toggle("hidden", isHost);
    } else {
      els.revealPanel.classList.add("hidden");
    }

    renderStandingsList(els.liveStandingsList, room.players, true);
  }

  function renderStandingsList(container, players, showAnsweredStatus = false) {
    const medals = ["🥇", "🥈", "🥉"];
    container.innerHTML = players
      .map((p, idx) => {
        const isMe = p.id === state.playerId;
        const rank = medals[idx] || `#${idx + 1}`;
        const rightBadge = showAnsweredStatus
          ? p.answered_current
            ? '<span class="answered-dot">✓ Answered</span>'
            : '<span class="muted small">Thinking...</span>'
          : `<span class="muted small">${p.correct_count}✓ / ${p.wrong_count}✗</span>`;

        return `
          <li class="player-row ${isMe ? "me" : ""}">
            <div class="player-identity">
              <span>${rank}</span>
              <span class="player-avatar">${escapeHtml(p.avatar)}</span>
              <div>
                <div class="player-name">${escapeHtml(p.name)}${isMe ? " (You)" : ""}</div>
                ${rightBadge}
              </div>
            </div>
            <span class="standing-score">${p.score.toLocaleString()}</span>
          </li>
        `;
      })
      .join("");
  }

  function renderResults(room) {
    if (state.timerInterval) {
      clearInterval(state.timerInterval);
      state.timerInterval = null;
    }

    const me = room.players.find((p) => p.id === state.playerId) || room.players[0];
    const total = room.total_questions || 1;
    const correct = me ? me.correct_count : 0;
    const wrong = me ? me.wrong_count : 0;
    const acc = Math.round((correct / total) * 100);
    const isWinner = room.players.length > 1 && room.players[0].id === state.playerId;

    if (room.players.length > 1) {
      const rank = room.players.findIndex((p) => p.id === state.playerId) + 1;
      els.resultsHeadline.textContent = isWinner
        ? "🏆 You Won the Challenge!"
        : `You Placed #${rank} of ${room.players.length}`;
    } else {
      els.resultsHeadline.textContent = acc >= 80 ? "🌟 Outstanding Score!" : acc >= 50 ? "👍 Solid Run!" : "📚 Keep Practicing!";
    }

    els.resultsTopicSub.textContent = `${room.topic} • ${room.total_questions} Questions • ${sourceLabel(room.source)}`;
    els.finalScoreValue.textContent = (me ? me.score : 0).toLocaleString();
    els.finalAccuracyValue.textContent = `${acc}%`;
    els.finalRatioValue.textContent = `${correct} / ${wrong}`;

    renderStandingsList(els.finalLeaderboard, room.players, false);

    const isHost = room.host_id === state.playerId;
    els.rematchBtn.classList.toggle("hidden", !isHost);
    els.rematchPanel.classList.add("hidden");

    const review = room.review || [];
    const wrongItems = review.filter((r) => !r.is_correct);
    els.wrongCountBadge.textContent = String(wrongItems.length);
    els.allCountBadge.textContent = String(review.length);

    if (wrongItems.length === 0) {
      state.reviewTab = "all";
    } else {
      state.reviewTab = "wrong";
    }
    renderReviewItems(review);
  }

  function renderReviewItems(review) {
    els.tabWrong.classList.toggle("active", state.reviewTab === "wrong");
    els.tabAll.classList.toggle("active", state.reviewTab === "all");

    const items = state.reviewTab === "wrong" ? review.filter((r) => !r.is_correct) : review;
    if (items.length === 0) {
      els.reviewList.innerHTML = `<div class="empty-review">🎉 Perfect score! You didn't miss a single question.</div>`;
      return;
    }

    els.reviewList.innerHTML = items
      .map((item) => {
        const yourDisplay = item.selected_text ? escapeHtml(item.selected_text) : "No answer (timed out)";
        return `
          <article class="review-item ${item.is_correct ? "is-correct" : "is-wrong"}">
            <div class="review-q-top">
              <span class="muted small">Question ${item.index + 1}</span>
              <span class="badge ${item.is_correct ? "badge-accent" : "badge-purple"}">
                ${item.is_correct ? `✓ Correct (+${item.points} pts)` : "✗ Missed"}
              </span>
            </div>
            <p class="review-q-text">${escapeHtml(item.question)}</p>
            <div class="review-answers">
              <div class="answer-box ${item.is_correct ? "yours-right" : "yours-wrong"}">
                <strong>Your Answer:</strong> ${yourDisplay}
              </div>
              <div class="answer-box right-ans">
                <strong>Correct Answer:</strong> ${escapeHtml(item.correct_text)}
              </div>
            </div>
            <p class="review-expl"><strong>Explanation:</strong> ${escapeHtml(item.explanation)}</p>
          </article>
        `;
      })
      .join("");
  }

  async function submitChoice(selectedIndex) {
    if (!state.code || !state.playerId || !state.token) return;
    try {
      const room = await api(`/api/rooms/${encodeURIComponent(state.code)}/answer`, "POST", {
        player_id: state.playerId,
        token: state.token,
        selected_index: selectedIndex,
      });
      applyRoomState(room);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function resetToHome() {
    disconnectRoomStream();
    state.code = null;
    state.playerId = null;
    state.token = null;
    state.room = null;
    state.lastQuestionIdx = -1;
    els.roomPill.classList.add("hidden");
    els.leaveBtn.classList.add("hidden");
    if (window.location.search) {
      window.history.replaceState({}, "", "/");
    }
    showView("home");
  }

  // Event bindings
  els.createForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const topic = els.topicInput.value.trim();
    if (!topic) return;
    const { name, key } = persistProfileInputs();
    const mode = els.modeSelect.value;

    els.createBtn.disabled = true;
    els.createBtn.textContent = "Generating Quiz...";
    try {
      const res = await api("/api/rooms", "POST", {
        player_name: name,
        avatar: state.avatar,
        topic,
        mode,
        difficulty: els.difficultySelect.value,
        count: Number(els.countSelect.value),
        time_per_question: Number(els.timerSelect.value),
        api_key: key || null,
      });

      state.code = res.code;
      state.playerId = res.player_id;
      state.token = res.token;
      state.lastQuestionIdx = -1;
      connectRoomStream(res.code);

      if (mode === "solo") {
        const started = await api(`/api/rooms/${encodeURIComponent(res.code)}/start`, "POST", {
          player_id: state.playerId,
          token: state.token,
        });
        applyRoomState(started);
      } else {
        applyRoomState(res.room);
      }
    } catch (err) {
      showToast(err.message, true);
    } finally {
      els.createBtn.disabled = false;
      els.createBtn.textContent = "Create Quiz Challenge";
    }
  });

  els.joinForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const code = els.roomCodeInput.value.trim().toUpperCase();
    if (!code) return;
    const { name } = persistProfileInputs();

    els.joinBtn.disabled = true;
    els.joinBtn.textContent = "Joining...";
    try {
      const res = await api(`/api/rooms/${encodeURIComponent(code)}/join`, "POST", {
        player_name: name,
        avatar: state.avatar,
      });
      state.code = res.code;
      state.playerId = res.player_id;
      state.token = res.token;
      state.lastQuestionIdx = -1;
      connectRoomStream(res.code);
      applyRoomState(res.room);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      els.joinBtn.disabled = false;
      els.joinBtn.textContent = "Join Challenge Room";
    }
  });

  els.copyCodeBtn.addEventListener("click", async () => {
    if (!state.code) return;
    await navigator.clipboard.writeText(state.code).catch(() => {});
    showToast(`Copied room code ${state.code}`);
  });

  els.copyLinkBtn.addEventListener("click", async () => {
    if (!state.code) return;
    const link = `${window.location.origin}/?room=${encodeURIComponent(state.code)}`;
    await navigator.clipboard.writeText(link).catch(() => {});
    showToast("Invite link copied! Share it with friends.");
  });

  els.startChallengeBtn.addEventListener("click", async () => {
    if (!state.code) return;
    try {
      const room = await api(`/api/rooms/${encodeURIComponent(state.code)}/start`, "POST", {
        player_id: state.playerId,
        token: state.token,
      });
      applyRoomState(room);
    } catch (err) {
      showToast(err.message, true);
    }
  });

  els.nextQuestionBtn.addEventListener("click", async () => {
    if (!state.code) return;
    try {
      const room = await api(`/api/rooms/${encodeURIComponent(state.code)}/next`, "POST", {
        player_id: state.playerId,
        token: state.token,
      });
      applyRoomState(room);
    } catch (err) {
      showToast(err.message, true);
    }
  });

  els.rematchBtn.addEventListener("click", () => {
    els.rematchPanel.classList.toggle("hidden");
    els.rematchTopic.value = state.room ? state.room.topic : "";
    els.rematchTopic.focus();
  });

  els.rematchForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.code) return;
    const topic = els.rematchTopic.value.trim();
    if (!topic) return;
    const { key } = persistProfileInputs();
    try {
      const room = await api(`/api/rooms/${encodeURIComponent(state.code)}/rematch`, "POST", {
        player_id: state.playerId,
        token: state.token,
        topic,
        count: Number(els.rematchCount.value),
        difficulty: state.room ? state.room.difficulty : "medium",
        api_key: key || null,
      });
      state.lastQuestionIdx = -1;
      applyRoomState(room);
      showToast("New topic loaded in lobby!");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  els.tabWrong.addEventListener("click", () => {
    state.reviewTab = "wrong";
    if (state.room && state.room.review) renderReviewItems(state.room.review);
  });

  els.tabAll.addEventListener("click", () => {
    state.reviewTab = "all";
    if (state.room && state.room.review) renderReviewItems(state.room.review);
  });

  els.leaveBtn.addEventListener("click", resetToHome);
  els.newQuizHomeBtn.addEventListener("click", resetToHome);
  els.brandHome.addEventListener("click", () => {
    if (!state.code) showView("home");
  });

  // Keyboard shortcuts during quiz (1-4 to pick option, Enter for host next)
  document.addEventListener("keydown", (e) => {
    if (!state.room || !els.views.quiz.classList.contains("active")) return;
    if (state.room.status === "active" && !state.room.viewer_answer) {
      const idx = ["1", "2", "3", "4"].indexOf(e.key);
      if (idx !== -1) submitChoice(idx);
    } else if (
      state.room.status === "reveal" &&
      e.key === "Enter" &&
      state.room.host_id === state.playerId
    ) {
      els.nextQuestionBtn.click();
    }
  });

  initProfile();
})();
