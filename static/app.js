const messagesEl = document.getElementById("messages");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("send-btn");
const STATUSES = ["applied", "interviewing", "offered", "rejected", "withdrawn"];

function addMessage(role, content) {
  const msg = document.createElement("div");
  msg.className = `msg ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "agent" ? "A" : "Y";
  const bubble = document.createElement("div");

  if (typeof content === "object" && content.type === "email") {
    bubble.className = "email-card";
    const safeSubject = content.subject.replace(/`/g, "'");
    const safeBody = content.body.replace(/`/g, "'");
    bubble.innerHTML = `
      <div class="email-subject">Subject: ${content.subject}</div>
      <div>${content.body}</div>
      <button class="copy-btn" onclick="copyEmail(this, \`${safeSubject}\`, \`${safeBody}\`)">Copy email</button>
    `;
  } else {
    bubble.className = "bubble";
    bubble.textContent = typeof content === "string" ? content : content.message;
  }

  msg.appendChild(avatar);
  msg.appendChild(bubble);
  messagesEl.appendChild(msg);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function copyEmail(btn, subject, body) {
  navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`).then(() => {
    btn.textContent = "Copied!";
    btn.classList.add("copied");
    setTimeout(() => { btn.textContent = "Copy email"; btn.classList.remove("copied"); }, 2000);
  });
}

function fill(text) {
  inputEl.value = text;
  inputEl.focus();
}

function renderStats(jobs) {
  const total = jobs.length;
  const interviews = jobs.filter(j => j.status === "interviewing").length;
  const offers = jobs.filter(j => j.status === "offered").length;
  document.getElementById("stats-bar").innerHTML = `
    <div class="stat-card"><div class="stat-num">${total}</div><div class="stat-label">Applied</div></div>
    <div class="stat-card"><div class="stat-num">${interviews}</div><div class="stat-label">Interviews</div></div>
    <div class="stat-card"><div class="stat-num">${offers}</div><div class="stat-label">Offers</div></div>
  `;
}

function closeAllDropdowns() {
  document.querySelectorAll(".status-dropdown.open").forEach(d => d.classList.remove("open"));
}

async function updateStatus(jobId, newStatus, badgeEl) {
  badgeEl.textContent = "saving…";
  badgeEl.className = "badge";
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: `update job id ${jobId} status to ${newStatus}` })
    });
    const data = await res.json();
    if (data.jobs) renderJobs(data.jobs, data.stale);
  } catch (e) {
    badgeEl.textContent = newStatus;
    badgeEl.className = `badge ${newStatus}`;
  }
}

function renderJobs(jobs, stale) {
  renderStats(jobs);
  const list = document.getElementById("job-list");
  list.innerHTML = "";

  jobs.forEach(j => {
    const card = document.createElement("div");
    card.className = "job-card";

    const dropdownId = `dd-${j.id}`;
    const options = STATUSES
      .filter(s => s !== j.status)
      .map(s => `<div class="status-option" onclick="selectStatus(${j.id}, '${s}', '${dropdownId}')">${s}</div>`)
      .join("");

    card.innerHTML = `
      <div class="company">${j.company}</div>
      <div class="role">${j.role}</div>
      <div class="status-wrap">
        <span class="badge ${j.status}" onclick="toggleDropdown('${dropdownId}', event)">${j.status}</span>
        <div class="status-dropdown" id="${dropdownId}">${options}</div>
      </div>
    `;
    list.appendChild(card);
  });

  const banner = document.getElementById("stale-banner");
  if (stale && stale.length > 0) {
    const names = stale.map(j => j.company).join(", ");
    banner.textContent = `${stale.length} app${stale.length > 1 ? "s" : ""} need follow-up: ${names}`;
    banner.classList.remove("hidden");
  } else {
    banner.classList.add("hidden");
  }
}

function toggleDropdown(id, e) {
  e.stopPropagation();
  const dd = document.getElementById(id);
  const isOpen = dd.classList.contains("open");
  closeAllDropdowns();
  if (!isOpen) dd.classList.add("open");
}

function selectStatus(jobId, newStatus, dropdownId) {
  closeAllDropdowns();
  const badge = document.querySelector(`#${dropdownId}`).previousElementSibling;
  updateStatus(jobId, newStatus, badge);
}

document.addEventListener("click", closeAllDropdowns);

async function sendMessage() {
  const text = inputEl.value.trim();
  if (!text) return;
  inputEl.value = "";
  sendBtn.disabled = true;
  addMessage("user", text);

  const typing = document.createElement("div");
  typing.className = "msg agent";
  typing.innerHTML = `<div class="avatar">A</div><div class="bubble typing">Thinking...</div>`;
  messagesEl.appendChild(typing);
  messagesEl.scrollTop = messagesEl.scrollHeight;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });
    const data = await res.json();
    messagesEl.removeChild(typing);
    if (data.error) {
      addMessage("agent", `Error: ${data.error}`);
    } else {
      addMessage("agent", data.result);
      renderJobs(data.jobs, data.stale);
    }
  } catch (e) {
    messagesEl.removeChild(typing);
    addMessage("agent", "Something went wrong. Check your terminal for errors.");
  }

  sendBtn.disabled = false;
  inputEl.focus();
}

inputEl.addEventListener("keydown", e => { if (e.key === "Enter") sendMessage(); });

async function loadJobs() {
  try {
    const res = await fetch("/api/jobs");
    const data = await res.json();
    if (data.jobs) renderJobs(data.jobs, data.stale);
    if (data.stale && data.stale.length > 0) {
      const names = data.stale.map(j => j.company).join(", ");
      addMessage("agent", `Hey! ${data.stale.length} app${data.stale.length > 1 ? "s need" : " needs"} a follow-up: ${names}. Say "draft a follow-up for [company]" to write the email.`);
    } else {
      addMessage("agent", "Hey! I'm your job tracker. Tell me where you've applied, ask to see your apps, or request a follow-up email.");
    }
  } catch (e) {
    addMessage("agent", "Connected! Tell me where you've applied.");
  }
}

loadJobs();