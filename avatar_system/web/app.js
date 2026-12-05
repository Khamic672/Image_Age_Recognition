const $ = (id) => document.getElementById(id);
let avatars = [], selected = null, photoBlob = null, stream = null, previewUrl = null, busy = false;
let recommended = new Set();
const tell = (message) => { $('status').textContent = message; };
$('personalize').addEventListener('click', () => {
  document.querySelector('.input-panel').hidden = false;
  $('photo-title').scrollIntoView({behavior: 'smooth', block: 'center'});
  tell('Upload a photo or take a snapshot to detect your face and find a matching avatar.');
});

async function api(url, options = {}) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) {
    const detail = body.detail;
    throw new Error(typeof detail === 'string' ? detail : detail?.message || 'Please check your input and try again.');
  }
  return body;
}

function choose(id) {
  const avatar = avatars.find(a => a.avatar_id === id);
  if (!avatar) return;
  selected = id;
  $('avatar-preview').src = '/' + avatar.asset_path;
  $('avatar-name').textContent = avatar.name;
  $('confirm').disabled = false;
  $('suggestion-label').textContent = recommended.has(id) ? 'SUGGESTED FOR YOU' : 'YOUR SELECTION';
  document.querySelectorAll('.avatar-option').forEach(button => button.setAttribute('aria-pressed', button.dataset.id === id));
}

function renderGallery() {
  $('gallery').replaceChildren();
  avatars.forEach(avatar => {
    const button = document.createElement('button');
    button.className = 'avatar-option' + (recommended.has(avatar.avatar_id) ? ' recommended' : '');
    button.dataset.id = avatar.avatar_id;
    button.title = avatar.name + ' (' + avatar.category + ')';
    button.setAttribute('aria-label', button.title);
    button.setAttribute('aria-pressed', avatar.avatar_id === selected);
    const image = document.createElement('img');
    image.src = '/' + avatar.asset_path;
    image.alt = '';
    button.append(image);
    button.addEventListener('click', () => choose(avatar.avatar_id));
    $('gallery').append(button);
  });
}

function stopCamera() {
  if (stream) stream.getTracks().forEach(track => track.stop());
  stream = null;
  $('camera').srcObject = null;
  $('camera').hidden = true;
  $('capture').hidden = true;
  $('stop-camera').hidden = true;
  $('photo').hidden = !photoBlob;
  $('photo-placeholder').hidden = !!photoBlob;
}

function showProcessing(result) {
  const match = result.status === 'success'
    ? avatars.find(avatar => avatar.avatar_id === result.suggestions[0]?.avatar_id)
    : null;
  $('processing-input').src = previewUrl;
  $('processing-grid').src = 'data:image/jpeg;base64,' + result.grid_overlay;
  $('processing-output').hidden = !match;
  if (match) $('processing-output').src = '/' + match.asset_path;
  else $('processing-output').removeAttribute('src');
  $('processing-match').textContent = match ? match.name : 'No close match found.';
  const labels = {
    face_aspect_ratio: 'Face height',
    eye_distance_ratio: 'Eye-center distance',
    eye_width_ratio: 'Mean eye width',
    nose_width_ratio: 'Nose width',
    mouth_width_ratio: 'Mouth width',
  };
  $('processing-ratios').replaceChildren();
  for (const [key, value] of Object.entries(result.dimension_map)) {
    const term = document.createElement('dt');
    term.textContent = labels[key] + ' / face width';
    const ratio = document.createElement('dd');
    ratio.textContent = value.toFixed(3);
    $('processing-ratios').append(term, ratio);
  }
  $('processing').hidden = false;
}

function setPhoto(blob) {
  $('processing').hidden = true;
  stopCamera();
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  photoBlob = blob;
  previewUrl = URL.createObjectURL(blob);
  $('photo').src = previewUrl;
  $('photo').hidden = false;
  $('photo-placeholder').hidden = true;
  $('analyze').disabled = busy;
  recommended.clear();
  renderGallery();
  if (selected) choose(selected);
  tell('Photo ready. Find a suggestion, or choose any avatar.');
}

$('upload').addEventListener('change', event => {
  const file = event.target.files[0];
  if (!file) return;
  if (file.size > 8 * 1024 * 1024) { tell('Use a photo smaller than 8 MB.'); return; }
  setPhoto(file);
});
$('start-camera').addEventListener('click', async () => {
  stopCamera();
  try {
    stream = await navigator.mediaDevices.getUserMedia({video: {facingMode: 'user'}, audio: false});
    $('camera').srcObject = stream;
    $('camera').hidden = false;
    $('photo').hidden = true;
    $('photo-placeholder').hidden = true;
    $('capture').hidden = false;
    $('stop-camera').hidden = false;
    await $('camera').play();
  } catch { stopCamera(); tell('Camera unavailable. Allow camera access or upload a photo.'); }
});
$('stop-camera').addEventListener('click', stopCamera);
$('capture').addEventListener('click', () => {
  const video = $('camera');
  if (!video.videoWidth) return;
  const canvas = document.createElement('canvas');
  canvas.width = video.videoWidth; canvas.height = video.videoHeight;
  canvas.getContext('2d').drawImage(video, 0, 0);
  canvas.toBlob(blob => { if (blob) setPhoto(blob); }, 'image/jpeg', 0.92);
});
$('analyze').addEventListener('click', async () => {
  if (!photoBlob || busy) return;
  busy = true;
  stopCamera();
  $('processing').hidden = true;
  const controls = ['analyze', 'upload', 'start-camera', 'capture', 'category', 'skip'];
  controls.forEach(id => $(id).disabled = true);
  tell('Looking at facial proportions…');
  const data = new FormData();
  data.append('image', photoBlob, 'photo.jpg');
  if ($('category').value) data.append('category', $('category').value);
  try {
    const result = await api('/api/avatar/analyze', {method: 'POST', body: data});
    recommended = new Set(result.status === 'success' ? result.suggestions.map(s => s.avatar_id) : []);
    renderGallery();
    if (result.suggestions.length) choose(result.suggestions[0].avatar_id);
    if (result.grid_overlay) showProcessing(result);
    tell(result.message);
  } catch (error) { tell(error.message); }
  finally { busy = false; controls.forEach(id => $(id).disabled = false); }
});
$('confirm').addEventListener('click', async () => {
  $('confirm').disabled = true;
  try {
    await api('/api/avatar/confirm', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({avatar_id: selected})});
    tell('Saved! This avatar is now selected for your local profile.');
  } catch (error) { tell(error.message); }
  finally { $('confirm').disabled = false; }
});
$('skip').addEventListener('click', () => {
  $('processing').hidden = true;
  stopCamera();
  photoBlob = null;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = null;
  $('photo').removeAttribute('src'); $('photo').hidden = true;
  $('photo-placeholder').hidden = false;
  $('upload').value = ''; $('analyze').disabled = true;
  tell('Skipped. Your saved selection is unchanged. You can choose an avatar whenever you like.');
});
window.addEventListener('pagehide', stopCamera);

async function initialize() {
  try {
    const [catalog, profile, health] = await Promise.all([api('/api/avatar/library'), api('/api/avatar/profile'), api('/health')]);
    avatars = catalog.avatars;
    renderGallery();
    choose(profile.avatar_id || catalog.default_avatar_id);
    if (!health.analysis_available) tell('Photo analysis is unavailable. You can still choose and save any avatar.');
  } catch { tell('Could not load the gallery. Refresh the page to try again.'); }
}
initialize();
