const app = document.getElementById("app");
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

const state = {
  user: null,
  emails: [],
  nextPageToken: null,
  selected: null,
  view: "inbox",
  modal: null,
  lastDraftId: null
};

function render() {
  const list = state.emails
    .map(
      (e) => `
      <div class="mail-row ${state.selected?.id === e.id ? "active" : ""}" data-id="${e.id}">
        <div class="from">${escapeHtml(e.from || "")}</div>
        <div class="subject">${escapeHtml(e.subject || "(no subject)")}</div>
        <div class="snippet">${escapeHtml(e.snippet || "")}</div>
      </div>
    `
    )
    .join("");

  const detail = state.selected
    ? `
      <h2>${escapeHtml(state.selected.subject || "(no subject)")}</h2>
      <div class="meta">
        <div><b>From:</b> ${escapeHtml(state.selected.payload?.headers?.find(h => h.name === "From")?.value || "")}</div>
        <div><b>To:</b> ${escapeHtml(state.selected.payload?.headers?.find(h => h.name === "To")?.value || "")}</div>
      </div>
      <pre class="raw">${escapeHtml(JSON.stringify(state.selected, null, 2))}</pre>
    `
    : `<p class="empty">Select an email to view.</p>`;

  const main = state.view === "compose"
    ? `
      <section class="compose">
        <h2>Compose Email</h2>
        <label>To</label>
        <input id="toInput" placeholder="recipient@example.com" />
        <label>Subject (optional)</label>
        <input id="subjectInput" placeholder="Subject" />
        <label>Body (optional)</label>
        <textarea id="bodyInput" placeholder="Write your email..."></textarea>
        <label>Attachments</label>
        <input id="fileInput" type="file" multiple />
        <button id="composeSendBtn">Create Draft</button>
        <p class="hint">Attachments are supported. Draft will be created first.</p>
      </section>
    `
    : state.view === "quick"
    ? `
      <section class="compose">
        <h2>Quick Compose</h2>
        <label>To</label>
        <input id="quickTo" placeholder="recipient@example.com" />
        <label>Topic</label>
        <input id="quickTopic" placeholder="What is this about?" />
        <label>Subject (optional)</label>
        <input id="quickSubject" placeholder="Subject" />
        <label>Body (optional)</label>
        <textarea id="quickBody" placeholder="Write body or leave empty for AI."></textarea>
        <label>Attachments</label>
        <input id="quickFileInput" type="file" multiple />
        <button id="quickSendBtn">Create Draft</button>
        <p class="hint">If Subject/Body empty, AI drafts from Topic.</p>

        <div class="divider"></div>
        <h3>Gmail Query</h3>
        <label>Ask about your Gmail</label>
        <input id="queryInput" placeholder="e.g. emails from bob about invoices last week" />
        <button id="queryBtn">Search</button>
        <pre id="queryResult" class="query-result"></pre>
      </section>
    `
    : `
      <main class="layout">
        <aside class="sidebar">
          <div class="toolbar">
            <button id="refreshBtn">Refresh</button>
            <button id="nextBtn" ${state.nextPageToken ? "" : "disabled"}>Next</button>
          </div>
          <div class="mail-list">${list || "<p class='empty'>No emails</p>"}</div>
        </aside>
        <section class="detail">
          ${detail}
        </section>
      </main>
    `;

  app.innerHTML = `
    <div class="app">
      <header class="header">
        <div>
          <h1>Mail</h1>
          <p class="status">${state.user ? `Logged in as ${state.user.email}` : "Not logged in"}</p>
        </div>
        <div class="actions">
          <button id="loginBtn">Login with Google</button>
          <button id="logoutBtn">Logout</button>
        </div>
      </header>

      <nav class="tabs">
        <button id="tabInbox" class="${state.view === "inbox" ? "active" : ""}">Inbox</button>
        <button id="tabCompose" class="${state.view === "compose" ? "active" : ""}">Compose</button>
        <button id="tabQuick" class="${state.view === "quick" ? "active" : ""}">Quick Compose</button>
      </nav>

      ${main}
    </div>

    ${state.modal ? `
      <div class="modal-backdrop">
        <div class="modal">
          <h3>Draft Preview</h3>
          <div><b>Subject:</b> ${escapeHtml(state.modal.subject || "")}</div>
          <pre>${escapeHtml(state.modal.body || "")}</pre>
          <div class="modal-actions">
            <button id="sendDraftBtn">Send</button>
            <button id="discardDraftBtn">Discard</button>
          </div>
        </div>
      </div>
    ` : ""}
  `;

  document.getElementById("loginBtn").onclick = () => {
    window.location.href = `${API_BASE}/auth/google/login`;
  };
  document.getElementById("logoutBtn").onclick = async () => {
    await fetch(`${API_BASE}/logout`, { credentials: "include" });
    state.user = null;
    render();
  };
  document.getElementById("tabInbox").onclick = () => { state.view = "inbox"; render(); };
  document.getElementById("tabCompose").onclick = () => { state.view = "compose"; render(); };
  document.getElementById("tabQuick").onclick = () => { state.view = "quick"; render(); };

  if (state.view === "inbox") {
    document.getElementById("refreshBtn").onclick = () => loadInbox();
    document.getElementById("nextBtn").onclick = () => loadInbox(state.nextPageToken);
    document.querySelectorAll(".mail-row").forEach((el) => {
      el.onclick = () => loadEmail(el.dataset.id);
    });
  } else {
    if (state.view === "compose") {
      document.getElementById("composeSendBtn").onclick = sendCompose;
    } else {
      document.getElementById("quickSendBtn").onclick = sendQuickCompose;
      document.getElementById("queryBtn").onclick = runQuery;
    }
  }

  if (state.modal) {
    document.getElementById("sendDraftBtn").onclick = sendDraft;
    document.getElementById("discardDraftBtn").onclick = discardDraft;
  }
}

async function loadMe() {
  const res = await fetch(`${API_BASE}/api/me`, { credentials: "include" });
  if (res.ok) {
    const data = await res.json();
    state.user = data.user || null;
  }
}

async function loadInbox(pageToken = null) {
  const url = new URL(`${API_BASE}/api/inbox`);
  if (pageToken) url.searchParams.set("page_token", pageToken);
  const res = await fetch(url, { credentials: "include" });
  const data = await res.json();
  if (!res.ok) {
    state.emails = [];
    state.nextPageToken = null;
    state.selected = { subject: "Error", payload: { headers: [] }, error: data.detail || data.error || "Failed to load inbox." };
    render();
    return;
  }
  const payload = data.result || data;
  state.emails = payload.messages || [];
  state.nextPageToken = payload.next_page_token || null;
  state.selected = null;
  render();
}

async function loadEmail(id) {
  const res = await fetch(`${API_BASE}/api/email/${id}`, { credentials: "include" });
  if (res.ok) {
    state.selected = await res.json();
    render();
  }
}

async function sendCompose() {
  const to = document.getElementById("toInput").value.trim();
  const subject = document.getElementById("subjectInput").value.trim();
  const body = document.getElementById("bodyInput").value.trim();
  const files = document.getElementById("fileInput").files;
  if (!to) return;

  const form = new FormData();
  form.append("to", to);
  form.append("subject", subject);
  form.append("body", body);
  for (const f of files) {
    form.append("files", f);
  }

  const res = await fetch(`${API_BASE}/api/draft`, {
    method: "POST",
    credentials: "include",
    body: form
  });
  const data = await res.json();
  state.lastDraftId = data.draft_id || null;
  state.modal = data.preview || { subject, body };
  render();
}

async function sendQuickCompose() {
  const to = document.getElementById("quickTo").value.trim();
  const topic = document.getElementById("quickTopic").value.trim();
  const subject = document.getElementById("quickSubject").value.trim();
  const body = document.getElementById("quickBody").value.trim();
  const files = document.getElementById("quickFileInput").files;
  if (!to) return;

  const form = new FormData();
  form.append("to", to);
  form.append("topic", topic);
  form.append("subject", subject);
  form.append("body", body);
  for (const f of files) {
    form.append("files", f);
  }

  const res = await fetch(`${API_BASE}/api/quick_draft`, {
    method: "POST",
    credentials: "include",
    body: form
  });
  const data = await res.json();
  state.lastDraftId = data.draft_id || null;
  state.modal = data.preview || { subject, body };
  render();
}

async function runQuery() {
  const q = document.getElementById("queryInput").value.trim();
  if (!q) return;
  const res = await fetch(`${API_BASE}/api/gmail_query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ query: q })
  });
  const data = await res.json();
  const el = document.getElementById("queryResult");
  const payload = data.result || data;
  el.textContent = JSON.stringify(payload, null, 2).slice(0, 4000);
}

async function sendDraft() {
  const res = await fetch(`${API_BASE}/api/send_draft`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ draft_id: state.lastDraftId })
  });
  const data = await res.json();
  if (!res.ok) {
    state.modal = { subject: "Send failed", body: data.detail || data.error || "Unknown error" };
    render();
    return;
  }
  state.modal = null;
  state.lastDraftId = null;
  state.view = "inbox";
  await loadInbox();
  render();
}

async function discardDraft() {
  const res = await fetch(`${API_BASE}/api/discard_draft`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ draft_id: state.lastDraftId })
  });
  const data = await res.json();
  if (!res.ok) {
    state.modal = { subject: "Discard failed", body: data.detail || data.error || "Unknown error" };
    render();
    return;
  }
  state.modal = null;
  state.lastDraftId = null;
  render();
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

async function init() {
  await loadMe();
  render();
  if (state.user) {
    await loadInbox();
  }
}

init();
