const conversation = document.querySelector("#conversation");
const form = document.querySelector("#chat-form");
const questionInput = document.querySelector("#question");
const sendButton = document.querySelector("#send-button");
const suggestions = document.querySelector("#suggestions");

document.querySelector("#year").textContent = new Date().getFullYear();

function addMessage(text, role, isError = false) {
  const row = document.createElement("div");
  row.className = `message-row ${role === "user" ? "user-row" : "assistant-row"}`;

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = role === "user" ? "YOU" : "✳";

  const content = document.createElement("div");
  content.className = "message-content";
  const author = document.createElement("span");
  author.className = "message-author";
  const name = document.createElement("span");
  name.textContent = role === "user" ? "You" : "Ranjith AI";
  const time = document.createElement("time");
  time.textContent = "just now";
  author.append(name, time);

  const bubble = document.createElement("div");
  bubble.className = `bubble ${role === "user" ? "" : "assistant-bubble"}${isError ? " error-bubble" : ""}`;
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  bubble.append(paragraph);
  content.append(author, bubble);
  row.append(avatar, content);
  conversation.append(row);
  conversation.scrollTop = conversation.scrollHeight;
  return row;
}

function addTypingIndicator() {
  const row = document.createElement("div");
  row.className = "message-row assistant-row";
  row.innerHTML = '<div class="message-avatar"><span>✳</span></div><div class="message-content"><span class="message-author">Ranjith AI <time>thinking...</time></span><div class="bubble assistant-bubble typing-bubble"><i></i><i></i><i></i></div></div>';
  conversation.append(row);
  conversation.scrollTop = conversation.scrollHeight;
  return row;
}

function renderProfile(profile) {
  const name = profile.name || "Ranjith";
  document.querySelector("#hero-name").textContent = name.split(" ")[0];
  document.querySelector("#profile-name").textContent = name;
  document.querySelector("#avatar").textContent = name.charAt(0).toUpperCase();
  document.querySelector("#profile-location").textContent = profile.location || "Personal AI";
  document.querySelector("#profile-degree").textContent = profile.degree || profile.department || "Personal AI";
  document.querySelector("#profile-college").textContent = profile.college || "";

  if (profile.online_profiles?.github) {
    document.querySelector("#github-link").href = profile.online_profiles.github;
  } else {
    document.querySelector("#github-link").hidden = true;
  }

  const skills = document.querySelector("#skills-list");
  for (const skill of profile.skills || []) {
    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = skill;
    skills.append(tag);
  }

  const projects = document.querySelector("#projects-list");
  for (const project of (profile.projects || []).slice(0, 4)) {
    const item = document.createElement("li");
    item.textContent = project;
    projects.append(item);
  }
}

async function loadProfile() {
  try {
    const response = await fetch("/api/profile");
    if (!response.ok) throw new Error("Profile could not be loaded.");
    renderProfile(await response.json());
  } catch {
    addMessage("I couldn't load the profile. Check that profile.json is available, then refresh this page.", "assistant", true);
  }
}

async function loadStatus() {
  try {
    const response = await fetch("/api/status");
    if (!response.ok) return;
    const status = await response.json();
    if (status.mode === "profile") {
      document.querySelector(".model-badge").innerHTML = "PROFILE MODE";
      document.querySelector(".assistant-identity p").innerHTML =
        '<span class="status-dot"></span> Profile assistant · ready';
    }
  } catch {
    // The chat will show a useful message if the server is unavailable.
  }
}

async function sendQuestion(question) {
  const trimmedQuestion = question.trim();
  if (!trimmedQuestion || sendButton.disabled) return;

  addMessage(trimmedQuestion, "user");
  suggestions.hidden = true;
  questionInput.value = "";
  questionInput.style.height = "auto";
  sendButton.disabled = true;
  const typing = addTypingIndicator();

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: trimmedQuestion }),
    });
    const result = await response.json();
    typing.remove();
    if (!response.ok) throw new Error(result.error || "The assistant could not answer right now.");
    addMessage(result.answer, "assistant");
  } catch (error) {
    typing.remove();
    addMessage(error.message || "The assistant could not answer right now.", "assistant", true);
  } finally {
    sendButton.disabled = false;
    questionInput.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  sendQuestion(questionInput.value);
});

questionInput.addEventListener("input", () => {
  questionInput.style.height = "auto";
  questionInput.style.height = `${Math.min(questionInput.scrollHeight, 110)}px`;
});

questionInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

suggestions.addEventListener("click", (event) => {
  const button = event.target.closest("[data-question]");
  if (button) sendQuestion(button.dataset.question);
});

loadProfile();
loadStatus();
