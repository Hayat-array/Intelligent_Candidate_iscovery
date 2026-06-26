/* ════════════════════════════════════════════
   AI Candidate Ranker — Dashboard JS
   ════════════════════════════════════════════ */

// ── State ──────────────────────────────────────────────────────
let selectedFile = 'sample';
let pollInterval = null;
let allResults   = [];
let fileData     = {};

// ── Init ───────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', async () => {
  await loadFileInfo();
  await checkExistingResults();
});

async function loadFileInfo() {
  try {
    const res = await fetch('/api/files');
    fileData = await res.json();

    // Update full chip count
    if (fileData.full) {
      const sizeMB = fileData.full.size_mb;
      document.getElementById('full-chip').textContent =
        sizeMB > 200 ? '100K+' : sizeMB > 50 ? '50K+' : '10K+';
    }

    // Show initial info for sample
    updateDatasetInfo('sample');

  } catch (e) {
    console.warn('Could not load file info', e);
  }
}


async function checkExistingResults() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    if (data.status === 'done' && data.results && data.results.length > 0) {
      renderResults(data.results, data.stats);
      setStatus('done', data.message || 'Previous results loaded.');
    }
  } catch (e) {}
}

// ── Toggle dataset ─────────────────────────────────────────────
function toggleDataset() {
  selectedFile = selectedFile === 'sample' ? 'full' : 'sample';
  applyToggleUI();
  updateDatasetInfo(selectedFile);
}

function applyToggleUI() {
  const track   = document.querySelector('.toggle-track');
  const optSamp = document.getElementById('tog-sample');
  const optFull = document.getElementById('tog-full');

  if (selectedFile === 'full') {
    track.classList.add('full-active');
    optSamp.classList.remove('active');
    optFull.classList.add('active');
  } else {
    track.classList.remove('full-active');
    optSamp.classList.add('active');
    optFull.classList.remove('active');
  }
}

function updateDatasetInfo(type) {
  const isSample = type === 'sample';
  const info = fileData[type] || {};

  document.getElementById('ds-filename').textContent =
    isSample ? 'sample_candidates.json' : 'candidates.jsonl';

  document.getElementById('ds-size').textContent =
    info.size_mb != null
      ? (info.size_mb >= 1 ? info.size_mb.toFixed(0) + ' MB' : (info.size_mb * 1024).toFixed(0) + ' KB')
      : '—';

  document.getElementById('ds-speed').textContent =
    isSample ? '~1 sec' : '~2–3 min';

  document.getElementById('ds-records').textContent =
    isSample ? '50' : '100,000+';

  // Animate the size bar (sample = 4% of full, full = 100%)
  const barPct = isSample ? '4' : '100';
  document.getElementById('ds-bar').style.width = barPct + '%';
}

// Set initial active state
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('tog-sample').classList.add('active');
});


// ── Run pipeline ───────────────────────────────────────────────
async function startRun() {
  const btn = document.getElementById('btn-run');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span><span>Starting...</span>';

  try {
    const res = await fetch('/api/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ use_sample: selectedFile === 'sample' }),
    });
    const data = await res.json();
    if (data.error) {
      alert('Error: ' + data.error);
      resetBtn();
      return;
    }

    showProgress();
    startPolling();
  } catch (e) {
    alert('Failed to start pipeline: ' + e.message);
    resetBtn();
  }
}

function resetBtn() {
  const btn = document.getElementById('btn-run');
  btn.disabled = false;
  btn.innerHTML = '<span class="btn-icon">▶</span><span id="btn-label">Run Ranking</span>';
}

// ── Progress polling ───────────────────────────────────────────
function showProgress() {
  document.getElementById('progress-area').classList.remove('hidden');
}

function startPolling() {
  if (pollInterval) clearInterval(pollInterval);
  pollInterval = setInterval(pollStatus, 800);
}

async function pollStatus() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();

    const pct = data.total > 0
      ? Math.round((data.progress / data.total) * 100)
      : 0;

    document.getElementById('progress-bar').style.width = pct + '%';
    document.getElementById('progress-pct').textContent = pct + '%';
    document.getElementById('progress-msg').textContent = data.message || '';
    document.getElementById('progress-sub').textContent =
      data.total > 0 ? `${data.progress.toLocaleString()} / ${data.total.toLocaleString()} candidates` : '';

    if (data.status === 'done') {
      clearInterval(pollInterval);
      pollInterval = null;
      document.getElementById('progress-bar').style.width = '100%';
      document.getElementById('progress-pct').textContent = '100%';
      resetBtn();
      setStatus('done');
      badge('Done ✓', 'green');

      // Load full results
      const res2 = await fetch('/api/results');
      const data2 = await res2.json();
      renderResults(data2.results, data2.stats);

    } else if (data.status === 'error') {
      clearInterval(pollInterval);
      pollInterval = null;
      resetBtn();
      setStatus('error', data.message);
      badge('Error', 'red');
    } else {
      badge('Running...', 'blue');
    }
  } catch (e) {
    console.warn('Poll error', e);
  }
}

// ── Render results ─────────────────────────────────────────────
function renderResults(results, stats) {
  allResults = results || [];

  // Stats cards
  if (stats) {
    document.getElementById('stat-total').textContent   = (stats.total || allResults.length).toLocaleString();
    document.getElementById('stat-elapsed').textContent = stats.elapsed ? stats.elapsed + 's' : '—';
    document.getElementById('stat-avg').textContent     = stats.avg_score ? stats.avg_score.toFixed(3) : '—';
    document.getElementById('stat-top').textContent     = stats.max_score ? stats.max_score.toFixed(3) : '—';

    if (stats.score_buckets) renderHistogram(stats.score_buckets);
    if (stats.top_titles)    renderTitleChart(stats.top_titles);
  }

  document.getElementById('results-section').style.display = 'grid';
  renderCandidateList(allResults);
}

function renderCandidateList(list) {
  const container = document.getElementById('results-list');
  container.innerHTML = '';

  list.forEach((c, idx) => {
    const rank = idx + 1;
    const isTop3 = rank <= 3;
    const rankEmoji = rank === 1 ? '🥇' : rank === 2 ? '🥈' : rank === 3 ? '🥉' : rank;
    const score = c.composite_score || 0;
    const scorePct = Math.round(score * 100);

    const otw = c.open_to_work
      ? `<span class="cand-tag tag-otw">Open to Work</span>`
      : '';
    const github = c.github_score >= 0
      ? `<span>GitHub: ${c.github_score}</span>`
      : '';

    const card = document.createElement('div');
    card.className = 'candidate-card';
    card.onclick = () => openModal(c, rank);
    card.innerHTML = `
      <div class="cand-rank ${isTop3 ? 'top3' : ''}">${rankEmoji}</div>
      <div class="cand-info">
        <div class="cand-title">${c.current_title || 'Unknown'} · ${c.current_company || ''}</div>
        <div class="cand-meta">
          <span>${c.candidate_id}</span>
          <span>·</span>
          <span>${c.years_exp || 0} yrs</span>
          <span>·</span>
          <span>${c.location || c.country || ''}</span>
          ${github ? `<span>·</span>${github}` : ''}
          ${otw}
        </div>
      </div>
      <div class="cand-score-col">
        <div class="cand-score">${score.toFixed(4)}</div>
        <div class="cand-score-bar">
          <div class="cand-score-fill" style="width:${scorePct}%"></div>
        </div>
      </div>
    `;
    container.appendChild(card);
  });
}

// ── Filter ─────────────────────────────────────────────────────
function filterResults() {
  const q = document.getElementById('search-input').value.toLowerCase();
  const filtered = allResults.filter(c =>
    (c.current_title || '').toLowerCase().includes(q) ||
    (c.candidate_id || '').toLowerCase().includes(q) ||
    (c.current_company || '').toLowerCase().includes(q) ||
    (c.location || '').toLowerCase().includes(q)
  );
  renderCandidateList(filtered);
}

// ── Histogram ──────────────────────────────────────────────────
function renderHistogram(buckets) {
  const container = document.getElementById('histogram');
  container.innerHTML = '';
  const max = Math.max(...buckets.map(b => b.count), 1);

  buckets.forEach(b => {
    const pct = Math.round((b.count / max) * 80);
    const wrap = document.createElement('div');
    wrap.className = 'hist-bar-wrap';
    wrap.innerHTML = `
      <div class="hist-bar" style="height:${pct}px" title="${b.label}: ${b.count}"></div>
      <div class="hist-label">${b.label.split('–')[0]}</div>
    `;
    container.appendChild(wrap);
  });
}

// ── Title chart ────────────────────────────────────────────────
function renderTitleChart(titles) {
  const container = document.getElementById('title-chart');
  container.innerHTML = '';
  const max = Math.max(...titles.map(t => t.count), 1);

  titles.forEach(t => {
    const pct = Math.round((t.count / max) * 100);
    const row = document.createElement('div');
    row.className = 'title-row';
    row.innerHTML = `
      <div class="title-name" title="${t.title}">${t.title}</div>
      <div class="title-bar-track">
        <div class="title-bar-fill" style="width:${pct}%"></div>
      </div>
      <div class="title-count">${t.count}</div>
    `;
    container.appendChild(row);
  });
}

// ── Modal ──────────────────────────────────────────────────────
const DIM_COLORS = {
  skill:       '#7c3aed',
  title:       '#3b82f6',
  experience:  '#06b6d4',
  engagement:  '#10b981',
  education:   '#f59e0b',
  trajectory:  '#f97316',
};

function openModal(c, rank) {
  const dims = c.dimension_scores || {};
  const score = c.composite_score || 0;
  const skills = (c.skills || []).slice(0, 10);

  const dimRows = Object.entries(dims).map(([key, val]) => {
    const color = DIM_COLORS[key] || '#7c3aed';
    return `
      <div class="modal-dim-row">
        <span class="modal-dim-name">${key.charAt(0).toUpperCase() + key.slice(1)}</span>
        <div class="modal-dim-track">
          <div class="modal-dim-fill" style="width:${Math.round(val*100)}%;background:${color}"></div>
        </div>
        <span class="modal-dim-val">${val.toFixed(3)}</span>
      </div>
    `;
  }).join('');

  const skillTags = skills.map(s => `<span class="modal-tag">${s}</span>`).join('');

  const github = c.github_score >= 0
    ? c.github_score.toFixed(0) + '/100'
    : 'No GitHub';

  document.getElementById('modal-content').innerHTML = `
    <div class="modal-cid">${c.candidate_id} · Rank #${rank}</div>
    <div class="modal-title">${c.current_title || 'Unknown Role'} @ ${c.current_company || 'Unknown'}</div>
    <div class="modal-headline">${c.headline || ''}</div>

    <div style="display:flex;align-items:center;gap:1rem;margin-bottom:1rem;">
      <div>
        <div style="font-size:0.7rem;color:var(--text3);margin-bottom:2px;">COMPOSITE SCORE</div>
        <div class="modal-score-big">${score.toFixed(4)}</div>
      </div>
      <div style="flex:1">
        <div class="modal-dims">${dimRows}</div>
      </div>
    </div>

    <div class="modal-section">
      <div class="modal-section-title">Profile</div>
      <div class="modal-meta-grid">
        <div class="modal-meta-item">
          <span class="modal-meta-key">Experience</span>
          <span class="modal-meta-val">${c.years_exp || 0} years</span>
        </div>
        <div class="modal-meta-item">
          <span class="modal-meta-key">Location</span>
          <span class="modal-meta-val">${c.location || c.country || '—'}</span>
        </div>
        <div class="modal-meta-item">
          <span class="modal-meta-key">Work Mode</span>
          <span class="modal-meta-val">${c.work_mode || '—'}</span>
        </div>
        <div class="modal-meta-item">
          <span class="modal-meta-key">Notice Period</span>
          <span class="modal-meta-val">${c.notice_days || '—'} days</span>
        </div>
        <div class="modal-meta-item">
          <span class="modal-meta-key">Response Rate</span>
          <span class="modal-meta-val">${((c.response_rate || 0) * 100).toFixed(0)}%</span>
        </div>
        <div class="modal-meta-item">
          <span class="modal-meta-key">GitHub Score</span>
          <span class="modal-meta-val">${github}</span>
        </div>
      </div>
    </div>

    ${skills.length > 0 ? `
    <div class="modal-section">
      <div class="modal-section-title">Skills</div>
      <div class="modal-tags">${skillTags}</div>
    </div>` : ''}

    <div class="modal-section">
      <div class="modal-section-title">Recruiter Reasoning</div>
      <div class="modal-reasoning">${c.reasoning || '—'}</div>
    </div>
  `;

  document.getElementById('modal-overlay').classList.remove('hidden');
}

function closeModal() {
  document.getElementById('modal-overlay').classList.add('hidden');
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeModal();
});

// ── Download / Validate ────────────────────────────────────────
function downloadCSV() {
  window.location.href = '/api/download';
}

function downloadXLSX() {
  window.location.href = '/api/download_xlsx';
}


async function validateCSV() {
  const el = document.getElementById('validate-result');
  el.className = 'validate-result';
  el.textContent = 'Validating...';
  el.classList.remove('hidden');

  try {
    const res = await fetch('/api/validate');
    const data = await res.json();
    el.textContent = data.message || (data.valid ? 'Submission is valid.' : 'Validation failed.');
    el.classList.add(data.valid ? 'pass' : 'fail');
  } catch (e) {
    el.textContent = 'Error: ' + e.message;
    el.classList.add('fail');
  }
}

// ── Helpers ────────────────────────────────────────────────────
function setStatus(status, msg) {
  if (status === 'done') {
    document.getElementById('progress-msg').textContent = msg || 'Ranking complete!';
    document.getElementById('progress-bar').style.background =
      'linear-gradient(90deg, var(--green), #34d399)';
  } else if (status === 'error') {
    document.getElementById('progress-msg').textContent = msg || 'Error occurred.';
    document.getElementById('progress-bar').style.background = 'var(--red)';
  }
}

function badge(text, color) {
  const el = document.getElementById('badge-status');
  el.textContent = text;
  el.className = 'badge badge-' + color;
}

// ── Interactive Hover Glow effect for Toggle ──
document.addEventListener('DOMContentLoaded', () => {
  const track = document.getElementById('toggle-track');
  if (track) {
    track.addEventListener('mousemove', e => {
      const rect = track.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * 100;
      const y = ((e.clientY - rect.top) / rect.height) * 100;
      track.style.setProperty('--glow-x', `${x}%`);
      track.style.setProperty('--glow-y', `${y}%`);
    });
  }
});

// ── Theme toggle ───────────────────────────────────────────────
function toggleTheme() {
  const body = document.body;
  const isLight = body.classList.toggle('light-theme');
  localStorage.setItem('theme', isLight ? 'light' : 'dark');
  updateThemeIcons(isLight);
}

function updateThemeIcons(isLight) {
  const sun = document.querySelector('.sun-icon');
  const moon = document.querySelector('.moon-icon');
  if (sun && moon) {
    if (isLight) {
      sun.classList.remove('hidden');
      moon.classList.add('hidden');
    } else {
      sun.classList.add('hidden');
      moon.classList.remove('hidden');
    }
  }
}

// Initial theme load
document.addEventListener('DOMContentLoaded', () => {
  const savedTheme = localStorage.getItem('theme');
  const prefersLight = window.matchMedia('(prefers-color-scheme: light)').matches;
  
  if (savedTheme === 'light' || (!savedTheme && prefersLight)) {
    document.body.classList.add('light-theme');
    updateThemeIcons(true);
  } else {
    updateThemeIcons(false);
  }
});
