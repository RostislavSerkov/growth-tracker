const API = "";
let selectedScore = null;
let templates = [];

// --- Дата ---
document.getElementById("today-date").textContent = new Date().toLocaleDateString("ru-RU", {
  day: "numeric", month: "long", year: "numeric"
});

function setDayStatus(status) {
  const el = document.getElementById("day-status");
  const map = { green: ["🟢", "Продуктивный день"], yellow: ["🟡", "Средний день"], red: ["🔴", "Мало сделано"] };
  const [icon, title] = map[status] || ["🟡", ""];
  el.textContent = icon;
  el.title = title;
}

// --- Настроение ---
const moodBtns = document.querySelectorAll(".mood-btn");
moodBtns.forEach(btn => {
  btn.addEventListener("click", () => {
    moodBtns.forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    selectedScore = parseInt(btn.dataset.score);
  });
});

async function loadTodayMood() {
  const res = await fetch(`${API}/api/mood/today`);
  const data = await res.json();
  if (!data) return;
  selectedScore = data.score;
  moodBtns.forEach(btn => btn.classList.toggle("active", parseInt(btn.dataset.score) === data.score));
  document.getElementById("mood-comment").value = data.comment || "";
  document.getElementById("mood-saved").textContent = "Сохранено ранее";
}

document.getElementById("save-mood").addEventListener("click", async () => {
  if (!selectedScore) { document.getElementById("mood-saved").textContent = "Выбери оценку 1–5"; return; }
  const comment = document.getElementById("mood-comment").value.trim() || null;
  await fetch(`${API}/api/mood`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ score: selectedScore, comment }),
  });
  document.getElementById("mood-saved").textContent = "Сохранено ✓";
  loadChart();
});

// --- Привычки ---
async function loadHabits() {
  const habits = await (await fetch(`${API}/api/habits`)).json();
  const list = document.getElementById("habit-list");
  list.innerHTML = "";
  if (!habits.length) {
    list.innerHTML = '<li style="color:#aaa;font-size:0.85rem;padding:8px 0">Добавь первую привычку ниже</li>';
    return;
  }
  habits.forEach(h => {
    const li = document.createElement("li");
    li.className = `habit-item${h.done_today ? " done" : ""}`;
    li.innerHTML = `
      <div class="habit-check">${h.done_today ? "✓" : h.emoji}</div>
      <span class="habit-title">${h.title}</span>
      <span class="habit-streak${h.streak > 0 ? " active" : ""}">${h.streak > 0 ? "🔥 " + h.streak : ""}</span>
      <button class="habit-delete">×</button>`;
    li.addEventListener("click", () => toggleHabit(h.id));
    li.querySelector(".habit-delete").addEventListener("click", e => { e.stopPropagation(); deleteHabit(h.id); });
    list.appendChild(li);
  });
}

async function toggleHabit(id) {
  await fetch(`${API}/api/habits/${id}/toggle`, { method: "PATCH" });
  loadHabits(); loadSummary();
}
async function deleteHabit(id) {
  await fetch(`${API}/api/habits/${id}`, { method: "DELETE" });
  loadHabits();
}
async function addHabit() {
  const input = document.getElementById("habit-input");
  const title = input.value.trim();
  if (!title) return;
  const emoji = document.getElementById("habit-emoji").value.trim() || "✓";
  await fetch(`${API}/api/habits`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, emoji }),
  });
  input.value = ""; document.getElementById("habit-emoji").value = "";
  loadHabits();
}
document.getElementById("add-habit-btn").addEventListener("click", addHabit);
document.getElementById("habit-input").addEventListener("keydown", e => { if (e.key === "Enter") addHabit(); });

// --- Шаблоны ---
async function loadTemplates() {
  templates = await (await fetch(`${API}/api/templates`)).json();
  renderTemplateSelect();
  renderTemplatesManager();
}

function renderTemplateSelect() {
  const sel = document.getElementById("template-select");
  sel.innerHTML = '<option value="">— без шаблона —</option>';
  templates.forEach(t => {
    const opt = document.createElement("option");
    opt.value = t.id;
    opt.textContent = `${t.emoji} ${t.name}`;
    sel.appendChild(opt);
  });
}

function renderTemplatesManager() {
  const container = document.getElementById("templates-list");
  container.innerHTML = "";
  templates.forEach(t => {
    const card = document.createElement("div");
    card.className = "template-card";
    card.innerHTML = `
      <div class="template-header">
        <span>${t.emoji} ${t.name}</span>
        <button onclick="deleteTemplate(${t.id})">×</button>
      </div>
      <div class="template-tasks" id="tt-${t.id}"></div>
      <div class="add-template-task">
        <input type="text" id="tt-title-${t.id}" placeholder="Задача в шаблоне..." />
        <input type="time" id="tt-time-${t.id}" />
        <select id="tt-pri-${t.id}">
          <option value="1">🔴</option>
          <option value="2" selected>🟡</option>
          <option value="3">🟢</option>
        </select>
        <button class="btn-primary" onclick="addTemplateTask(${t.id})">+</button>
      </div>`;
    container.appendChild(card);
    renderTemplateTasks(t);
  });
}

function renderTemplateTasks(t) {
  const container = document.getElementById(`tt-${t.id}`);
  if (!container) return;
  container.innerHTML = "";
  if (!t.tasks.length) {
    container.innerHTML = '<div style="font-size:0.82rem;color:#bbb">Нет задач в шаблоне</div>';
    return;
  }
  t.tasks.forEach(tt => {
    const div = document.createElement("div");
    div.className = "template-task-item";
    div.innerHTML = `
      <span class="tt-slot">${tt.time_slot || ""}</span>
      <span class="tt-title">${tt.title}</span>
      <button class="tt-del" onclick="deleteTemplateTask(${t.id}, ${tt.id})">×</button>`;
    container.appendChild(div);
  });
}

async function addTemplate() {
  const name = document.getElementById("tmpl-name").value.trim();
  if (!name) return;
  const emoji = document.getElementById("tmpl-emoji").value.trim() || "📋";
  await fetch(`${API}/api/templates`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, emoji }),
  });
  document.getElementById("tmpl-name").value = "";
  document.getElementById("tmpl-emoji").value = "";
  loadTemplates();
}

async function deleteTemplate(id) {
  await fetch(`${API}/api/templates/${id}`, { method: "DELETE" });
  loadTemplates();
}

async function addTemplateTask(templateId) {
  const title = document.getElementById(`tt-title-${templateId}`).value.trim();
  if (!title) return;
  const time_slot = document.getElementById(`tt-time-${templateId}`).value || null;
  const priority = parseInt(document.getElementById(`tt-pri-${templateId}`).value);
  await fetch(`${API}/api/templates/${templateId}/tasks`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, time_slot, priority }),
  });
  document.getElementById(`tt-title-${templateId}`).value = "";
  loadTemplates();
}

async function deleteTemplateTask(templateId, taskId) {
  await fetch(`${API}/api/templates/${templateId}/tasks/${taskId}`, { method: "DELETE" });
  loadTemplates();
}

document.getElementById("add-tmpl-btn").addEventListener("click", addTemplate);
document.getElementById("tmpl-name").addEventListener("keydown", e => { if (e.key === "Enter") addTemplate(); });

// --- Генерация плана ---
document.getElementById("generate-plan-btn").addEventListener("click", async () => {
  const templateId = document.getElementById("template-select").value || null;
  const url = templateId ? `${API}/api/plan/generate?template_id=${templateId}` : `${API}/api/plan/generate`;
  const res = await fetch(url, { method: "POST" });
  const data = await res.json();
  const msg = document.getElementById("generate-msg");
  if (data.added.length === 0 && data.total_tasks === 0) {
    msg.textContent = "Нет задач со вчера и шаблон не выбран — добавь задачи вручную или выбери шаблон";
    msg.style.color = "#f59e0b";
  } else if (data.added.length === 0) {
    msg.textContent = `Всё уже на месте — ${data.total_tasks} задач`;
    msg.style.color = "#4caf50";
  } else {
    const carryover = data.added.filter(a => a.source === "carryover").length;
    const fromTmpl = data.added.filter(a => a.source === "template").length;
    const parts = [];
    if (carryover) parts.push(`${carryover} перенесено со вчера`);
    if (fromTmpl) parts.push(`${fromTmpl} из шаблона`);
    msg.textContent = `Добавлено: ${parts.join(", ")}. Всего: ${data.total_tasks}`;
    msg.style.color = "#4caf50";
  }
  loadTasks();
});

// --- Задачи ---
async function loadTasks() {
  const tasks = await (await fetch(`${API}/api/tasks/today`)).json();
  renderTasks(tasks);
}

function renderTasks(tasks) {
  const list = document.getElementById("task-list");
  list.innerHTML = "";
  if (!tasks.length) {
    list.innerHTML = '<li style="color:#aaa;font-size:0.85rem;padding:8px 0">Нет задач — добавь или сгенерируй план</li>';
    return;
  }
  tasks.forEach(task => {
    const li = document.createElement("li");
    li.className = `task-item priority-${task.priority}${task.done ? " done" : ""}${task.carried_over ? " carried" : ""}`;
    li.innerHTML = `
      <input type="checkbox" ${task.done ? "checked" : ""} />
      <span class="task-time">${task.time_slot || ""}</span>
      <span class="task-title">${task.title}</span>
      ${task.carried_over ? '<span class="carryover-badge">вчера</span>' : ""}
      <button class="delete-btn">×</button>`;
    li.querySelector("input").addEventListener("change", () => toggleTask(task.id));
    li.querySelector(".delete-btn").addEventListener("click", () => deleteTask(task.id));
    list.appendChild(li);
  });
}

async function toggleTask(id) {
  await fetch(`${API}/api/tasks/${id}`, { method: "PATCH" });
  loadTasks(); loadSummary();
}
async function deleteTask(id) {
  await fetch(`${API}/api/tasks/${id}`, { method: "DELETE" });
  loadTasks();
}
async function addTask() {
  const title = document.getElementById("task-input").value.trim();
  if (!title) return;
  const time_slot = document.getElementById("task-time").value || null;
  const priority = parseInt(document.getElementById("task-priority").value);
  await fetch(`${API}/api/tasks`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, time_slot, priority }),
  });
  document.getElementById("task-input").value = "";
  document.getElementById("task-time").value = "";
  loadTasks();
}
document.getElementById("add-task-btn").addEventListener("click", addTask);
document.getElementById("task-input").addEventListener("keydown", e => { if (e.key === "Enter") addTask(); });

// --- Итог дня ---
async function loadSummary() {
  const data = await (await fetch(`${API}/api/summary/today`)).json();
  document.getElementById("summary-done").value = data.done_text || "";
  document.getElementById("summary-unclear").value = data.unclear_text || "";
  document.getElementById("summary-tomorrow").value = data.tomorrow_text || "";
  document.getElementById("summary-sleep").value = data.sleep_time || "";
  setDayStatus(data.day_status);
}

document.getElementById("save-summary").addEventListener("click", async () => {
  const body = {
    done_text: document.getElementById("summary-done").value.trim() || null,
    unclear_text: document.getElementById("summary-unclear").value.trim() || null,
    tomorrow_text: document.getElementById("summary-tomorrow").value.trim() || null,
    sleep_time: document.getElementById("summary-sleep").value || null,
  };
  const data = await (await fetch(`${API}/api/summary/today`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })).json();
  document.getElementById("summary-saved").textContent = "Сохранено ✓";
  setDayStatus(data.day_status);
});

// --- График ---
async function loadChart() {
  const history = (await (await fetch(`${API}/api/mood/history?days=7`)).json()).reverse();
  const canvas = document.getElementById("mood-chart");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const pad = { top: 20, bottom: 30, left: 30, right: 20 };
  ctx.clearRect(0, 0, W, H);
  if (!history.length) {
    ctx.fillStyle = "#ccc"; ctx.font = "14px sans-serif"; ctx.textAlign = "center";
    ctx.fillText("Нет данных", W / 2, H / 2); return;
  }
  const cW = W - pad.left - pad.right, cH = H - pad.top - pad.bottom;
  const step = cW / Math.max(history.length - 1, 1);
  const pts = history.map((d, i) => ({
    x: pad.left + i * step,
    y: pad.top + cH - ((d.score - 1) / 4) * cH,
    date: d.date,
  }));
  ctx.beginPath(); ctx.strokeStyle = "#1a1a1a"; ctx.lineWidth = 2; ctx.lineJoin = "round";
  pts.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
  ctx.stroke();
  pts.forEach(p => {
    ctx.beginPath(); ctx.arc(p.x, p.y, 5, 0, Math.PI * 2);
    ctx.fillStyle = "#1a1a1a"; ctx.fill();
    ctx.fillStyle = "#888"; ctx.font = "11px sans-serif"; ctx.textAlign = "center";
    ctx.fillText(p.date.slice(5), p.x, H - 8);
  });
}

// --- Инициализация ---
loadTodayMood();
loadHabits();
loadTemplates();
loadTasks();
loadSummary();
loadChart();
