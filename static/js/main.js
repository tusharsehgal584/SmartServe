// ── SmartServe main.js ───────────────────────────────────────────

const URGENCY_LABELS = {
  1: 'Not Urgent',
  2: 'Low',
  3: 'Balanced',
  4: 'High',
  5: 'EMERGENCY'
};

function updateUrgency(val) {
  const display = document.getElementById('urgency_display');
  if (display) display.textContent = val + ' / 5 — ' + URGENCY_LABELS[val];
}

// ── RECOMMENDATION FLOW ──────────────────────────────────────────

async function getRecommendation() {
  const serviceType = document.getElementById('service_type').value;
  const urgency     = document.getElementById('urgency').value;
  const maxBudget   = document.getElementById('max_budget').value;
  const district    = document.getElementById('district').value;

  if (!serviceType) {
    alert('Please select a service type!');
    return;
  }

  const payload = { service_type: serviceType, urgency, max_budget: maxBudget, district };

  // Show loading state
  document.getElementById('results').innerHTML =
    '<div class="loading">Analysing providers</div>';

  try {
    const res  = await fetch('/recommend', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify(payload)
    });
    const data = await res.json();

    if (data.error) {
      document.getElementById('results').innerHTML =
        `<div class="error-card">⚠️ ${data.error}</div>`;
      return;
    }

    renderResults(data);
  } catch (e) {
    document.getElementById('results').innerHTML =
      '<div class="error-card">⚠️ Network error. Make sure the server is running.</div>';
  }
}

function renderResults(data) {
  const p     = data.top_pick;
  const stars = '★'.repeat(Math.round(p.rating)) + '☆'.repeat(5 - Math.round(p.rating));

  let html = `
  <div class="weights-badge">
    ⚖️ Scoring mode: <strong>${data.weights_used.mode}</strong>
    &nbsp;·&nbsp; Emphasis: ${data.weights_used.emphasis}
    &nbsp;·&nbsp; ${data.total_found} provider${data.total_found !== 1 ? 's' : ''} matched
  </div>

  <div class="top-pick-card">
    <div class="pick-badge">🏆 BEST MATCH</div>
    <div class="provider-name">${p.name}</div>
    <div class="provider-meta">
      <span class="stars">${stars}</span> ${p.rating}
      <span class="sep">·</span> ₹${p.price_per_hour}/hr
      <span class="sep">·</span> ${p.distance_km} km away
      <span class="sep">·</span> Arrives in ~${p.response_time_min} min
      <span class="sep">·</span> ${p.experience_years} yrs exp
    </div>
    <div class="score-badge">SmartScore: ${p.score} / 100</div>
    <div class="score-bar-wrap">
      <div class="score-bar" style="width:0%" id="top-score-bar" data-target="${p.score}"></div>
    </div>

    <div class="score-breakdown">
      <div class="breakdown-item">
        <span class="breakdown-label">Rating</span>
        <span class="breakdown-score">${p.score_breakdown.rating_score}</span>
      </div>
      <div class="breakdown-item">
        <span class="breakdown-label">Price</span>
        <span class="breakdown-score">${p.score_breakdown.price_score}</span>
      </div>
      <div class="breakdown-item">
        <span class="breakdown-label">Speed</span>
        <span class="breakdown-score">${p.score_breakdown.response_score}</span>
      </div>
      <div class="breakdown-item">
        <span class="breakdown-label">Distance</span>
        <span class="breakdown-score">${p.score_breakdown.distance_score}</span>
      </div>
      <div class="breakdown-item">
        <span class="breakdown-label">Exp.</span>
        <span class="breakdown-score">${p.score_breakdown.exp_score}</span>
      </div>
    </div>

    <button class="btn-book" onclick="alert('✅ Booking confirmed for ${p.name}! (Demo)')">
      ✅ Book Now — ₹${p.price_per_hour}/hr
    </button>
  </div>`;

  if (data.alternatives.length > 0) {
    html += `<div class="alt-heading">📋 Other Options (${data.alternatives.length})</div>
    <table class="alt-table">
      <tr>
        <th>Provider</th><th>Rating</th><th>Price/hr</th>
        <th>Distance</th><th>Response</th><th>SmartScore</th>
      </tr>`;

    data.alternatives.forEach(a => {
      html += `<tr>
        <td><strong>${a.name}</strong><br>
            <small style="color:var(--muted)">${a.district}</small></td>
        <td>${a.rating}★</td>
        <td>₹${a.price_per_hour}</td>
        <td>${a.distance_km} km</td>
        <td>${a.response_time_min} min</td>
        <td><span class="score-pill">${a.score}</span></td>
      </tr>`;
    });
    html += '</table>';
  }

  document.getElementById('results').innerHTML = html;

  // Animate the score bar with a small delay
  setTimeout(() => {
    const bar = document.getElementById('top-score-bar');
    if (bar) bar.style.width = bar.dataset.target + '%';
  }, 80);
}

// ── ORCHESTRATION: Start a workflow ─────────────────────────────
async function startWorkflow(workflowKey) {
  const res  = await fetch('/start-orchestration', {
    method : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body   : JSON.stringify({
      workflow : workflowKey,
      urgency  : 3,
      budget   : 500,
      district : 'Koramangala'
    })
  });
  const data = await res.json();
  window.location.href = '/dashboard/' + data.session_id;
}

// ── DASHBOARD: Confirm a step ─────────────────────────────────
async function confirmStep(sessionId, stepId) {
  const res = await fetch('/confirm-step', {
    method : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body   : JSON.stringify({ session_id: sessionId, step_id: stepId })
  });
  await loadDashboard(sessionId);
}

async function loadDashboard(sessionId) {
  const res  = await fetch('/status/' + sessionId);
  const data = await res.json();
  renderDashboard(data, sessionId);
}

function renderDashboard(session, sessionId) {
  const container = document.getElementById('pipeline');
  if (!container) return;

  let html = `<h2>${session.workflow_name}</h2>
  <p class="status-badge ${session.overall_status.toLowerCase()}">
    ${session.overall_status}
  </p>`;

  session.steps.forEach(step => {
    const prov        = step.assigned_provider;
    const isActive    = step.status === 'ACTIVE';
    const isConfirmed = step.status === 'CONFIRMED';

    html += `<div class="pipeline-step ${step.status.toLowerCase()}">
      <div class="step-header">
        <span class="step-icon">
          ${isConfirmed ? '✅' : isActive ? '🔵' : '⏳'}
        </span>
        <strong>Step ${step.step_id}: ${step.label}</strong>
        <span class="status-tag">${step.status}</span>
      </div>
      ${isActive ? `<p class="trigger-msg">💬 ${step.trigger_message}</p>` : ''}
      ${prov ? `<div class="provider-chip">
        👤 ${prov.name} — ₹${prov.price_per_hour}/hr — ⭐ ${prov.rating}
      </div>` : ''}
      ${isActive ? `<button class="btn-confirm"
        onclick="confirmStep('${sessionId}', ${step.step_id})">
        ✅ Mark Complete
      </button>` : ''}
    </div>`;
  });

  container.innerHTML = html;
}

// Auto-load dashboard if on /dashboard/ page
const sessionMatch = window.location.pathname.match(/\/dashboard\/(\w+)/);
if (sessionMatch) loadDashboard(sessionMatch[1]);