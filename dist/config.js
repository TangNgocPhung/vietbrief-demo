// Remote Python backend URL for GitHub Pages / static Spaces (e.g. 'https://<user>-vietbrief-demo.hf.space').
// Leave empty to run browser-only extractive mode on GitHub Pages.
// Local server (127.0.0.1) and the Hugging Face Space itself always use same-origin /api/*.
export const API_BASE_URL = '';

export function sanitizeApiBase(raw, pageProtocol = 'https:') {
  if (typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  if (!trimmed) return '';
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return '';
  }
  if (parsed.username || parsed.password) return '';
  const isLocal = parsed.hostname === '127.0.0.1' || parsed.hostname === 'localhost';
  if (parsed.protocol !== 'https:' && !(parsed.protocol === 'http:' && (isLocal || pageProtocol === 'http:'))) {
    return '';
  }
  const pathname = parsed.pathname.replace(/\/+$/, '');
  return `${parsed.origin}${pathname}`;
}

export function resolveApiBase({ search = '', hostname = '', protocol = 'https:', configuredBase = API_BASE_URL } = {}) {
  const params = new URLSearchParams(search);
  const override = sanitizeApiBase(params.get('api') || '', protocol);
  if (override) return override;
  // Static hosts (GitHub Pages, static Hugging Face Spaces) have no /api/* of their own.
  if (hostname.endsWith('.github.io') || hostname.endsWith('.static.hf.space')) {
    return sanitizeApiBase(configuredBase, protocol);
  }
  return '';
}
