// Browser side: send the same event to the pixel and the Worker with one event_id, only after marketing consent.
// Works with web-build's Consent.astro (localStorage "consent" -> {marketing: true}). Include after the pixel loads.
export function trackMeta(eventName, { user = {}, custom = {}, endpoint = '/capi/e' } = {}) {
  let c = {}; try { c = JSON.parse(localStorage.getItem('consent') || '{}'); } catch (_) {}
  if (!(c.marketing || (c.categories && c.categories.marketing))) return;          // no consent: send nothing
  const eventId = (crypto.randomUUID && crypto.randomUUID()) || String(Date.now()) + Math.random().toString(16).slice(2);
  if (window.fbq) window.fbq('track', eventName, custom, { eventID: eventId });   // browser pixel, same id
  fetch(endpoint, { method: 'POST', credentials: 'include', keepalive: true, headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ event_name: eventName, event_id: eventId, event_source_url: location.href, consent: true, user, custom_data: custom }) })
    .catch(() => {});
}
// e.g. after a lead form succeeds: trackMeta('Lead', { user: { email: form.email.value }, custom: { content_name: 'Contact form' } })
