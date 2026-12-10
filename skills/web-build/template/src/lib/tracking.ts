// What the site loads, derived from site.json. Used by the analytics, consent banner and privacy/cookie pages,
// so the policy always matches what actually runs.
import site from '../site.json';

export type Tool = { id: string; name: string; company: string; purpose: string; cookies: string; consent: 'none' | 'analytics' | 'marketing'; privacy: string; transfer?: string };

const an: any = site.analytics ?? {};
export const tools: Tool[] = [
  {id: 'cloudflare', name: 'Cloudflare Pages', company: 'Cloudflare, Inc.', purpose: 'Hosting, security and delivering the website', cookies: 'None set by us; Cloudflare may set strictly necessary security cookies (e.g. __cf_bm)', consent: 'none', privacy: 'https://www.cloudflare.com/privacypolicy/', transfer: 'USA (EU-US Data Privacy Framework, UK Extension)'},
  ...(an.plausibleDomain ? [{id: 'plausible', name: 'Plausible Analytics', company: 'Plausible Insights OÜ (EU)', purpose: 'Privacy-friendly visit statistics, no personal data kept', cookies: 'None', consent: 'none' as const, privacy: 'https://plausible.io/data-policy'}] : []),
  ...(an.umami?.websiteId ? [{id: 'umami', name: 'Umami Analytics', company: an.umami.src?.includes('cloud.umami.is') ? 'Umami Software, Inc.' : 'Self-hosted by us', purpose: 'Privacy-friendly visit statistics, no cookies', cookies: 'None', consent: 'none' as const, privacy: 'https://umami.is/privacy'}] : []),
  ...(an.cloudflareBeacon ? [{id: 'cfwa', name: 'Cloudflare Web Analytics', company: 'Cloudflare, Inc.', purpose: 'Privacy-friendly visit and performance statistics', cookies: 'None', consent: 'none' as const, privacy: 'https://www.cloudflare.com/privacypolicy/'}] : []),
  ...(an.ga4 ? [{id: 'ga4', name: 'Google Analytics 4', company: 'Google Ireland Ltd', purpose: 'Detailed visit statistics and conversion measurement', cookies: '_ga, _ga_* (up to 2 years)', consent: 'analytics' as const, privacy: 'https://policies.google.com/privacy', transfer: 'USA (EU-US Data Privacy Framework)'}] : []),
  ...(an.metaPixel ? [{id: 'meta', name: 'Meta Pixel', company: 'Meta Platforms Ireland Ltd', purpose: 'Measuring and targeting Facebook/Instagram ads', cookies: '_fbp (3 months)', consent: 'marketing' as const, privacy: 'https://www.facebook.com/privacy/policy/', transfer: 'USA (EU-US Data Privacy Framework)'}] : []),
  ...(site.turnstileSiteKey ? [{id: 'turnstile', name: 'Cloudflare Turnstile', company: 'Cloudflare, Inc.', purpose: 'Stopping spam on the contact form (strictly necessary)', cookies: 'None (may use local storage for the challenge)', consent: 'none' as const, privacy: 'https://www.cloudflare.com/turnstile-privacy-policy/'}] : []),
];
export const needsConsent = tools.some((t) => t.consent !== 'none');
export const consentCategories = [...new Set(tools.filter((t) => t.consent !== 'none').map((t) => t.consent))];
