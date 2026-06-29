const refreshBtn = document.getElementById('refreshBtn');
const uploadForm = document.getElementById('uploadForm');
const vodUrlInput = document.getElementById('vodUrl');
const vodFileInput = document.getElementById('vodFile');
const outputPlatformSelect = document.getElementById('outputPlatform');
const clipCountSelect = document.getElementById('clipCount');
const uploadMessage = document.getElementById('uploadMessage');
const currentVod = document.getElementById('currentVod');
const clipList = document.getElementById('clipList');

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    throw new Error('Request failed');
  }
  return response.json();
}

function renderCurrentVod(vods) {
  const latest = vods[0];
  if (!latest) {
    currentVod.innerHTML = '<div class="small">No files have been added yet.</div>';
    return;
  }

  currentVod.innerHTML = `
    <div class="status-row"><span class="status-label">File</span><strong>${latest.title}</strong></div>
    <div class="status-row"><span class="status-label">Status</span><span>${latest.status}</span></div>
    <div class="status-row"><span class="status-label">Platform</span><span>${latest.output_platform || latest.platform}</span></div>
    <div class="status-row"><span class="status-label">Source</span><span>${latest.source_url || latest.platform}</span></div>
  `;
}

function renderClips(clips) {
  if (!clips.length) {
    clipList.innerHTML = '<div class="clip-item"><strong>No clips yet</strong><div class="small">Processed files will show their generated clip output here.</div></div>';
    return;
  }

  clipList.innerHTML = clips.map((clip) => `
    <div class="clip-item">
      <strong>${clip.title}</strong>
      <div class="small">Output: ${clip.platform}</div>
      <div class="small">Length: ${clip.duration} • Score ${clip.score}</div>
      <div class="small">Status: ${clip.status}</div>
      <div class="small">File: ${clip.output_path}</div>
      <div class="action-row">
        <a href="${clip.download_url}" target="_blank" rel="noopener noreferrer">Download</a>
        <a href="${clip.preview_url}" target="_blank" rel="noopener noreferrer">Open</a>
        <button type="button" class="delete-btn" data-clip-id="${clip.id}">Delete</button>
      </div>
    </div>
  `).join('');
}

async function processVod(event) {
  event.preventDefault();
  uploadMessage.textContent = 'Queuing your VOD...';

  try {
    const payload = await fetchJson('/vods/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        vod_url: vodUrlInput.value || (vodFileInput.files[0] ? vodFileInput.files[0].name : ''),
        output_platform: outputPlatformSelect.value,
        clip_count: Number(clipCountSelect.value),
      }),
    });

    uploadMessage.textContent = payload.message;
    uploadForm.reset();
    await loadDashboard();
  } catch (error) {
    uploadMessage.textContent = 'We could not queue that VOD. Please try again.';
  }
}

async function loadDashboard() {
  try {
    const [vodData, clipData] = await Promise.all([
      fetchJson('/vods'),
      fetchJson('/clips'),
    ]);
    renderCurrentVod(vodData.vods);
    renderClips(clipData.clips);
  } catch (error) {
    currentVod.innerHTML = '<div class="small">Unable to load dashboard data.</div>';
    clipList.innerHTML = '';
  }
}

refreshBtn.addEventListener('click', loadDashboard);
uploadForm.addEventListener('submit', processVod);

clipList.addEventListener('click', async (event) => {
  const button = event.target.closest('.delete-btn');
  if (!button) {
    return;
  }

  const clipId = button.getAttribute('data-clip-id');
  if (!clipId) {
    return;
  }

  try {
    await fetchJson(`/clips/${clipId}`, { method: 'DELETE' });
    await loadDashboard();
  } catch (error) {
    uploadMessage.textContent = 'Unable to delete that clip.';
  }
});

loadDashboard();
