import { apiRequest, clearToken, getToken, setToken } from "./api.js";
import { destroyAllCharts, renderChart } from "./charts.js";

const state = {
  user: null,
  profile: null,
  preferences: null,
  dashboard: null,
  currentPage: "dashboard",
  activeConversationId: null,
  conversations: [],
  messages: [],
};

const PAGE_TITLES = {
  dashboard: "Dashboard",
  assistant: "My AI Assistant",
  food: "Food Journal",
  activity: "Activity Tracker",
  wellness: "Wellness Tracker",
  progress: "Progress & Trends",
  profile: "My Profile",
  settings: "Settings",
};

function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function splitCsv(text) {
  return (text || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function toast(message, isError = false) {
  const container = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${isError ? "error" : ""}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

function formatDateHeading() {
  return new Date().toLocaleDateString(undefined, {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

// ==================== AUTHENTICATION ====================
function setupAuthListeners() {
  const tabs = document.querySelectorAll(".auth-tab");
  const loginForm = document.getElementById("login-form");
  const regForm = document.getElementById("register-form");
  const forgotPanel = document.getElementById("forgot-panel");

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      const target = tab.dataset.authTab;
      loginForm.classList.toggle("hidden", target !== "login");
      regForm.classList.toggle("hidden", target !== "register");
      forgotPanel.classList.toggle("hidden", target !== "forgot");
    });
  });

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const data = await apiRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: document.getElementById("login-email").value.trim(),
          password: document.getElementById("login-password").value,
        }),
      });
      setToken(data.access_token);
      toast("Welcome back!");
      await enterApp();
    } catch (err) {
      toast(err.message, true);
    }
  });

  regForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const numOrNull = (id) => {
        const v = document.getElementById(id)?.value;
        return v ? Number(v) : null;
      };
      const payload = {
        name: document.getElementById("reg-name").value.trim(),
        age: numOrNull("reg-age-num"),
        age_range: document.getElementById("reg-age").value || null,
        sex: document.getElementById("reg-sex")?.value || null,
        activity_level: document.getElementById("reg-activity-level")?.value || "moderate",
        height_cm: numOrNull("reg-height"),
        weight_kg: numOrNull("reg-weight"),
        goal_weight_kg: numOrNull("reg-goal-weight"),
        target_date: document.getElementById("reg-target-date")?.value || null,
        email: document.getElementById("reg-email").value.trim(),
        password: document.getElementById("reg-password").value,
        dietary_preferences: splitCsv(document.getElementById("reg-diet").value),
        food_allergies: splitCsv(document.getElementById("reg-allergies").value),
        dietary_restrictions: splitCsv(document.getElementById("reg-restrictions").value),
        favourite_activities: splitCsv(document.getElementById("reg-activities").value),
        fitness_interests: splitCsv(document.getElementById("reg-fitness").value),
        wellness_goals: splitCsv(document.getElementById("reg-goals").value),
      };
      const data = await apiRequest("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setToken(data.access_token);
      toast("Account created! Your AI assistant is ready.");
      await enterApp("assistant");
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.getElementById("forgot-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiRequest("/api/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email: document.getElementById("forgot-email").value.trim() }),
      });
      toast(res.message);
      const banner = document.getElementById("dev-token-banner");
      if (res.dev_reset_token) {
        banner.textContent = `Local Dev Reset Token: ${res.dev_reset_token}`;
        banner.classList.remove("hidden");
        document.getElementById("reset-token").value = res.dev_reset_token;
      }
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.getElementById("reset-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiRequest("/api/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({
          token: document.getElementById("reset-token").value.trim(),
          new_password: document.getElementById("reset-password").value,
        }),
      });
      toast(res.message);
      document.querySelector('[data-auth-tab="login"]').click();
    } catch (err) {
      toast(err.message, true);
    }
  });
}

async function logout() {
  try {
    await apiRequest("/api/auth/logout", { method: "POST" });
  } catch {
    // Ignore token expiry on logout
  }
  clearToken();
  state.user = null;
  state.profile = null;
  destroyAllCharts();
  document.getElementById("app-shell").classList.add("hidden");
  document.getElementById("auth-view").classList.remove("hidden");
  toast("Logged out.");
}

// ==================== APP BOOTSTRAP & NAVIGATION ====================
async function enterApp(initialPage = "dashboard") {
  try {
    const [user, profile, prefs] = await Promise.all([
      apiRequest("/api/auth/me"),
      apiRequest("/api/profile"),
      apiRequest("/api/preferences"),
    ]);
    state.user = user;
    state.profile = profile;
    state.preferences = prefs;

    document.getElementById("topbar-date").textContent = formatDateHeading();

    document.getElementById("auth-view").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");
    await navigate(initialPage);
  } catch (err) {
    if (err.status === 401) {
      clearToken();
    } else {
      toast(err.message, true);
    }
  }
}

let activeRecognition = null;
let activeMediaRecorder = null;
let activeMediaStream = null;
let isListening = false;

function stopVoiceRecognition() {
  if (activeRecognition && isListening) {
    try {
      activeRecognition.stop();
    } catch {
      // Ignore already-stopped recognition
    }
  }
  if (activeMediaRecorder && activeMediaRecorder.state !== "inactive") {
    try {
      activeMediaRecorder.stop();
    } catch {
      // Ignore already-stopped recorder
    }
  }
  if (activeMediaStream) {
    activeMediaStream.getTracks().forEach((t) => t.stop());
    activeMediaStream = null;
  }
  isListening = false;
  const micBtn = document.getElementById("chat-mic-btn");
  const statusEl = document.getElementById("voice-status");
  if (micBtn) {
    micBtn.classList.remove("listening");
    micBtn.setAttribute("aria-pressed", "false");
  }
  if (statusEl && statusEl.textContent.includes("Listening...")) {
    statusEl.classList.add("hidden");
  }
}

async function navigate(page) {
  stopVoiceRecognition();
  state.currentPage = page;
  document.getElementById("page-title").textContent = PAGE_TITLES[page] || "AuraWell";
  document.querySelectorAll(".nav-item[data-page]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === page);
  });
  document.getElementById("sidebar").classList.remove("open");
  destroyAllCharts();

  const content = document.getElementById("page-content");
  content.innerHTML = `<div class="card"><p class="muted">Loading...</p></div>`;

  try {
    if (page === "dashboard") await renderDashboard();
    else if (page === "assistant") await renderAssistant();
    else if (page === "food") await renderFoodJournal();
    else if (page === "activity") await renderActivityTracker();
    else if (page === "wellness") await renderWellnessTracker();
    else if (page === "progress") await renderProgress();
    else if (page === "profile") await renderProfile();
    else if (page === "settings") await renderSettings();
  } catch (err) {
    if (err.status === 401) return logout();
    content.innerHTML = `<div class="card"><p class="muted">Error loading view: ${esc(err.message)}</p></div>`;
  }
}

// ==================== 1. DASHBOARD ====================
async function renderDashboard() {
  const [dash, activities] = await Promise.all([
    apiRequest("/api/dashboard"),
    apiRequest("/api/activities"),
  ]);
  state.dashboard = dash;
  const s = dash.summary;
  const cal = dash.calorie_tracker || { target: 2000, eaten: 0, remaining: 2000, progress_pct: 0 };
  const metrics = dash.metrics || {};
  const todayActs = activities.filter((a) => a.log_date === dash.date).slice(0, 5);

  document.getElementById("page-content").innerHTML = `
    <div class="stack-md">
      <div class="card welcome-card">
        <img class="welcome-runner-bg" src="/static/images/welcome-runner.jpg" alt="" aria-hidden="true" />
        <div class="welcome-content">
          <div class="welcome-left">
            <svg class="welcome-pulse" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M4 25h10l5-14 7 24 5-14h13"/>
            </svg>
            <div>
              <h2>Welcome back, ${esc(state.profile?.name || "Friend")}!</h2>
              <p class="muted small" style="margin-top:0.2rem;max-width:460px;">${esc(dash.daily_message)}</p>
            </div>
          </div>
          <span class="pill pill-green" style="flex-shrink:0;">🌿 Wellness Consistency: ${s.today_wellness_score}%</span>
        </div>
      </div>

      <div class="card calorie-card">
        <div class="card-header" style="margin-bottom:0.35rem;">
          <div style="display:flex;align-items:center;gap:0.7rem;">
            <img class="summary-photo" src="/static/images/thumb-food.jpg" alt="" aria-hidden="true" style="width:52px;height:40px;" />
            <div>
              <h3>Daily Calorie Tracker</h3>
              <p class="muted small">${metrics.metrics_configured ? `BMI ${metrics.bmi} (${metrics.bmi_category}) · BMR ${metrics.bmr} · TDEE ${metrics.tdee} kcal` : "Set height, weight & age in Profile for personalized targets"}</p>
            </div>
          </div>
          <button class="btn btn-manage-orange btn-sm" id="dash-go-food">Log Food</button>
        </div>
        <div class="calorie-metrics-row">
          <div class="calorie-metric">
            <div class="muted small">Target</div>
            <div class="calorie-metric-val">${cal.target} kcal</div>
          </div>
          <div class="calorie-metric">
            <div class="muted small">Eaten</div>
            <div class="calorie-metric-val">${cal.eaten} kcal</div>
          </div>
          <div class="calorie-metric">
            <div class="muted small">Remaining</div>
            <div class="calorie-metric-val">${cal.remaining} kcal</div>
          </div>
        </div>
        <div class="calorie-progress-track" role="progressbar" aria-valuenow="${cal.progress_pct}" aria-valuemin="0" aria-valuemax="100">
          <div class="calorie-progress-fill" style="width:${cal.progress_pct}%;"></div>
        </div>
      </div>

      <div class="grid-4">
        <div class="card stat-card stat-card--orange">
          <div class="stat-top">
            <span class="stat-badge stat-badge--orange" aria-hidden="true">🥗</span>
            <span class="stat-label">Protein &amp; Fiber</span>
          </div>
          <span class="stat-value">${s.today_macros.protein_g}g P</span>
          <span class="muted small">${s.today_macros.fiber_g}g fiber · ${s.today_macros.carbs_g}g carbs</span>
          <img class="stat-photo" src="/static/images/stat-meals.jpg" alt="" aria-hidden="true" />
        </div>

        <div class="card stat-card stat-card--green">
          <div class="stat-top">
            <span class="stat-badge stat-badge--green" aria-hidden="true">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="14" cy="4" r="2"/><path d="M10 21l2-6 3 2v4"/><path d="M7 13l4-4 3 2 3-3"/></svg>
            </span>
            <span class="stat-label">Movement Today</span>
          </div>
          <span class="stat-value">${s.today_activity_minutes} min</span>
          <span class="muted small">${s.weekly_activity_minutes} min this week</span>
          <img class="stat-photo" src="/static/images/stat-shoe.jpg" alt="" aria-hidden="true" />
        </div>

        <div class="card stat-card stat-card--pink">
          <div class="stat-top">
            <span class="stat-badge stat-badge--pink" aria-hidden="true">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/></svg>
            </span>
            <span class="stat-label">Hydration Today</span>
          </div>
          <span class="stat-value">${s.today_hydration_ml} ml</span>
          <span class="muted small">Goal: ${s.hydration_goal_ml} ml</span>
          <img class="stat-photo" src="/static/images/stat-bottle.jpg" alt="" aria-hidden="true" />
        </div>

        <div class="card stat-card stat-card--yellow">
          <div class="stat-top">
            <span class="stat-badge stat-badge--yellow" aria-hidden="true">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/></svg>
            </span>
            <span class="stat-label">Latest Sleep</span>
          </div>
          <span class="stat-value">${s.latest_sleep_hours} hrs</span>
          <span class="muted small">Goal: ${s.sleep_goal_hours} hrs</span>
          <img class="stat-photo" src="/static/images/stat-bed.jpg" alt="" aria-hidden="true" />
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <div style="display:flex;align-items:center;gap:0.55rem;">
              <svg class="summary-icon summary-icon--green" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 20V10"/><path d="M12 20V4"/><path d="M6 20v-6"/></svg>
              <h3>Weekly Movement (min)</h3>
            </div>
            <span class="pill pill-green"><span class="status-dot"></span> Active Minutes</span>
          </div>
          <div class="chart-box"><canvas id="dash-activity-chart"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header">
            <div style="display:flex;align-items:center;gap:0.55rem;">
              <svg class="summary-icon" style="color:var(--pink);" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/></svg>
              <h3>Daily Hydration (ml)</h3>
            </div>
            <span class="pill pill-pink"><span class="status-dot"></span> Hydration (ml)</span>
          </div>
          <div class="chart-box"><canvas id="dash-hydration-chart"></canvas></div>
        </div>
      </div>

      <div class="card">
        <div class="card-header" style="margin-bottom:0.5rem;">
          <div style="display:flex;align-items:center;gap:0.85rem;">
            <img class="summary-photo" src="/static/images/thumb-activity.jpg" alt="" aria-hidden="true" />
            <div>
              <div style="display:flex;align-items:center;gap:0.45rem;">
                <svg class="summary-icon summary-icon--green" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="14" cy="4" r="2"/><path d="M10 21l2-6 3 2v4"/><path d="M7 13l4-4 3 2 3-3"/></svg>
                <h3>Today's Activities</h3>
              </div>
              ${!todayActs.length ? `<p class="muted small" style="margin-top:0.2rem;">No activities logged today yet.</p>` : ""}
            </div>
          </div>
          <button class="btn btn-manage-green btn-sm" id="dash-go-act">Manage</button>
        </div>
        ${todayActs.length ? `<div class="stack-sm" style="margin-top:0.75rem;">
          ${todayActs.map((a) => `
            <div class="list-item">
              <div>
                <strong>${esc(a.activity_name)}</strong>
                <div class="muted small">${esc(a.activity_type)} · ${esc(a.intensity)}</div>
              </div>
              <span class="pill pill-green">${a.duration_minutes} min</span>
            </div>`).join("")}
        </div>` : ""}
      </div>

      <div class="card">
        <div class="card-header"><h3>Personalised Wellness Suggestions</h3></div>
        <div class="grid-2">
          ${dash.suggestions.map((sg) => `
            <div class="list-item" style="align-items:flex-start;flex-direction:column;">
              <span class="pill pill-green">${esc(sg.category)}</span>
              <strong>${esc(sg.title)}</strong>
              <p class="muted small">${esc(sg.detail)}</p>
            </div>`).join("")}
        </div>
      </div>
    </div>
  `;

  document.getElementById("dash-go-food").addEventListener("click", () => navigate("food"));
  document.getElementById("dash-go-act").addEventListener("click", () => navigate("activity"));

  renderChart("dash-activity-chart", {
    type: "line",
    data: {
      labels: dash.charts.labels,
      datasets: [{
        label: "Active Minutes",
        data: dash.charts.activity_minutes,
        borderColor: "#55B98A",
        backgroundColor: "rgba(85, 185, 138, 0.14)",
        pointBackgroundColor: "#FFFFFF",
        pointBorderColor: "#55B98A",
        pointBorderWidth: 2.5,
        pointRadius: 4.5,
        fill: true,
        tension: 0.35,
      }],
    },
  });

  renderChart("dash-hydration-chart", {
    type: "line",
    data: {
      labels: dash.charts.labels,
      datasets: [{
        label: "Hydration (ml)",
        data: dash.charts.hydration_ml,
        borderColor: "#E879A9",
        backgroundColor: "rgba(232, 121, 169, 0.14)",
        pointBackgroundColor: "#FFFFFF",
        pointBorderColor: "#E879A9",
        pointBorderWidth: 2.5,
        pointRadius: 4.5,
        fill: true,
        tension: 0.35,
      }],
    },
  });
}

// ==================== 2. AI ASSISTANT ====================
async function renderAssistant() {
  state.conversations = await apiRequest("/api/chat/conversations");
  if (!state.activeConversationId && state.conversations.length) {
    state.activeConversationId = state.conversations[0].id;
  }
  if (state.activeConversationId) {
    state.messages = await apiRequest(`/api/chat/conversations/${state.activeConversationId}/messages`);
  } else {
    state.messages = [];
  }

  const prompts = [
    "I had two idlis and sambar for breakfast",
    "I played badminton for 45 minutes",
    "I drank 500 ml of water",
    "Suggest a balanced Indian dinner",
  ];

  document.getElementById("page-content").innerHTML = `
    <div class="chat-layout">
      <div class="card chat-sidebar">
        <button class="btn btn-primary btn-sm" id="new-chat-btn">+ New Conversation</button>
        <button class="btn btn-danger btn-sm" id="clear-chat-btn">Clear Current Chat</button>
        <div class="stack-sm">
          ${state.conversations.map((c) => `
            <button class="nav-item ${c.id === state.activeConversationId ? "active" : ""}" data-convo-id="${c.id}">
              <span>💬</span> ${esc(c.title)}
            </button>`).join("")}
        </div>
      </div>

      <div class="card chat-main">
        <div id="chat-messages" class="chat-messages">
          ${renderMessagesHtml(state.messages)}
        </div>
        <div class="chat-suggestions">
          ${prompts.map((p) => `<button class="chip" data-prompt="${esc(p)}">${esc(p)}</button>`).join("")}
        </div>
        <div id="voice-status" class="voice-status hidden" aria-live="polite"></div>
        <form id="chat-form" class="chat-input-row">
          <input id="chat-input" type="text" placeholder="Tell me what you ate, how you moved, or ask a nutrition question..." required />
          <button type="button" id="chat-mic-btn" class="btn btn-mic" aria-label="Voice dictation" aria-pressed="false" title="Speak to dictate">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>
          </button>
          <button type="submit" class="btn btn-primary">Send</button>
        </form>
      </div>
    </div>
  `;

  const msgBox = document.getElementById("chat-messages");
  msgBox.scrollTop = msgBox.scrollHeight;

  const micBtn = document.getElementById("chat-mic-btn");
  const voiceStatus = document.getElementById("voice-status");
  const chatInput = document.getElementById("chat-input");
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  const hasMediaRecorder = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);

  const setMicVisual = (active, statusText = "") => {
    isListening = active;
    micBtn.classList.toggle("listening", active);
    micBtn.setAttribute("aria-pressed", active ? "true" : "false");
    if (statusText) {
      voiceStatus.textContent = statusText;
      voiceStatus.classList.remove("hidden");
    } else if (!active) {
      voiceStatus.classList.add("hidden");
    }
  };

  const startMediaRecorderFallback = async () => {
    if (!hasMediaRecorder) {
      setMicVisual(false, "Voice recording is not supported in this browser. Please type your message.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      activeMediaStream = stream;
      const chunks = [];
      const recorder = new MediaRecorder(stream);
      activeMediaRecorder = recorder;

      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = async () => {
        const mimeType = recorder.mimeType || "audio/webm";
        if (activeMediaStream) {
          activeMediaStream.getTracks().forEach((t) => t.stop());
          activeMediaStream = null;
        }
        if (!chunks.length) {
          setMicVisual(false);
          return;
        }
        setMicVisual(false, "Transcribing audio...");
        try {
          const blob = new Blob(chunks, { type: mimeType });
          const base64 = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onloadend = () => {
              const res = String(reader.result || "");
              resolve(res.includes(",") ? res.split(",")[1] : res);
            };
            reader.onerror = reject;
            reader.readAsDataURL(blob);
          });
          const resp = await apiRequest("/api/chat/transcribe", {
            method: "POST",
            body: JSON.stringify({ audio_base64: base64, mime_type: mimeType, lang: "en-IN" }),
          });
          if (resp.available && resp.transcript) {
            chatInput.value = [chatInput.value.trim(), resp.transcript.trim()].filter(Boolean).join(" ");
            voiceStatus.classList.add("hidden");
          } else {
            setMicVisual(false, resp.detail || "Transcription unavailable. Please type your message.");
          }
        } catch (err) {
          setMicVisual(false, err.message || "Could not transcribe audio. Please type your message.");
        }
      };

      recorder.start();
      setMicVisual(true, "🎙 Listening (audio fallback)... click mic again to transcribe");
    } catch (err) {
      setMicVisual(false, "Microphone access denied or unavailable. You can type your message.");
    }
  };

  if (!SpeechRec && !hasMediaRecorder) {
    micBtn.disabled = true;
    micBtn.title = "Voice dictation is not supported in this browser.";
  } else {
    let baseText = "";
    let finalTranscript = "";

    const startSpeechRecognition = (langCode) => {
      const rec = new SpeechRec();
      rec.continuous = true;
      rec.interimResults = true;
      rec.lang = langCode;
      activeRecognition = rec;
      baseText = chatInput.value.trim();
      finalTranscript = "";

      rec.onstart = () => {
        setMicVisual(true, "🎙 Listening... speak naturally (click mic again to stop)");
      };

      rec.onresult = (event) => {
        let interim = "";
        finalTranscript = "";
        for (let i = 0; i < event.results.length; i++) {
          const chunk = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += chunk + " ";
          } else {
            interim += chunk;
          }
        }
        chatInput.value = [baseText, finalTranscript.trim(), interim.trim()].filter(Boolean).join(" ");
      };

      rec.onerror = (event) => {
        if (event.error === "language-not-supported" && langCode === "en-IN") {
          stopVoiceRecognition();
          startSpeechRecognition("en-US");
          return;
        }
        if ((event.error === "network" || event.error === "service-not-allowed") && hasMediaRecorder) {
          stopVoiceRecognition();
          startMediaRecorderFallback();
          return;
        }
        stopVoiceRecognition();
        const messagesMap = {
          "not-allowed": "Microphone permission denied. Please allow mic access or type your message.",
          "service-not-allowed": "Speech service unavailable. You can still type your message.",
          "no-speech": "No speech detected. Click the mic to try again.",
          "audio-capture": "No microphone found on this device.",
          "network": "Browser speech service unreachable. You can type your message directly.",
        };
        setMicVisual(false, messagesMap[event.error] || `Voice input stopped (${event.error}).`);
      };

      rec.onend = () => {
        if (activeMediaRecorder && activeMediaRecorder.state === "recording") return;
        isListening = false;
        micBtn.classList.remove("listening");
        micBtn.setAttribute("aria-pressed", "false");
        if (voiceStatus.textContent.includes("Listening...")) {
          voiceStatus.classList.add("hidden");
        }
      };

      try {
        rec.start();
      } catch {
        stopVoiceRecognition();
      }
    };

    micBtn.addEventListener("click", () => {
      if (isListening) {
        stopVoiceRecognition();
      } else if (SpeechRec) {
        startSpeechRecognition("en-IN");
      } else {
        startMediaRecorderFallback();
      }
    });
  }

  document.querySelectorAll("[data-convo-id]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      state.activeConversationId = Number(btn.dataset.convoId);
      await renderAssistant();
    });
  });

  document.getElementById("new-chat-btn").addEventListener("click", async () => {
    const convo = await apiRequest("/api/chat/conversations", { method: "POST" });
    state.activeConversationId = convo.id;
    await renderAssistant();
  });

  document.getElementById("clear-chat-btn").addEventListener("click", async () => {
    if (!state.activeConversationId) return;
    await apiRequest(`/api/chat/conversations/${state.activeConversationId}/messages`, { method: "DELETE" });
    toast("Chat history cleared.");
    await renderAssistant();
  });

  document.querySelectorAll(".chip[data-prompt]").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.getElementById("chat-input").value = chip.dataset.prompt;
      document.getElementById("chat-form").requestSubmit();
    });
  });

  document.getElementById("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    stopVoiceRecognition();
    const input = document.getElementById("chat-input");
    const text = input.value.trim();
    if (!text) return;
    input.value = "";

    const typingId = "typing-indicator";
    msgBox.insertAdjacentHTML("beforeend", `<div id="${typingId}" class="msg-row assistant"><div class="msg-avatar">AI</div><div class="msg-bubble muted">Thinking...</div></div>`);
    msgBox.scrollTop = msgBox.scrollHeight;

    try {
      const res = await apiRequest("/api/chat/message", {
        method: "POST",
        body: JSON.stringify({ message: text, conversation_id: state.activeConversationId }),
      });
      state.activeConversationId = res.conversation.id;
      if (res.actions_applied?.length) {
        toast(`Saved ${res.actions_applied.length} log(s) to your journal.`);
      }
      await renderAssistant();
    } catch (err) {
      document.getElementById(typingId)?.remove();
      toast(err.message, true);
    }
  });
}

function renderMessagesHtml(messages) {
  if (!messages.length) {
    return `<p class="muted small">Start a conversation with your personal AI wellness assistant.</p>`;
  }
  return messages.map((m) => {
    const isUser = m.role === "user";
    const time = new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const actions = m.metadata_json?.actions_applied || [];
    return `
      <div class="msg-row ${isUser ? "user" : "assistant"}">
        <div class="msg-avatar">${isUser ? "You" : "AI"}</div>
        <div class="msg-bubble">
          <div>${esc(m.content)}</div>
          ${actions.length ? `<div style="margin-top:0.45rem;display:flex;flex-wrap:wrap;gap:0.3rem;">${actions.map((a) => `<span class="pill pill-accent">✓ ${esc(a.label)}</span>`).join("")}</div>` : ""}
          <div class="msg-time">${esc(time)}</div>
        </div>
      </div>`;
  }).join("");
}

// ==================== 3. FOOD JOURNAL ====================
async function renderFoodJournal() {
  const foods = await apiRequest("/api/foods");
  document.getElementById("page-content").innerHTML = `
    <div class="stack-md">
      <div class="card">
        <div class="card-header">
          <h3>Log Meal or Beverage</h3>
          <span class="muted small">Nutrition values are approximate estimates from our curated database</span>
        </div>
        <form id="food-form" class="grid-3">
          <div class="field">
            <label for="food-meal">Meal Type</label>
            <select id="food-meal">
              <option value="breakfast">Breakfast</option>
              <option value="lunch">Lunch</option>
              <option value="dinner">Dinner</option>
              <option value="snack">Snack</option>
              <option value="beverage">Beverage</option>
            </select>
          </div>
          <div class="field">
            <label for="food-name">Food Name (e.g., Idli, Dosa, Roti, Dal)</label>
            <input id="food-name" type="text" list="food-suggestions-list" required placeholder="Search or type food..." />
            <datalist id="food-suggestions-list"></datalist>
          </div>
          <div class="field">
            <label for="food-qty">Quantity</label>
            <input id="food-qty" type="number" step="0.25" min="0.25" max="50" value="1" required />
          </div>
          <div class="field">
            <label for="food-unit">Serving Unit (optional)</label>
            <input id="food-unit" type="text" placeholder="piece / bowl / cup" />
          </div>
          <div class="field">
            <label for="food-notes">Notes (optional)</label>
            <input id="food-notes" type="text" placeholder="Home-cooked" />
          </div>
          <div class="field" style="justify-content:flex-end;">
            <button type="submit" class="btn btn-primary">Add to Food Journal</button>
          </div>
        </form>
      </div>

      <div class="card">
        <div class="card-header"><h3>Saved Food History</h3></div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th><th>Meal</th><th>Food</th><th>Serving</th><th>Est. Nutrition</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              ${foods.length ? foods.map((f) => `
                <tr>
                  <td>${esc(f.log_date)}</td>
                  <td><span class="pill pill-blue">${esc(f.meal_type)}</span></td>
                  <td><strong>${esc(f.food_name)}</strong><div class="muted small">${esc(f.uncertainty_note)}</div></td>
                  <td>${f.quantity} ${esc(f.serving_unit)} (${f.serving_grams}g)</td>
                  <td>~${f.calories_est} kcal · P ${f.protein_g}g · C ${f.carbs_g}g · F ${f.fat_g}g</td>
                  <td>
                    <button class="btn btn-secondary btn-sm" data-edit-food="${f.id}">Edit</button>
                    <button class="btn btn-danger btn-sm" data-del-food="${f.id}">Delete</button>
                  </td>
                </tr>`).join("") : `<tr><td colspan="6" class="muted">No food entries yet.</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;

  const foodInput = document.getElementById("food-name");
  foodInput.addEventListener("input", async () => {
    const items = await apiRequest(`/api/nutrition/search?q=${encodeURIComponent(foodInput.value)}`);
    const dl = document.getElementById("food-suggestions-list");
    dl.innerHTML = items.slice(0, 12).map((i) => `<option value="${esc(i.name)}"></option>`).join("");
  });

  document.getElementById("food-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/foods", {
        method: "POST",
        body: JSON.stringify({
          meal_type: document.getElementById("food-meal").value,
          food_name: foodInput.value.trim(),
          quantity: Number(document.getElementById("food-qty").value),
          serving_unit: document.getElementById("food-unit").value.trim() || null,
          notes: document.getElementById("food-notes").value.trim() || null,
        }),
      });
      toast("Food entry saved!");
      await renderFoodJournal();
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.querySelectorAll("[data-del-food]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiRequest(`/api/foods/${btn.dataset.delFood}`, { method: "DELETE" });
      toast("Food entry deleted.");
      await renderFoodJournal();
    });
  });

  document.querySelectorAll("[data-edit-food]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = foods.find((f) => f.id === Number(btn.dataset.editFood));
      if (!item) return;
      document.getElementById("edit-food-id").value = item.id;
      document.getElementById("edit-food-name").value = item.food_name;
      document.getElementById("edit-food-meal").value = item.meal_type;
      document.getElementById("edit-food-qty").value = item.quantity;
      document.getElementById("edit-food-unit").value = item.serving_unit;
      document.getElementById("edit-food-modal").classList.remove("hidden");
    });
  });
}

// ==================== 4. ACTIVITY TRACKER ====================
async function renderActivityTracker() {
  const activities = await apiRequest("/api/activities");
  document.getElementById("page-content").innerHTML = `
    <div class="stack-md">
      <div class="card">
        <div class="card-header"><h3>Log Physical Activity</h3></div>
        <form id="activity-form" class="grid-3">
          <div class="field">
            <label for="act-type">Category</label>
            <select id="act-type">
              <option value="walking">Walking</option>
              <option value="running">Running</option>
              <option value="cycling">Cycling</option>
              <option value="gym">Gym Workout</option>
              <option value="sports">Sports</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div class="field">
            <label for="act-name">Activity Name</label>
            <input id="act-name" type="text" required placeholder="Badminton / Morning Walk" />
          </div>
          <div class="field">
            <label for="act-duration">Duration (minutes)</label>
            <input id="act-duration" type="number" min="1" max="1440" value="30" required />
          </div>
          <div class="field">
            <label for="act-intensity">Intensity</label>
            <select id="act-intensity">
              <option value="light">Light</option>
              <option value="moderate" selected>Moderate</option>
              <option value="vigorous">Vigorous</option>
            </select>
          </div>
          <div class="field">
            <label for="act-notes">Notes (optional)</label>
            <input id="act-notes" type="text" placeholder="Felt energized" />
          </div>
          <div class="field" style="justify-content:flex-end;">
            <button type="submit" class="btn btn-primary">Log Activity</button>
          </div>
        </form>
      </div>

      <div class="card">
        <div class="card-header"><h3>Activity History</h3></div>
        <div class="stack-sm">
          ${activities.length ? activities.map((a) => `
            <div class="list-item">
              <div>
                <strong>${esc(a.activity_name)}</strong>
                <div class="muted small">${esc(a.log_date)} · ${esc(a.activity_type)} · ${esc(a.intensity)}</div>
              </div>
              <div style="display:flex;align-items:center;gap:0.6rem;">
                <span class="pill pill-accent">${a.duration_minutes} min</span>
                <button class="btn btn-danger btn-sm" data-del-act="${a.id}">Delete</button>
              </div>
            </div>`).join("") : `<p class="muted small">No activities logged yet.</p>`}
        </div>
      </div>
    </div>
  `;

  document.getElementById("activity-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/activities", {
        method: "POST",
        body: JSON.stringify({
          activity_type: document.getElementById("act-type").value,
          activity_name: document.getElementById("act-name").value.trim(),
          duration_minutes: Number(document.getElementById("act-duration").value),
          intensity: document.getElementById("act-intensity").value,
          notes: document.getElementById("act-notes").value.trim() || null,
        }),
      });
      toast("Activity logged!");
      await renderActivityTracker();
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.querySelectorAll("[data-del-act]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiRequest(`/api/activities/${btn.dataset.delAct}`, { method: "DELETE" });
      toast("Activity removed.");
      await renderActivityTracker();
    });
  });
}

// ==================== 5. WELLNESS TRACKER ====================
async function renderWellnessTracker() {
  const [hydrations, sleeps] = await Promise.all([
    apiRequest("/api/hydration"),
    apiRequest("/api/sleep"),
  ]);

  document.getElementById("page-content").innerHTML = `
    <div class="grid-2">
      <div class="card stack-sm">
        <div class="card-header"><h3>Hydration Tracker</h3></div>
        <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
          <button class="btn btn-secondary btn-sm" data-quick-water="250">+ 250 ml Glass</button>
          <button class="btn btn-secondary btn-sm" data-quick-water="500">+ 500 ml Bottle</button>
          <button class="btn btn-secondary btn-sm" data-quick-water="750">+ 750 ml Flask</button>
        </div>
        <form id="hydration-form" class="grid-2">
          <div class="field"><label>Amount (ml)</label><input id="hyd-ml" type="number" min="50" max="5000" value="300" required /></div>
          <div class="field"><label>Beverage</label><input id="hyd-bev" type="text" value="water" required /></div>
          <button type="submit" class="btn btn-primary" style="grid-column:span 2;">Log Hydration</button>
        </form>
        <div class="stack-sm">
          ${hydrations.slice(0, 8).map((h) => `
            <div class="list-item">
              <span>${esc(h.log_date)} · ${esc(h.beverage_type)}</span>
              <div>
                <span class="pill pill-blue">${h.amount_ml} ml</span>
                <button class="btn btn-danger btn-sm" data-del-hyd="${h.id}">✕</button>
              </div>
            </div>`).join("") || `<p class="muted small">No hydration logs yet.</p>`}
        </div>
      </div>

      <div class="card stack-sm">
        <div class="card-header"><h3>Sleep Tracker</h3></div>
        <form id="sleep-form" class="grid-2">
          <div class="field"><label>Duration (hours)</label><input id="sleep-hrs" type="number" step="0.5" min="1" max="24" value="7.5" required /></div>
          <div class="field">
            <label>Quality</label>
            <select id="sleep-quality">
              <option value="excellent">Excellent</option>
              <option value="good" selected>Good</option>
              <option value="fair">Fair</option>
              <option value="poor">Poor</option>
            </select>
          </div>
          <div class="field"><label>Bedtime</label><input id="sleep-bed" type="text" placeholder="10:30 PM" /></div>
          <div class="field"><label>Wake Time</label><input id="sleep-wake" type="text" placeholder="6:30 AM" /></div>
          <button type="submit" class="btn btn-primary" style="grid-column:span 2;">Log Sleep</button>
        </form>
        <div class="stack-sm">
          ${sleeps.slice(0, 8).map((s) => `
            <div class="list-item">
              <span>${esc(s.log_date)} · ${esc(s.quality)}</span>
              <div>
                <span class="pill pill-accent">${s.duration_hours} hrs</span>
                <button class="btn btn-danger btn-sm" data-del-sleep="${s.id}">✕</button>
              </div>
            </div>`).join("") || `<p class="muted small">No sleep logs yet.</p>`}
        </div>
      </div>
    </div>
  `;

  document.querySelectorAll("[data-quick-water]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiRequest("/api/hydration", {
        method: "POST",
        body: JSON.stringify({ amount_ml: Number(btn.dataset.quickWater), beverage_type: "water" }),
      });
      toast(`Added ${btn.dataset.quickWater} ml!`);
      await renderWellnessTracker();
    });
  });

  document.getElementById("hydration-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    await apiRequest("/api/hydration", {
      method: "POST",
      body: JSON.stringify({
        amount_ml: Number(document.getElementById("hyd-ml").value),
        beverage_type: document.getElementById("hyd-bev").value.trim(),
      }),
    });
    toast("Hydration logged!");
    await renderWellnessTracker();
  });

  document.getElementById("sleep-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    await apiRequest("/api/sleep", {
      method: "POST",
      body: JSON.stringify({
        duration_hours: Number(document.getElementById("sleep-hrs").value),
        quality: document.getElementById("sleep-quality").value,
        bedtime: document.getElementById("sleep-bed").value.trim() || null,
        wake_time: document.getElementById("sleep-wake").value.trim() || null,
      }),
    });
    toast("Sleep logged!");
    await renderWellnessTracker();
  });

  document.querySelectorAll("[data-del-hyd]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiRequest(`/api/hydration/${btn.dataset.delHyd}`, { method: "DELETE" });
      await renderWellnessTracker();
    });
  });

  document.querySelectorAll("[data-del-sleep]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiRequest(`/api/sleep/${btn.dataset.delSleep}`, { method: "DELETE" });
      await renderWellnessTracker();
    });
  });
}

// ==================== 6. PROGRESS CHARTS ====================
async function renderProgress() {
  const dash = await apiRequest("/api/dashboard");
  document.getElementById("page-content").innerHTML = `
    <div class="grid-2">
      <div class="card"><div class="card-header"><h3>Weekly Activity (minutes)</h3></div><div class="chart-box"><canvas id="prog-activity"></canvas></div></div>
      <div class="card"><div class="card-header"><h3>Daily Hydration (ml)</h3></div><div class="chart-box"><canvas id="prog-hydration"></canvas></div></div>
      <div class="card"><div class="card-header"><h3>Sleep Patterns (hours)</h3></div><div class="chart-box"><canvas id="prog-sleep"></canvas></div></div>
      <div class="card"><div class="card-header"><h3>Wellness Consistency &amp; Meals</h3></div><div class="chart-box"><canvas id="prog-wellness"></canvas></div></div>
    </div>
  `;

  renderChart("prog-activity", {
    type: "bar",
    data: { labels: dash.charts.labels, datasets: [{ label: "Minutes", data: dash.charts.activity_minutes, backgroundColor: "#55B98A", borderRadius: 8 }] },
  });
  renderChart("prog-hydration", {
    type: "line",
    data: { labels: dash.charts.labels, datasets: [{ label: "ml", data: dash.charts.hydration_ml, borderColor: "#E879A9", backgroundColor: "rgba(232, 121, 169, 0.16)", fill: true, tension: 0.35 }] },
  });
  renderChart("prog-sleep", {
    type: "line",
    data: { labels: dash.charts.labels, datasets: [{ label: "Sleep Hours", data: dash.charts.sleep_hours, borderColor: "#F29A50", backgroundColor: "rgba(242, 154, 80, 0.16)", fill: true, tension: 0.35 }] },
  });
  renderChart("prog-wellness", {
    type: "bar",
    data: {
      labels: dash.charts.labels,
      datasets: [
        { label: "Wellness Score (%)", data: dash.charts.wellness_trend, backgroundColor: "#55B98A", borderRadius: 6 },
        { label: "Meals Logged", data: dash.charts.meals_logged, backgroundColor: "#D6E83F", borderRadius: 6 },
      ],
    },
  });
}

// ==================== 7. PROFILE ====================
async function renderProfile() {
  const [p, dash] = await Promise.all([
    apiRequest("/api/profile"),
    apiRequest("/api/dashboard"),
  ]);
  state.profile = p;
  const m = dash.metrics || {};
  document.getElementById("page-content").innerHTML = `
    <div class="stack-md">
      <div class="card">
        <div class="card-header"><h3>Body &amp; Daily Energy Metrics</h3></div>
        <div class="grid-4">
          <div class="calorie-metric"><div class="muted small">BMI</div><div class="calorie-metric-val">${m.bmi ?? "—"}</div><div class="muted small">${esc(m.bmi_category || "Add height & weight")}</div></div>
          <div class="calorie-metric"><div class="muted small">BMR (Mifflin-St Jeor)</div><div class="calorie-metric-val">${m.bmr ? m.bmr + " kcal" : "—"}</div></div>
          <div class="calorie-metric"><div class="muted small">TDEE</div><div class="calorie-metric-val">${m.tdee ? m.tdee + " kcal" : "—"}</div></div>
          <div class="calorie-metric"><div class="muted small">Daily Calorie Target</div><div class="calorie-metric-val">${m.daily_calorie_target || 2000} kcal</div></div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><h3>Personal Wellness Profile</h3></div>
        <form id="profile-form" class="grid-2">
          <div class="field"><label>Name</label><input id="prof-name" type="text" value="${esc(p.name)}" required /></div>
          <div class="field"><label>Age</label><input id="prof-age-num" type="number" min="13" max="120" value="${esc(p.age ?? "")}" /></div>
          <div class="field"><label>Height (cm)</label><input id="prof-height" type="number" step="0.1" min="90" max="260" value="${esc(p.height_cm ?? "")}" /></div>
          <div class="field"><label>Weight (kg)</label><input id="prof-weight" type="number" step="0.1" min="25" max="350" value="${esc(p.weight_kg ?? "")}" /></div>
          <div class="field">
            <label>Sex</label>
            <select id="prof-sex">
              <option value="" ${!p.sex ? "selected" : ""}>Prefer not to say</option>
              <option value="male" ${p.sex === "male" ? "selected" : ""}>Male</option>
              <option value="female" ${p.sex === "female" ? "selected" : ""}>Female</option>
              <option value="other" ${p.sex === "other" ? "selected" : ""}>Other</option>
            </select>
          </div>
          <div class="field">
            <label>Activity Level</label>
            <select id="prof-activity-level">
              <option value="sedentary" ${p.activity_level === "sedentary" ? "selected" : ""}>Sedentary</option>
              <option value="light" ${p.activity_level === "light" ? "selected" : ""}>Lightly Active</option>
              <option value="moderate" ${(p.activity_level || "moderate") === "moderate" ? "selected" : ""}>Moderate</option>
              <option value="active" ${p.activity_level === "active" ? "selected" : ""}>Active</option>
              <option value="very_active" ${p.activity_level === "very_active" ? "selected" : ""}>Very Active</option>
            </select>
          </div>
          <div class="field"><label>Goal Weight (kg)</label><input id="prof-goal-weight" type="number" step="0.1" min="25" max="350" value="${esc(p.goal_weight_kg ?? "")}" /></div>
          <div class="field"><label>Target Date</label><input id="prof-target-date" type="date" value="${esc(p.target_date ?? "")}" /></div>
          <div class="field"><label>Age Range</label><input id="prof-age" type="text" value="${esc(p.age_range || "")}" /></div>
          <div class="field"><label>Dietary Preferences</label><input id="prof-diet" type="text" value="${esc((p.dietary_preferences || []).join(", "))}" /></div>
          <div class="field"><label>Food Allergies</label><input id="prof-allergies" type="text" value="${esc((p.food_allergies || []).join(", "))}" /></div>
          <div class="field"><label>Dietary Restrictions</label><input id="prof-restrictions" type="text" value="${esc((p.dietary_restrictions || []).join(", "))}" /></div>
          <div class="field"><label>Favourite Activities</label><input id="prof-activities" type="text" value="${esc((p.favourite_activities || []).join(", "))}" /></div>
          <div class="field"><label>Fitness Interests</label><input id="prof-fitness" type="text" value="${esc((p.fitness_interests || []).join(", "))}" /></div>
          <div class="field"><label>Wellness Goals</label><input id="prof-goals" type="text" value="${esc((p.wellness_goals || []).join(", "))}" /></div>
          <div class="field"><label>Typical Breakfast</label><input id="prof-bk" type="text" value="${esc(p.typical_breakfast || "")}" /></div>
          <div class="field"><label>Typical Lunch</label><input id="prof-lu" type="text" value="${esc(p.typical_lunch || "")}" /></div>
          <div class="field"><label>Typical Dinner</label><input id="prof-dn" type="text" value="${esc(p.typical_dinner || "")}" /></div>
          <div class="field"><label>Sleep Schedule</label><input id="prof-sleep" type="text" value="${esc(p.sleep_schedule || "")}" placeholder="11 PM – 7 AM" /></div>
          <button type="submit" class="btn btn-primary" style="grid-column:span 2;">Save Profile &amp; Recalculate Metrics</button>
        </form>
      </div>
    </div>
  `;

  document.getElementById("profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const numVal = (id) => {
      const v = document.getElementById(id).value;
      return v ? Number(v) : null;
    };
    state.profile = await apiRequest("/api/profile", {
      method: "PUT",
      body: JSON.stringify({
        name: document.getElementById("prof-name").value.trim(),
        age: numVal("prof-age-num"),
        height_cm: numVal("prof-height"),
        weight_kg: numVal("prof-weight"),
        sex: document.getElementById("prof-sex").value || null,
        activity_level: document.getElementById("prof-activity-level").value || "moderate",
        goal_weight_kg: numVal("prof-goal-weight"),
        target_date: document.getElementById("prof-target-date").value || null,
        age_range: document.getElementById("prof-age").value.trim() || null,
        dietary_preferences: splitCsv(document.getElementById("prof-diet").value),
        food_allergies: splitCsv(document.getElementById("prof-allergies").value),
        dietary_restrictions: splitCsv(document.getElementById("prof-restrictions").value),
        favourite_activities: splitCsv(document.getElementById("prof-activities").value),
        fitness_interests: splitCsv(document.getElementById("prof-fitness").value),
        wellness_goals: splitCsv(document.getElementById("prof-goals").value),
        typical_breakfast: document.getElementById("prof-bk").value.trim() || null,
        typical_lunch: document.getElementById("prof-lu").value.trim() || null,
        typical_dinner: document.getElementById("prof-dn").value.trim() || null,
        sleep_schedule: document.getElementById("prof-sleep").value.trim() || null,
      }),
    });
    toast("Profile & metrics updated!");
    await renderProfile();
  });
}

// ==================== 8. SETTINGS ====================
async function renderSettings() {
  const [prefs, providersRes] = await Promise.all([
    apiRequest("/api/preferences"),
    apiRequest("/api/chat/providers"),
  ]);
  state.preferences = prefs;

  document.getElementById("page-content").innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-header"><h3>App &amp; Wellness Preferences</h3></div>
        <form id="settings-form" class="stack-sm">
          <div class="field">
            <label>Daily Hydration Goal (ml)</label>
            <input id="set-hydration" type="number" min="500" max="6000" value="${prefs.hydration_goal_ml}" />
          </div>
          <div class="field">
            <label>Daily Sleep Goal (hours)</label>
            <input id="set-sleep" type="number" step="0.5" min="4" max="12" value="${prefs.sleep_goal_hours}" />
          </div>
          <div class="field">
            <label>AI Assistant Tone</label>
            <select id="set-tone">
              <option value="friendly" ${prefs.ai_tone === "friendly" ? "selected" : ""}>Friendly</option>
              <option value="concise" ${prefs.ai_tone === "concise" ? "selected" : ""}>Concise</option>
              <option value="encouraging" ${prefs.ai_tone === "encouraging" ? "selected" : ""}>Encouraging</option>
            </select>
          </div>
          <button type="submit" class="btn btn-primary">Save Settings</button>
        </form>
      </div>

      <div class="card">
        <div class="card-header"><h3>AI Provider Configuration Status</h3></div>
        <div class="stack-sm">
          ${providersRes.providers.map((p) => `
            <div class="list-item">
              <div>
                <strong>${esc(p.provider.toUpperCase())}</strong>
                <div class="muted small">${esc(p.model)} · ${esc(p.status)}</div>
              </div>
              <span class="pill ${p.active ? "pill-accent" : ""}">${p.active ? "Active" : "Standby"}</span>
            </div>`).join("")}
        </div>
      </div>
    </div>
  `;

  document.getElementById("settings-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const updated = await apiRequest("/api/preferences", {
      method: "PUT",
      body: JSON.stringify({
        theme: "light",
        hydration_goal_ml: Number(document.getElementById("set-hydration").value),
        sleep_goal_hours: Number(document.getElementById("set-sleep").value),
        ai_tone: document.getElementById("set-tone").value,
      }),
    });
    state.preferences = updated;
    toast("Settings saved!");
  });
}

// ==================== GLOBAL INIT ====================
document.addEventListener("DOMContentLoaded", () => {
  setupAuthListeners();

  document.querySelectorAll(".nav-item[data-page]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.page));
  });
  document.getElementById("logout-btn").addEventListener("click", logout);
  document.getElementById("quick-chat-btn").addEventListener("click", () => navigate("assistant"));
  document.getElementById("open-sidebar-btn").addEventListener("click", () => document.getElementById("sidebar").classList.add("open"));
  document.getElementById("close-sidebar-btn").addEventListener("click", () => document.getElementById("sidebar").classList.remove("open"));

  document.getElementById("close-food-modal").addEventListener("click", () => {
    document.getElementById("edit-food-modal").classList.add("hidden");
  });
  document.getElementById("edit-food-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("edit-food-id").value;
    await apiRequest(`/api/foods/${id}`, {
      method: "PUT",
      body: JSON.stringify({
        food_name: document.getElementById("edit-food-name").value.trim(),
        meal_type: document.getElementById("edit-food-meal").value,
        quantity: Number(document.getElementById("edit-food-qty").value),
        serving_unit: document.getElementById("edit-food-unit").value.trim(),
      }),
    });
    document.getElementById("edit-food-modal").classList.add("hidden");
    toast("Food entry updated!");
    await renderFoodJournal();
  });

  if (getToken()) {
    enterApp("dashboard");
  }
});
