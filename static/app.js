"use strict";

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

const sidebarStatusDot = document.getElementById("sidebar-status-dot");
const sidebarStatusText = document.getElementById("sidebar-status-text");
const headerHandbookPill = document.getElementById("header-handbook-pill");
const headerHandbookText = document.getElementById("header-handbook-text");

const infoPanel = document.getElementById("info-panel");
const toggleInfoBtn = document.getElementById("toggle-info-btn");
const closeInfoBtn = document.getElementById("close-info-btn");
const infoSourceTitle = document.getElementById("info-source-title");
const infoSourceSubtitle = document.getElementById("info-source-subtitle");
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
const handbookEmptyState = document.getElementById("handbook-empty-state");
const handbookEmptyTitle = document.getElementById("handbook-empty-title");
const handbookEmptyDesc = document.getElementById("handbook-empty-desc");
const handbookBrowser = document.getElementById("handbook-browser");
const handbookToc = document.getElementById("handbook-toc");
const handbookReader = document.getElementById("handbook-reader");

let isSending = false;
let handbookData = null;
let selectedSectionId = null;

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

function setMobileNavOpen(open) {
  sidebar.classList.toggle("is-open", open);
  sidebarBackdrop.hidden = !open;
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

  setMobileNavOpen(false);
}

function updateSendButtonState() {
  sendBtn.disabled = isSending || !questionInput.value.trim();
}

function autoResizeInput() {
  questionInput.style.height = "auto";
  questionInput.style.height = `${Math.min(questionInput.scrollHeight, 140)}px`;
}

function scrollToBottom() {
  chatScroll.scrollTop = chatScroll.scrollHeight;
}

function appendUserMessage(text) {
  welcomeState.hidden = true;
  messagesList.hidden = false;

  const row = createEl("div", "message-row is-user");
  const bubble = createEl("div", "message-bubble", text);
  const footer = createEl("div", "message-footer", nowTime());
  row.append(bubble, footer);
  messagesList.appendChild(row);
  scrollToBottom();
}

function appendLoadingBubble() {
  const row = createEl("div", "message-row is-assistant");
  const bubble = createEl("div", "message-bubble loading-bubble");
  const spinner = createEl("span", "spinner");
  const label = createEl("span", "", "Searching handbook...");
  bubble.append(spinner, label);
  row.appendChild(bubble);
  messagesList.appendChild(row);
  scrollToBottom();
  return row;
}

function appendAssistantResponse(data) {
  const notCovered = data.status === "not_covered" || !data.section;
  const row = createEl(
    "div",
    notCovered ? "message-row is-assistant is-not-covered" : "message-row is-assistant"
  );
  const bubble = createEl("div", "message-bubble", data.answer);
  const footer = createEl("div", "message-footer");

  const badge = createEl(
    "span",
    notCovered ? "source-tag is-not-covered" : "source-tag",
    notCovered ? "Not covered in handbook — Contact HR" : `Source: ${data.section}`
  );
  const time = createEl("span", "", nowTime());
  footer.append(badge, time);
  row.append(bubble, footer);
  messagesList.appendChild(row);
  scrollToBottom();
}

function appendErrorBubble(message, failedQuestion) {
  const row = createEl("div", "message-row is-assistant is-error");
  const bubble = createEl("div", "message-bubble", message);
  const retry = createEl("button", "retry-btn", "Retry");
  retry.type = "button";
  retry.addEventListener("click", () => {
    row.remove();
    sendQuestion(failedQuestion, false);
  });
  const footer = createEl("div", "message-footer", nowTime());
  row.append(bubble, retry, footer);
  messagesList.appendChild(row);
  scrollToBottom();
}

async function sendQuestion(rawQuestion, echoUser = true) {
  const question = rawQuestion.trim();
  if (!question || isSending) {
    return;
  }

  isSending = true;
  updateSendButtonState();

  if (echoUser) {
    appendUserMessage(question);
    questionInput.value = "";
    autoResizeInput();
  }

  const loadingRow = appendLoadingBubble();
  try {
    const resp = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const payload = await resp.json().catch(() => ({}));
    loadingRow.remove();

    if (!resp.ok) {
      appendErrorBubble(payload.detail || "Unable to reach the HR assistant.", question);
      return;
    }
    appendAssistantResponse(payload);
  } catch (_err) {
    loadingRow.remove();
    appendErrorBubble("Network error while contacting the assistant.", question);
  } finally {
    isSending = false;
    updateSendButtonState();
    questionInput.focus();
  }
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
        container.appendChild(table);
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

function renderHandbookReader(chapter, section) {
  handbookReader.replaceChildren();
  selectedSectionId = section.id;

  const header = createEl("div", "reader-header");
  const titleWrap = createEl("div");
  const chRef = chapter.number ? `Chapter ${chapter.number}: ${chapter.title}` : chapter.title;
  titleWrap.appendChild(createEl("div", "reader-ref", `${chRef} — Section ${section.id}`));
  titleWrap.appendChild(createEl("h2", "reader-title", section.title));

  const askBtn = createEl("button", "btn-outline", "Ask Assistant about this");
  askBtn.type = "button";
  askBtn.addEventListener("click", () => {
    setActiveView("assistant");
    sendQuestion(`What does the handbook say about ${section.title}?`);
  });

  header.append(titleWrap, askBtn);
  handbookReader.appendChild(header);

  const bodyWrap = createEl("div", "reader-body");
  if (chapter.intro) {
    renderMarkdownBlocks(bodyWrap, chapter.intro);
  }
  renderMarkdownBlocks(bodyWrap, section.body);
  handbookReader.appendChild(bodyWrap);
}

function renderHandbookToc(filterText) {
  if (!handbookData || !handbookData.chapters.length) {
    handbookBrowser.hidden = true;
    handbookEmptyState.hidden = false;
    return;
  }

  handbookEmptyState.hidden = true;
  handbookBrowser.hidden = false;
  handbookToc.replaceChildren();

  const query = filterText.trim().toLowerCase();
  let matchCount = 0;
  let firstMatch = null;
  let selectedFound = null;

  for (const ch of handbookData.chapters) {
    const chLabel = ch.number ? `${ch.number}. ${ch.title}` : ch.title;
    const chMatches = chLabel.toLowerCase().includes(query);
    const matchingSections = ch.sections.filter(
      (sec) => !query || chMatches || sec.section.toLowerCase().includes(query)
    );
    if (!matchingSections.length) {
      continue;
    }

    const group = createEl("div", "toc-chapter");
    group.appendChild(createEl("div", "toc-chapter-title", chLabel));

    for (const sec of matchingSections) {
      matchCount += 1;
      if (!firstMatch) {
        firstMatch = { chapter: ch, section: sec };
      }
      if (sec.id === selectedSectionId) {
        selectedFound = { chapter: ch, section: sec };
      }
      const btn = createEl(
        "button",
        sec.id === selectedSectionId ? "toc-section-btn is-selected" : "toc-section-btn",
        sec.section
      );
      btn.type = "button";
      btn.addEventListener("click", () => {
        selectedSectionId = sec.id;
        renderHandbookToc(handbookSearch.value);
      });
      group.appendChild(btn);
    }
    handbookToc.appendChild(group);
  }

  handbookMatchCount.textContent = `${matchCount} section${matchCount === 1 ? "" : "s"}`;

  if (selectedFound) {
    renderHandbookReader(selectedFound.chapter, selectedFound.section);
  } else if (firstMatch) {
    selectedSectionId = firstMatch.section.id;
    renderHandbookReader(firstMatch.chapter, firstMatch.section);
    const firstBtn = handbookToc.querySelector(".toc-section-btn");
    if (firstBtn) {
      firstBtn.classList.add("is-selected");
    }
  } else {
    handbookReader.replaceChildren(
      createEl("p", "muted-text", "No section headings match your search.")
    );
  }
}

function populateInfoPanel(data) {
  infoSourceTitle.textContent = data.title || "Employee Handbook";
  infoSourceSubtitle.textContent = data.subtitle || "";
  infoTopicsList.replaceChildren();

  if (!data.chapters || !data.chapters.length) {
    infoTopicsEmpty.hidden = false;
    return;
  }

  infoTopicsEmpty.hidden = true;
  for (const ch of data.chapters) {
    const li = createEl("li");
    const label = ch.number ? `${ch.number}. ${ch.title}` : ch.title;
    const btn = createEl("button", "topic-link", label);
    btn.type = "button";
    btn.addEventListener("click", () => {
      if (ch.sections.length) {
        selectedSectionId = ch.sections[0].id;
      }
      setActiveView("handbook");
      renderHandbookToc(handbookSearch.value);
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

async function initializePortal() {
  try {
    const healthResp = await fetch("/api/health");
    if (!healthResp.ok) {
      setHealthStatus(false, "Handbook unavailable");
    } else {
      setHealthStatus(true, "Handbook ready");
    }
  } catch (_err) {
    setHealthStatus(false, "Service offline");
  }

  try {
    const hbResp = await fetch("/api/handbook");
    if (!hbResp.ok) {
      infoSourceTitle.textContent = "Handbook unavailable";
      infoSourceSubtitle.textContent = "";
      infoTopicsEmpty.hidden = false;
      handbookBrowser.hidden = true;
      handbookEmptyState.hidden = false;
      return;
    }
    handbookData = await hbResp.json();
    populateInfoPanel(handbookData);
    renderHandbookToc("");
  } catch (_err) {
    infoSourceTitle.textContent = "Handbook unavailable";
    infoTopicsEmpty.hidden = false;
    handbookBrowser.hidden = true;
    handbookEmptyState.hidden = false;
    handbookEmptyTitle.textContent = "Unable to load handbook";
    handbookEmptyDesc.textContent = "Check that the backend service is running.";
  }
}

for (const btn of navItems) {
  btn.addEventListener("click", () => setActiveView(btn.dataset.view));
}

for (const card of suggestedCards) {
  card.addEventListener("click", () => sendQuestion(card.dataset.question || ""));
}

composerForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendQuestion(questionInput.value);
});

questionInput.addEventListener("input", () => {
  autoResizeInput();
  updateSendButtonState();
});

questionInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!sendBtn.disabled) {
      sendQuestion(questionInput.value);
    }
  }
});

handbookSearch.addEventListener("input", () => {
  renderHandbookToc(handbookSearch.value);
});

openSidebarBtn.addEventListener("click", () => setMobileNavOpen(true));
closeSidebarBtn.addEventListener("click", () => setMobileNavOpen(false));
sidebarBackdrop.addEventListener("click", () => setMobileNavOpen(false));

toggleInfoBtn.addEventListener("click", () => {
  const isCompact = window.innerWidth <= 1080;
  if (isCompact) {
    const open = infoPanel.classList.toggle("is-open-mobile");
    toggleInfoBtn.setAttribute("aria-expanded", String(open));
  } else {
    const collapsed = infoPanel.classList.toggle("is-collapsed");
    toggleInfoBtn.setAttribute("aria-expanded", String(!collapsed));
  }
});

closeInfoBtn.addEventListener("click", () => {
  infoPanel.classList.remove("is-open-mobile");
  toggleInfoBtn.setAttribute("aria-expanded", "false");
});

document.addEventListener("DOMContentLoaded", () => {
  updateSendButtonState();
  initializePortal();
});
