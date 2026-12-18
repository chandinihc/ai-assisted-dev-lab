const state = { section: "All" };

async function fetchJSON(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const payload = await response.json();
    throw new Error(payload.error || "Request failed");
  }
  return response.json();
}

function escapeHTML(value) {
  const element = document.createElement("span");
  element.textContent = value ?? "";
  return element.innerHTML;
}

function renderDashboard(data) {
  document.getElementById("responseCount").textContent = data.responses;
  document.getElementById("avgSleep").textContent = data.avgSleep;
  document.getElementById("avgScreen").textContent = data.avgScreen;
  document.getElementById("avgCommute").textContent = data.avgCommute;

  const sectionMaximum = Math.max(...data.sectionCounts.map((item) => item.count), 1);
  document.getElementById("sectionBars").innerHTML = data.sectionCounts.map((item) => `
    <div class="section-row">
      <span>Section ${escapeHTML(item.label)}</span>
      <div class="section-track">
        <div class="section-fill" style="width:${item.count / sectionMaximum * 100}%"></div>
      </div>
      <strong>${item.count}</strong>
    </div>
  `).join("");

  const winner = data.singer[0];
  if (winner) {
    document.getElementById("winnerName").textContent = winner.label;
    document.getElementById("winnerCount").textContent = `${winner.count} of ${data.responses} votes`;
    document.getElementById("winnerPercent").textContent = `${winner.percent}%`;
    document.getElementById("winnerRing").style.setProperty("--winner-progress", `${winner.percent}%`);
  } else {
    document.getElementById("winnerName").textContent = "No responses";
    document.getElementById("winnerCount").textContent = "0 votes";
    document.getElementById("winnerPercent").textContent = "0%";
  }

  document.getElementById("preferenceGrid").innerHTML = data.preferences.map((preference) => `
    <article class="preference-card">
      <p class="kicker">${escapeHTML(preference.subtitle)}</p>
      <h3>${escapeHTML(preference.title)}</h3>
      <p class="subtitle">${preference.items.reduce((sum, item) => sum + item.count, 0)} recorded responses</p>
      ${preference.items.map((item) => `
        <div class="bar-row">
          <div class="bar-meta">
            <span title="${escapeHTML(item.label)}">${escapeHTML(item.label)}</span>
            <strong>${item.percent}%</strong>
          </div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${item.percent}%"></div>
          </div>
        </div>
      `).join("") || "<p class=\"subtitle\">No answers in this section.</p>"}
    </article>
  `).join("");
}

async function loadDashboard() {
  const data = await fetchJSON(`/api/dashboard?section=${encodeURIComponent(state.section)}`);
  renderDashboard(data);
}

async function loadStudents() {
  const data = await fetchJSON("/api/students");
  const select = document.getElementById("studentSelect");
  select.innerHTML = data.students.map((student) =>
    `<option value="${student.index}">${escapeHTML(student.label)} · Section ${escapeHTML(student.section)}</option>`
  ).join("");
}

async function findMatches() {
  const button = document.getElementById("findMatches");
  button.disabled = true;
  button.textContent = "Finding matches…";
  try {
    const data = await fetchJSON("/api/compatibility", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        student: Number(document.getElementById("studentSelect").value),
      }),
    });
    renderMatches(data.matches);
  } catch (error) {
    document.getElementById("matches").innerHTML =
      `<div class="empty-state"><p>${escapeHTML(error.message)}</p></div>`;
  } finally {
    button.disabled = false;
    button.innerHTML = "Find my matches <span>→</span>";
  }
}

function renderMatches(matches) {
  document.getElementById("matches").innerHTML = matches.map((match) => `
    <article class="match-card">
      <div class="match-top">
        <strong>${escapeHTML(match.student)} · Section ${escapeHTML(match.section)}</strong>
        <div class="score">${match.score}%</div>
      </div>
      <div class="match-details">
        <div><span>Favorite singer</span><strong>${escapeHTML(match.singer)}</strong></div>
        <div><span>Language</span><strong>${escapeHTML(match.language)}</strong></div>
        <div><span>Forever food</span><strong>${escapeHTML(match.food)}</strong></div>
      </div>
      ${match.reasons.length ? `
        <div class="reason-list">
          ${match.reasons.map((reason) => `<span class="reason">${escapeHTML(reason)}</span>`).join("")}
        </div>
      ` : ""}
    </article>
  `).join("");
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    tab.classList.add("active");
    state.section = tab.dataset.section;
    loadDashboard();
  });
});

document.getElementById("findMatches").addEventListener("click", findMatches);
loadDashboard();
loadStudents();
