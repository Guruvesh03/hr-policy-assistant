"use strict";

const SESSION_KEY = "hr_assistant_session_chat";
const REQUEST_TIMEOUT_MS = 45000;

async function fetchWithTimeout(url, options = {}, timeoutMs = REQUEST_TIMEOUT_MS) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

function isValidChatResponse(data) {
  return Boolean(
    data &&
      typeof data === "object" &&
      typeof data.answer === "string" &&
      (data.section === null || typeof data.section === "string") &&
      (data.status === "answered" || data.status === "not_covered")
  );
}

function isValidSectionsResponse(data) {
  return Boolean(
    data &&
      typeof data === "object" &&
      Array.isArray(data.sections) &&
      data.sections.every(
        (s) =>
          s &&
          typeof s === "object" &&
          typeof s.id === "string" &&
          typeof s.title === "string" &&
          typeof s.section === "string"
      )
  );
}

function isValidSectionDetail(data) {
  return Boolean(
    data &&
      typeof data === "object" &&
      typeof data.id === "string" &&
      typeof data.title === "string" &&
      typeof data.body === "string"
  );
}

const VIEW_META = {
  assistant: {
    breadcrumb: "Assistant",
    title: "HR Assistant",
    subtitle: "Find answers to company policies and employee guidelines.",
  },
  handbook: {
    breadcrumb: "Employee Handbook",
    title: "Employee Handbook",
    subtitle: "Browse and search active company policy chapters and sections.",
  },
  help: {
    breadcrumb: "Help & Support",
    title: "Help & Support",
    subtitle: "Guidance on using the assistant and reaching HR.",
  },
};

const sidebar = document.getElementById("sidebar");
const sidebarBackdrop = document.getElementById("sidebar-backdrop");
const openSidebarBtn = document.getElementById("open-sidebar-btn");
const closeSidebarBtn = document.getElementById("close-sidebar-btn");
const navItems = Array.from(document.querySelectorAll(".nav-item"));
const viewSections = {
  assistant: document.getElementById("view-assistant"),
  handbook: document.getElementById("view-handbook"),
  help: document.getElementById("view-help"),
};

const breadcrumbCurrent = document.getElementById("breadcrumb-current");
const pageTitle = document.getElementById("page-title");
const pageSubtitle = document.getElementById("page-subtitle");

const clearChatBtn = document.getElementById("clear-chat-btn");
const sidebarStatusDot = document.getElementById("sidebar-status-dot");
const sidebarStatusText = document.getElementById("sidebar-status-text");
const headerHandbookPill = document.getElementById("header-handbook-pill");
const headerHandbookText = document.getElementById("header-handbook-text");

const infoPanel = document.getElementById("info-panel");
const toggleInfoBtn = document.getElementById("toggle-info-btn");
const closeInfoBtn = document.getElementById("close-info-btn");
const infoSourceTitle = document.getElementById("info-source-title");
const infoSourceSubtitle = document.getElementById("info-source-subtitle");
const infoTopicsSkeleton = document.getElementById("info-topics-skeleton");
const infoTopicsEmpty = document.getElementById("info-topics-empty");
const infoTopicsList = document.getElementById("info-topics-list");

const chatScroll = document.getElementById("chat-scroll");
const welcomeState = document.getElementById("welcome-state");
const messagesList = document.getElementById("messages-list");
const composerForm = document.getElementById("composer-form");
const questionInput = document.getElementById("question-input");
const sendBtn = document.getElementById("send-btn");
const suggestedCards = Array.from(document.querySelectorAll(".suggested-card"));

const handbookSearch = document.getElementById("handbook-search");
const handbookMatchCount = document.getElementById("handbook-match-count");
const handbookLoadingState = document.getElementById("handbook-loading-state");
const handbookEmptyState = document.getElementById("handbook-empty-state");
const handbookEmptyTitle = document.getElementById("handbook-empty-title");
const handbookEmptyDesc = document.getElementById("handbook-empty-desc");
const retryHandbookBtn = document.getElementById("retry-handbook-btn");
const handbookBrowser = document.getElementById("handbook-browser");
const handbookToc = document.getElementById("handbook-toc");
const handbookReader = document.getElementById("handbook-reader");

let requestQueue = [];
let activeRequest = false;
let lastSubmittedQuestion = "";
let sessionMessages = [];

let handbookMeta = null;
let selectedSectionId = null;
let sectionLoadSeq = 0;

function createEl(tag, className, text) {
  const el = document.createElement(tag);
  if (className) {
    el.className = className;
  }
  if (text !== undefined) {
    el.textContent = text;
  }
  return el;
}

function nowTime() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function saveSessionMessages() {
  try {
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(sessionMessages));
  } catch (_err) {
    // Ignore storage quota or restricted-mode errors.
  }
}

function loadSessionMessages() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (!raw) {
      return [];
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch (_err) {
    return [];
  }
}

function setMobileNavOpen(open) {
  sidebar.classList.toggle("is-open", open);
  openSidebarBtn.setAttribute("aria-expanded", String(open));
  sidebarBackdrop.hidden = !(open || infoPanel.classList.contains("is-open-mobile"));
  if (open) {
    closeSidebarBtn.focus();
  }
}

function setMobileInfoOpen(open) {
  infoPanel.classList.toggle("is-open-mobile", open);
  toggleInfoBtn.setAttribute("aria-expanded", String(open));
  sidebarBackdrop.hidden = !(open || sidebar.classList.contains("is-open"));
  if (open) {
    closeInfoBtn.focus();
  }
}

function setActiveView(viewName) {
  const meta = VIEW_META[viewName] || VIEW_META.assistant;
  breadcrumbCurrent.textContent = meta.breadcrumb;
  pageTitle.textContent = meta.title;
  pageSubtitle.textContent = meta.subtitle;

  for (const btn of navItems) {
    const active = btn.dataset.view === viewName;
    btn.classList.toggle("is-active", active);
    if (active) {
      btn.setAttribute("aria-current", "page");
    } else {
      btn.removeAttribute("aria-current");
    }
  }

  for (const [key, sec] of Object.entries(viewSections)) {
    const active = key === viewName;
    sec.classList.toggle("is-active", active);
    sec.hidden = !active;
  }

  updateClearButtonState();
  setMobileNavOpen(false);
}

function updateClearButtonState() {
  const inAssistant = viewSections.assistant.classList.contains("is-active");
  clearChatBtn.hidden = !(inAssistant && sessionMessages.length > 0);
}

function updateSendButtonState() {
  sendBtn.disabled = activeRequest || !questionInput.value.trim();
}

function autoResizeInput() {
  questionInput.style.height = "auto";
  questionInput.style.height = `${Math.min(questionInput.scrollHeight, 140)}px`;
}

function scrollToBottom() {
  chatScroll.scrollTop = chatScroll.scrollHeight;
}

function extractSectionId(sectionText) {
  if (!sectionText) {
    return null;
  }
  const match = String(sectionText).match(/\b([A-Z]\.\d+|\d+\.\d+)\b/);
  return match ? match[1] : null;
}

function renderMessageElement(msg) {
  if (msg.role === "user") {
    const row = createEl("div", "message-row is-user");
    row.append(
      createEl("div", "message-role", "You"),
      createEl("div", "message-bubble", msg.text),
      createEl("div", "message-footer", msg.time)
    );
    return row;
  }

  if (msg.role === "error") {
    const row = createEl("div", "message-row is-assistant is-error");
    const bubble = createEl("div", "message-bubble", msg.text);
    const retry = createEl("button", "retry-btn", "Retry");
    retry.type = "button";
    retry.addEventListener("click", () => {
      sessionMessages = sessionMessages.filter((item) => item !== msg);
      row.remove();
      saveSessionMessages();
      enqueueQuestion(msg.failedQuestion, false);
    });
    row.append(
      createEl("div", "message-role", "HR Assistant"),
      bubble,
      retry,
      createEl("div", "message-footer", msg.time)
    );
    return row;
  }

  const notCovered = msg.status === "not_covered" || !msg.section;
  const row = createEl(
    "div",
    notCovered ? "message-row is-assistant is-not-covered" : "message-row is-assistant"
  );
  const bubble = createEl("div", "message-bubble", msg.text);
  const footer = createEl("div", "message-footer");

  if (notCovered) {
    footer.appendChild(
      createEl("span", "source-tag is-not-covered", "Not covered by handbook — Contact HR")
    );
  } else {
    const sid = extractSectionId(msg.section);
    if (sid) {
      const linkBtn = createEl("button", "source-tag source-tag-link", `Source: ${msg.section}`);
      linkBtn.type = "button";
      linkBtn.setAttribute("aria-label", `Open section ${msg.section} in Employee Handbook`);
      linkBtn.addEventListener("click", () => {
        setActiveView("handbook");
        selectHandbookSection(sid);
      });
      footer.appendChild(linkBtn);
    } else {
      footer.appendChild(createEl("span", "source-tag", `Source: ${msg.section}`));
    }
  }

  footer.appendChild(createEl("span", "", msg.time));
  row.append(createEl("div", "message-role", "HR Assistant"), bubble, footer);
  return row;
}

function renderAllSessionMessages() {
  messagesList.replaceChildren();
  if (!sessionMessages.length) {
    welcomeState.hidden = false;
    messagesList.hidden = true;
    updateClearButtonState();
    return;
  }

  welcomeState.hidden = true;
  messagesList.hidden = false;
  for (const msg of sessionMessages) {
    messagesList.appendChild(renderMessageElement(msg));
  }
  updateClearButtonState();
  scrollToBottom();
}

function appendMessageRecord(record) {
  sessionMessages.push(record);
  saveSessionMessages();
  welcomeState.hidden = true;
  messagesList.hidden = false;
  messagesList.appendChild(renderMessageElement(record));
  updateClearButtonState();
  scrollToBottom();
}

function appendLoadingBubble() {
  const row = createEl("div", "message-row is-assistant");
  const bubble = createEl("div", "message-bubble loading-bubble");
  bubble.append(createEl("span", "spinner"), createEl("span", "", "Searching handbook..."));
  row.appendChild(bubble);
  messagesList.appendChild(row);
  messagesList.setAttribute("aria-busy", "true");
  scrollToBottom();
  return row;
}

async function processQueue() {
  if (activeRequest || !requestQueue.length) {
    return;
  }

  const nextItem = requestQueue.shift();
  activeRequest = true;
  updateSendButtonState();

  const loadingRow = appendLoadingBubble();
  try {
    const resp = await fetchWithTimeout("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: nextItem.question }),
    });
    const payload = await resp.json().catch(() => null);
    loadingRow.remove();

    if (!resp.ok) {
      const detail = payload && typeof payload.detail === "string" ? payload.detail : "";
      appendMessageRecord({
        role: "error",
        text: detail || "Unable to reach the HR assistant.",
        failedQuestion: nextItem.question,
        time: nowTime(),
      });
    } else if (!isValidChatResponse(payload)) {
      appendMessageRecord({
        role: "error",
        text: "Received an unexpected response from the server.",
        failedQuestion: nextItem.question,
        time: nowTime(),
      });
    } else {
      appendMessageRecord({
        role: "assistant",
        text: payload.answer,
        section: payload.section,
        status: payload.status,
        time: nowTime(),
      });
    }
  } catch (err) {
    loadingRow.remove();
    const isTimeout = err && err.name === "AbortError";
    appendMessageRecord({
      role: "error",
      text: isTimeout
        ? "Request timed out (free-tier instances may take 30-60s to wake up). Please retry."
        : "Network error while contacting the assistant.",
      failedQuestion: nextItem.question,
      time: nowTime(),
    });
  } finally {
    messagesList.setAttribute("aria-busy", "false");
    activeRequest = false;
    lastSubmittedQuestion = "";
    updateSendButtonState();
    questionInput.focus();
    if (requestQueue.length) {
      processQueue();
    }
  }
}

function enqueueQuestion(rawQuestion, echoUser = true) {
  const question = rawQuestion.trim();
  if (!question) {
    return;
  }
  if ((activeRequest && question === lastSubmittedQuestion) || requestQueue.some((item) => item.question === question)) {
    return;
  }

  lastSubmittedQuestion = question;
  if (echoUser) {
    appendMessageRecord({ role: "user", text: question, time: nowTime() });
    questionInput.value = "";
    autoResizeInput();
    updateSendButtonState();
  }

  requestQueue.push({ question });
  processQueue();
}

function clearConversation() {
  if (activeRequest) {
    return;
  }
  requestQueue = [];
  sessionMessages = [];
  saveSessionMessages();
  renderAllSessionMessages();
  questionInput.focus();
}

function renderMarkdownBlocks(container, text) {
  const lines = text.split(/\r?\n/);
  let i = 0;

  while (i < lines.length) {
    const line = lines[i].trim();
    if (!line) {
      i += 1;
      continue;
    }

    if (line.startsWith("|")) {
      const tableLines = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        tableLines.push(lines[i].trim());
        i += 1;
      }
      const rows = tableLines
        .filter((row) => !/^\|[-|\s]+\|$/.test(row))
        .map((row) =>
          row
            .slice(1, -1)
            .split("|")
            .map((cell) => cell.trim())
        );
      if (rows.length) {
        const table = createEl("table", "reader-table");
        const thead = createEl("thead");
        const headTr = createEl("tr");
        for (const h of rows[0]) {
          headTr.appendChild(createEl("th", "", h));
        }
        thead.appendChild(headTr);
        table.appendChild(thead);

        const tbody = createEl("tbody");
        for (const dataRow of rows.slice(1)) {
          const tr = createEl("tr");
          for (const cell of dataRow) {
            tr.appendChild(createEl("td", "", cell));
          }
          tbody.appendChild(tr);
        }
        table.appendChild(tbody);
        const scrollWrap = createEl("div", "table-scroll");
        scrollWrap.appendChild(table);
        container.appendChild(scrollWrap);
      }
      continue;
    }

    if (line.startsWith("- ")) {
      const ul = createEl("ul");
      while (i < lines.length && lines[i].trim().startsWith("- ")) {
        ul.appendChild(createEl("li", "", lines[i].trim().slice(2)));
        i += 1;
      }
      container.appendChild(ul);
      continue;
    }

    const paraLines = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].trim().startsWith("|") &&
      !lines[i].trim().startsWith("- ")
    ) {
      paraLines.push(lines[i].trim());
      i += 1;
    }
    container.appendChild(createEl("p", "", paraLines.join(" ")));
  }
}

function renderReaderSkeleton() {
  const wrap = createEl("div", "handbook-skeleton");
  wrap.append(
    createEl("div", "skeleton-line w-40"),
    createEl("div", "skeleton-line w-85"),
    createEl("div", "skeleton-line w-70"),
    createEl("div", "skeleton-line w-60")
  );
  handbookReader.replaceChildren(wrap);
}

async function selectHandbookSection(sectionId) {
  selectedSectionId = sectionId;
  for (const btn of handbookToc.querySelectorAll(".toc-section-btn")) {
    btn.classList.toggle("is-selected", btn.dataset.sectionId === sectionId);
  }

  const seq = ++sectionLoadSeq;
  renderReaderSkeleton();

  try {
    const resp = await fetchWithTimeout(`/api/handbook/sections/${encodeURIComponent(sectionId)}`);
    if (seq !== sectionLoadSeq) {
      return;
    }
    const detail = await resp.json().catch(() => null);
    if (!resp.ok || !isValidSectionDetail(detail)) {
      const box = createEl("div", "empty-state");
      const msg =
        detail && typeof detail.detail === "string"
          ? detail.detail
          : "Could not load this section.";
      box.append(createEl("h2", "", "Section unavailable"), createEl("p", "", msg));
      handbookReader.replaceChildren(box);
      return;
    }

    handbookReader.replaceChildren();
    const header = createEl("div", "reader-header");
    const titleWrap = createEl("div");
    const chRef = detail.chapter_number
      ? `Chapter ${detail.chapter_number}: ${detail.chapter_title}`
      : detail.chapter_title;
    titleWrap.append(
      createEl("div", "reader-ref", `${chRef} — Section ${detail.id}`),
      createEl("h2", "reader-title", detail.title)
    );

    const askBtn = createEl("button", "btn-outline", "Ask Assistant about this");
    askBtn.type = "button";
    askBtn.addEventListener("click", () => {
      setActiveView("assistant");
      enqueueQuestion(`What does the handbook say about ${detail.title}?`);
    });

    header.append(titleWrap, askBtn);
    const bodyWrap = createEl("div", "reader-body");
    renderMarkdownBlocks(bodyWrap, detail.body || "");
    handbookReader.append(header, bodyWrap);
  } catch (_err) {
    if (seq !== sectionLoadSeq) {
      return;
    }
    const box = createEl("div", "empty-state");
    const retry = createEl("button", "btn-outline empty-retry-btn", "Retry");
    retry.type = "button";
    retry.addEventListener("click", () => selectHandbookSection(sectionId));
    box.append(
      createEl("h2", "", "Network error"),
      createEl("p", "", "Could not load section content from the backend."),
      retry
    );
    handbookReader.replaceChildren(box);
  }
}

function groupByChapter(sections) {
  const groups = [];
  const byKey = new Map();
  for (const sec of sections) {
    const label = sec.chapter_number
      ? `${sec.chapter_number}. ${sec.chapter_title}`
      : sec.chapter_title;
    if (!byKey.has(label)) {
      const group = { label, sections: [] };
      byKey.set(label, group);
      groups.push(group);
    }
    byKey.get(label).sections.push(sec);
  }
  return groups;
}

function renderHandbookToc(filterText, autoSelect = false) {
  if (!handbookMeta || !handbookMeta.sections.length) {
    handbookBrowser.hidden = true;
    handbookEmptyState.hidden = false;
    return;
  }

  handbookEmptyState.hidden = true;
  handbookBrowser.hidden = false;
  handbookToc.replaceChildren();

  const query = filterText.trim().toLowerCase();
  const groups = groupByChapter(handbookMeta.sections);
  let matchCount = 0;
  let firstSectionId = null;
  let selectedVisible = false;

  for (const grp of groups) {
    const grpMatches = grp.label.toLowerCase().includes(query);
    const matching = grp.sections.filter(
      (sec) => !query || grpMatches || sec.section.toLowerCase().includes(query)
    );
    if (!matching.length) {
      continue;
    }

    const div = createEl("div", "toc-chapter");
    div.appendChild(createEl("div", "toc-chapter-title", grp.label));

    for (const sec of matching) {
      matchCount += 1;
      if (!firstSectionId) {
        firstSectionId = sec.id;
      }
      if (sec.id === selectedSectionId) {
        selectedVisible = true;
      }
      const btn = createEl(
        "button",
        sec.id === selectedSectionId ? "toc-section-btn is-selected" : "toc-section-btn",
        sec.section
      );
      btn.type = "button";
      btn.dataset.sectionId = sec.id;
      btn.addEventListener("click", () => selectHandbookSection(sec.id));
      div.appendChild(btn);
    }
    handbookToc.appendChild(div);
  }

  handbookMatchCount.textContent = `${matchCount} section${matchCount === 1 ? "" : "s"}`;

  if (!matchCount) {
    const emptyBox = createEl("div", "empty-state");
    const clearSearchBtn = createEl("button", "btn-outline empty-retry-btn", "Clear search");
    clearSearchBtn.type = "button";
    clearSearchBtn.addEventListener("click", () => {
      handbookSearch.value = "";
      renderHandbookToc("", true);
      handbookSearch.focus();
    });
    emptyBox.append(
      createEl("h2", "", "No matching sections"),
      createEl("p", "", "No section headings match your search filter."),
      clearSearchBtn
    );
    handbookReader.replaceChildren(emptyBox);
    return;
  }

  if (autoSelect || !selectedVisible) {
    const targetId = selectedVisible ? selectedSectionId : firstSectionId;
    if (targetId) {
      selectHandbookSection(targetId);
    }
  }
}

function populateInfoPanel(meta) {
  infoSourceTitle.textContent = meta.title || "Employee Handbook";
  infoSourceSubtitle.textContent = meta.subtitle || "";
  infoTopicsSkeleton.hidden = true;
  infoTopicsList.replaceChildren();

  const groups = groupByChapter(meta.sections || []);
  if (!groups.length) {
    infoTopicsEmpty.hidden = false;
    return;
  }

  infoTopicsEmpty.hidden = true;
  for (const grp of groups) {
    const li = createEl("li");
    const btn = createEl("button", "topic-link", grp.label);
    btn.type = "button";
    btn.addEventListener("click", () => {
      setActiveView("handbook");
      if (grp.sections.length) {
        selectHandbookSection(grp.sections[0].id);
      }
    });
    li.appendChild(btn);
    infoTopicsList.appendChild(li);
  }
}

function setHealthStatus(healthy, text) {
  sidebarStatusDot.className = healthy ? "status-dot is-healthy" : "status-dot is-unhealthy";
  sidebarStatusText.textContent = healthy ? "System Operational" : "Handbook Unavailable";

  const pillDot = headerHandbookPill.querySelector(".status-dot");
  if (pillDot) {
    pillDot.className = healthy ? "status-dot is-healthy" : "status-dot is-unhealthy";
  }
  headerHandbookPill.className = healthy
    ? "availability-pill is-healthy"
    : "availability-pill is-unhealthy";
  headerHandbookText.textContent = text;
}

async function loadHandbookMetadata() {
  handbookLoadingState.hidden = false;
  handbookBrowser.hidden = true;
  handbookEmptyState.hidden = true;
  infoTopicsSkeleton.hidden = false;
  infoTopicsEmpty.hidden = true;

  try {
    const resp = await fetchWithTimeout("/api/handbook/sections");
    handbookLoadingState.hidden = true;
    infoTopicsSkeleton.hidden = true;

    const data = resp.ok ? await resp.json().catch(() => null) : null;
    if (!resp.ok || !isValidSectionsResponse(data)) {
      infoSourceTitle.textContent = "Handbook unavailable";
      infoSourceSubtitle.textContent = "";
      infoTopicsEmpty.hidden = false;
      handbookEmptyState.hidden = false;
      handbookEmptyTitle.textContent = "Handbook unavailable";
      handbookEmptyDesc.textContent = "The employee handbook could not be loaded from the server.";
      retryHandbookBtn.hidden = false;
      return;
    }

    handbookMeta = data;
    retryHandbookBtn.hidden = true;
    populateInfoPanel(handbookMeta);
    renderHandbookToc(handbookSearch.value, true);
  } catch (err) {
    handbookLoadingState.hidden = true;
    infoTopicsSkeleton.hidden = true;
    infoSourceTitle.textContent = "Handbook unavailable";
    infoTopicsEmpty.hidden = false;
    handbookEmptyState.hidden = false;
    handbookEmptyTitle.textContent = "Unable to load handbook";
    handbookEmptyDesc.textContent =
      err && err.name === "AbortError"
        ? "Handbook request timed out while waking up the server. Click Retry."
        : "Network error while contacting the backend service.";
    retryHandbookBtn.hidden = false;
  }
}

async function initializePortal() {
  sessionMessages = loadSessionMessages();
  renderAllSessionMessages();

  try {
    const healthResp = await fetchWithTimeout("/api/health");
    const healthData = healthResp.ok ? await healthResp.json().catch(() => null) : null;
    const ok = Boolean(healthResp.ok && healthData && healthData.handbook_loaded === true);
    setHealthStatus(ok, ok ? "Handbook ready" : "Handbook unavailable");
  } catch (_err) {
    setHealthStatus(false, "Service offline");
  }

  await loadHandbookMetadata();
}

for (const btn of navItems) {
  btn.addEventListener("click", () => setActiveView(btn.dataset.view));
}

for (const card of suggestedCards) {
  card.addEventListener("click", () => enqueueQuestion(card.dataset.question || ""));
}

composerForm.addEventListener("submit", (event) => {
  event.preventDefault();
  enqueueQuestion(questionInput.value);
});

questionInput.addEventListener("input", () => {
  autoResizeInput();
  updateSendButtonState();
});

questionInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!sendBtn.disabled) {
      enqueueQuestion(questionInput.value);
    }
  }
});

clearChatBtn.addEventListener("click", clearConversation);
retryHandbookBtn.addEventListener("click", loadHandbookMetadata);

handbookSearch.addEventListener("input", () => {
  renderHandbookToc(handbookSearch.value, false);
});

openSidebarBtn.addEventListener("click", () => setMobileNavOpen(true));
closeSidebarBtn.addEventListener("click", () => {
  setMobileNavOpen(false);
  openSidebarBtn.focus();
});
sidebarBackdrop.addEventListener("click", () => {
  setMobileNavOpen(false);
  setMobileInfoOpen(false);
});

toggleInfoBtn.addEventListener("click", () => {
  const isCompact = window.innerWidth <= 1080;
  if (isCompact) {
    const nextOpen = !infoPanel.classList.contains("is-open-mobile");
    setMobileInfoOpen(nextOpen);
  } else {
    const collapsed = infoPanel.classList.toggle("is-collapsed");
    toggleInfoBtn.setAttribute("aria-expanded", String(!collapsed));
  }
});

closeInfoBtn.addEventListener("click", () => {
  setMobileInfoOpen(false);
  toggleInfoBtn.focus();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    if (sidebar.classList.contains("is-open")) {
      setMobileNavOpen(false);
      openSidebarBtn.focus();
    }
    if (infoPanel.classList.contains("is-open-mobile")) {
      setMobileInfoOpen(false);
      toggleInfoBtn.focus();
    }
  }
});

document.addEventListener("DOMContentLoaded", () => {
  toggleInfoBtn.setAttribute("aria-expanded", String(window.innerWidth > 1080));
  updateSendButtonState();
  initializePortal();
});
