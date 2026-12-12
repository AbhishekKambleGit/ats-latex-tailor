const apiUrl = (import.meta.env?.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');

export async function request(path, method = 'GET', body) {
  const response = await fetch(apiUrl + '/api/' + path, {
    method, headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body && JSON.stringify(body)
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === 'string' ? error.detail : 'Request failed (' + response.status + '). Check the inputs and API connection.');
  }
  return response.status === 204 ? null : response.json();
}
