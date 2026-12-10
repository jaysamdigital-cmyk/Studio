/* Anomaly alerts (Google Ads Scripts). Compares yesterday with the same weekday over the previous 4 weeks. Read-only. */
var CONFIG = { EMAILS: 'alerts@example.com', DROP: 0.5, SPIKE: 1.8, MIN_CLICKS: 20, METRICS: ['clicks', 'cost', 'conversions', 'impressions'] };

function main() {
  var acct = AdsApp.currentAccount(), tz = acct.getTimeZone();
  var it = AdsApp.search("SELECT segments.date, metrics.clicks, metrics.impressions, metrics.cost_micros, metrics.conversions FROM customer WHERE segments.date DURING LAST_30_DAYS");
  var byDate = {};
  while (it.hasNext()) { var r = it.next(); byDate[r.segments.date] = { clicks: Number(r.metrics.clicks), impressions: Number(r.metrics.impressions),
    cost: Number(r.metrics.costMicros) / 1e6, conversions: Number(r.metrics.conversions) }; }
  var y = new Date(Date.now() - 864e5), key = function (d) { return Utilities.formatDate(d, tz, 'yyyy-MM-dd'); };
  var today = byDate[key(y)] || { clicks: 0, impressions: 0, cost: 0, conversions: 0 }, past = [];
  for (var w = 1; w <= 4; w++) { var d = byDate[key(new Date(y.getTime() - w * 7 * 864e5))]; if (d) past.push(d); }
  if (past.length < 2) { Logger.log('Not enough history'); return; }
  var lines = [];
  CONFIG.METRICS.forEach(function (k) {
    var avg = past.reduce(function (s, d) { return s + d[k]; }, 0) / past.length;
    if (avg <= 0 || (k === 'clicks' && avg < CONFIG.MIN_CLICKS)) return;
    var ratio = today[k] / avg;
    if (ratio < CONFIG.DROP || ratio > CONFIG.SPIKE)
      lines.push(k + ': ' + today[k].toFixed(2) + ' vs usual ' + avg.toFixed(2) + ' (' + Math.round(ratio * 100) + '%)');
  });
  Logger.log(lines.join('\n') || 'No anomalies');
  if (lines.length) MailApp.sendEmail(CONFIG.EMAILS, '[Anomaly] ' + acct.getName() + ' ' + key(y), lines.join('\n') +
    '\nCheck: tracking tag firing, disapproved ads, budget limits, site outage, competitor activity. No changes were made.');
}
