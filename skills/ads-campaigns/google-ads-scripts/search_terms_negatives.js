/* Negative keyword suggestions (Google Ads Scripts). Search terms with spend and no conversions -> a Google Sheet for review.
   Never adds negatives itself: a human reviews the sheet and applies them. */
var CONFIG = { SHEET_URL: '', EMAILS: 'alerts@example.com', DAYS: 'LAST_30_DAYS', MIN_COST: 20, MIN_CLICKS: 10, PROTECT: ['brandname'] };

function main() {
  var it = AdsApp.search("SELECT search_term_view.search_term, campaign.name, ad_group.name, metrics.clicks, metrics.cost_micros, metrics.conversions " +
    "FROM search_term_view WHERE segments.date DURING " + CONFIG.DAYS + " AND metrics.conversions = 0 AND metrics.clicks >= " + CONFIG.MIN_CLICKS);
  var rows = [], grams = {};
  while (it.hasNext()) {
    var r = it.next(), term = r.searchTermView.searchTerm, cost = Number(r.metrics.costMicros) / 1e6;
    if (cost < CONFIG.MIN_COST || CONFIG.PROTECT.some(function (p) { return term.toLowerCase().indexOf(p) >= 0; })) continue;
    rows.push([term, r.campaign.name, r.adGroup.name, Number(r.metrics.clicks), cost]);
    term.toLowerCase().split(/\s+/).forEach(function (w) { if (w.length > 2) grams[w] = (grams[w] || 0) + cost; });
  }
  rows.sort(function (a, b) { return b[4] - a[4]; });
  var top = Object.keys(grams).sort(function (a, b) { return grams[b] - grams[a]; }).slice(0, 20).map(function (w) { return [w, grams[w]]; });
  Logger.log(rows.length + ' candidate search terms; top wasted words: ' + top.slice(0, 5).map(function (g) { return g[0]; }).join(', '));
  if (!CONFIG.SHEET_URL) return;
  var ss = SpreadsheetApp.openByUrl(CONFIG.SHEET_URL), sh = ss.getSheetByName('Negatives') || ss.insertSheet('Negatives');
  sh.clear(); sh.appendRow(['Search term', 'Campaign', 'Ad group', 'Clicks', 'Cost', 'Add as negative? (y/n)']);
  rows.forEach(function (r) { sh.appendRow(r.concat([''])); });
  var g = ss.getSheetByName('Wasted words') || ss.insertSheet('Wasted words'); g.clear(); g.appendRow(['Word', 'Cost with no conversions']);
  top.forEach(function (r) { g.appendRow(r); });
  MailApp.sendEmail(CONFIG.EMAILS, '[Negatives] ' + rows.length + ' search terms to review', CONFIG.SHEET_URL);
}
