"use strict";

const askForm = document.getElementById("ask-form");
const questionInput = document.getElementById("question-input");
const charCount = document.getElementById("char-count");
const askBtn = document.getElementById("ask-btn");
const clearBtn = document.getElementById("clear-btn");
const statusBadge = document.getElementById("status-badge");
const errorBanner = document.getElementById("error-banner");
const answerCard = document.getElementById("answer-card");
const answerStatus = document.getElementById("answer-status");
const answerSection = document.getElementById("answer-section");
const answerQuestionEcho = document.getElementById("answer-question-echo");
const answerText = document.getElementById("answer-text");
const quickPromptsWrap = document.getElementById("quick-prompts-wrap");
const quickPrompts = document.getElementById("quick-prompts");
const topicFilter = document.getElementById("topic-filter");
const topicsList = document.getElementById("topics-list");
const topicsCount = document.getElementById("topics-count");
const topicsEmpty = document.getElementById("topics-empty");
const historyList = document.getElementById("history-list");
const historyEmpty = document.getElementById("history-empty");
const clearHistoryBtn = document.getElementById("clear-history-btn");

let allSections = [];
let sessionHistory = [];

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

function showError(message) {
  errorBanner.textContent = message;
  errorBanner.hidden = false;
}

function clearError() {
  errorBanner.textContent = "";
  errorBanner.hidden = true;
}

function updateCharCount() {
  charCount.textContent = `${questionInput.value.length} / 2000`;
}

function renderAnswer(question, data) {
  const covered = Boolean(data.covered);
  answerCard.hidden = false;
  answerCard.classList.toggle("is-refusal", !covered);

  answerStatus.className = covered ? "pill pill-covered" : "pill pill-refusal";
  answerStatus.textContent = covered ? "Handbook Answer" : "Ask HR";
  answerSection.textContent = data.section ? `Section: ${data.section}` : "No matching section";
  answerQuestionEcho.textContent = question ? `Q: ${question}` : "Q: (empty input)";
  answerText.textContent = data.answer;
}

function renderHistory() {
  historyList.replaceChildren();
  historyEmpty.hidden = sessionHistory.length > 0;
  clearHistoryBtn.hidden = sessionHistory.length === 0;

  for (const item of sessionHistory) {
    const li = createEl("li", "history-item");
    const btn = createEl("button", "history-q", item.question || "(empty input)");
    btn.type = "button";
    btn.addEventListener("click", () => {
      questionInput.value = item.question;
      updateCharCount();
      submitQuestion(item.question);
    });
    const metaText = item.section ? `Section: ${item.section}` : "Ask HR (not covered)";
    const meta = createEl("div", "history-meta", metaText);
    li.append(btn, meta);
    historyList.appendChild(li);
  }
}

function renderTopics(filterText) {
  const query = filterText.trim().toLowerCase();
  const matches = allSections.filter((sec) => sec.section.toLowerCase().includes(query));
  topicsList.replaceChildren();
  topicsCount.textContent = `${matches.length}`;
  topicsEmpty.hidden = matches.length > 0;

  for (const sec of matches) {
    const li = createEl("li");
    const btn = createEl("button", "topic-btn", sec.section);
    btn.type = "button";
    btn.addEventListener("click", () => {
      const prompt = `What does the handbook say about ${sec.title}?`;
      questionInput.value = prompt;
      updateCharCount();
      submitQuestion(prompt);
    });
    li.appendChild(btn);
    topicsList.appendChild(li);
  }
}

function renderQuickPrompts(sections) {
  if (!sections.length) {
    return;
  }
  const step = Math.max(1, Math.floor(sections.length / 4));
  const picks = [];
  for (let i = 0; i < sections.length && picks.length < 4; i += step) {
    picks.push(sections[i]);
  }
  quickPrompts.replaceChildren();
  for (const sec of picks) {
    const chip = createEl("button", "chip", sec.title);
    chip.type = "button";
    chip.addEventListener("click", () => {
      const prompt = `What does the handbook say about ${sec.title}?`;
      questionInput.value = prompt;
      updateCharCount();
      submitQuestion(prompt);
    });
    quickPrompts.appendChild(chip);
  }
  quickPromptsWrap.hidden = false;
}

async function submitQuestion(question) {
  clearError();
  askBtn.disabled = true;
  askBtn.textContent = "Searching...";

  try {
    const resp = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const payload = await resp.json();
    if (!resp.ok) {
      showError(payload.detail || "Unable to get an answer right now.");
      return;
    }
    renderAnswer(question, payload);
    sessionHistory = [{ question, section: payload.section }, ...sessionHistory].slice(0, 15);
    renderHistory();
  } catch (_err) {
    showError("Network error while contacting the assistant service.");
  } finally {
    askBtn.disabled = false;
    askBtn.textContent = "Ask Assistant";
  }
}

async function loadInitialState() {
  try {
    const healthResp = await fetch("/api/health");
    if (!healthResp.ok) {
      statusBadge.className = "status-badge status-error";
      statusBadge.textContent = "Handbook unavailable";
      showError("Handbook is not loaded on the server.");
      return;
    }
    const health = await healthResp.json();
    statusBadge.className = "status-badge status-ready";
    statusBadge.textContent = `Ready · ${health.sections_count} active sections`;

    const secResp = await fetch("/api/sections");
    if (secResp.ok) {
      const secData = await secResp.json();
      allSections = secData.sections || [];
      renderTopics("");
      renderQuickPrompts(allSections);
    }
  } catch (_err) {
    statusBadge.className = "status-badge status-error";
    statusBadge.textContent = "Offline";
    showError("Could not reach the backend service.");
  }
}

askForm.addEventListener("submit", (event) => {
  event.preventDefault();
  submitQuestion(questionInput.value);
});

questionInput.addEventListener("input", updateCharCount);
questionInput.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    submitQuestion(questionInput.value);
  }
});

clearBtn.addEventListener("click", () => {
  questionInput.value = "";
  updateCharCount();
  clearError();
  questionInput.focus();
});

clearHistoryBtn.addEventListener("click", () => {
  sessionHistory = [];
  renderHistory();
});

topicFilter.addEventListener("input", () => {
  renderTopics(topicFilter.value);
});

document.addEventListener("DOMContentLoaded", () => {
  updateCharCount();
  loadInitialState();
});
