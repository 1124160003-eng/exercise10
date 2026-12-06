// =====================================================================
//  api.js — client API untuk web admin.
//  Tugasnya sama seperti api_service.dart di Flutter: mengirim HTTP
//  request, membaca JSON, dan melempar error bila success = false.
// =====================================================================

const API_KEY_STORAGE = 'notif_admin_key';

function getApiKey() {
  try {
    return localStorage.getItem(API_KEY_STORAGE) || '';
  } catch {
    return '';
  }
}

function storeApiKey(key) {
  try {
    localStorage.setItem(API_KEY_STORAGE, key);
  } catch {
    // localStorage bisa diblokir browser; abaikan.
  }
}

/**
 * Panggil API.
 *   apiRequest('GET', '/api/users?search=budi')
 *   apiRequest('POST', '/api/notifications', { title: '...' })
 */
async function apiRequest(method, path, payload) {
  const options = {
    method,
    headers: { 'X-API-Key': getApiKey(), Accept: 'application/json' },
  };
  if (payload !== undefined) {
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(payload);
  }

  const startedAt = performance.now();
  let response;
  let json;
  try {
    response = await fetch(path, options);
    json = await response.json();
  } catch {
    throw new Error('Tidak dapat terhubung ke server / respons bukan JSON');
  }

  const duration = Math.round(performance.now() - startedAt);
  console.log(`[API] ${method} ${path} → ${response.status} (${duration} ms)`, json);

  if (!json.success) {
    const failure = new Error(json.message || `HTTP ${response.status}`);
    failure.status = response.status;
    failure.errors = json.errors;
    throw failure;
  }
  return json;
}

// ------------------------------------------------------- utilitas UI

/** Escape teks sebelum dimasukkan ke HTML (mencegah XSS). */
function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (character) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[character]));
}

function formatDate(iso) {
  if (!iso) return '-';
  return new Date(iso).toLocaleString('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  });
}

function showMessage(element, text, kind = 'ok') {
  element.className = `notice notice-${kind}`;
  element.textContent = text;
  element.hidden = false;
}

// --------------------------------------------- kotak API key di sidebar
document.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('apiKey');
  if (!input) return;

  input.value = getApiKey();
  document.getElementById('saveKey').addEventListener('click', () => {
    storeApiKey(input.value.trim());
    location.reload();
  });
});
