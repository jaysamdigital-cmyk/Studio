/* Budget pacing alert (Google Ads Scripts). Read-only: emails when the month is projected to over- or under-spend.
   Paste into Tools > Bulk actions > Scripts, set CONFIG, Preview, then schedule daily. */
var CONFIG = { MONTHLY_BUDGET: 3000, EMAILS: 'alerts@example.com', OVER: 1.10, UNDER: 0.85, MIN_DAY: 3 };

function main() {
  var acct = AdsApp.currentAccount(), tz = acct.getTimeZone();
  var now = new Date(), day = Number(Utilities.formatDate(now, tz, 'd')), y = Number(Utilities.formatDate(now, tz, 'yyyy')), m = Number(Utilities.formatDate(now, tz, 'M'));
  var daysInMonth = new Date(y, m, 0).getDate();
  var row = AdsApp.search("SELECT metrics.cost_micros FROM customer WHERE segments.date DURING THIS_MONTH");
  var spent = 0; while (row.hasNext()) spent += Number(row.next().metrics.costMicros) / 1e6;
  var elapsed = Math.max(1, day - 1 + 0.5);                // today is partial
  var projected = spent / elapsed * daysInMonth, ratio = projected / CONFIG.MONTHLY_BUDGET;
  var msg = acct.getName() + ': spent ' + spent.toFixed(2) + ' ' + acct.getCurrencyCode() + ' by day ' + day + '/' + daysInMonth +
    ', projected ' + projected.toFixed(2) + ' vs budget ' + CONFIG.MONTHLY_BUDGET + ' (' + Math.round(ratio * 100) + '%).';
  Logger.log(msg);
  if (day < CONFIG.MIN_DAY) return;
  if (ratio > CONFIG.OVER || ratio < CONFIG.UNDER) {
    MailApp.sendEmail(CONFIG.EMAILS, '[Pacing] ' + acct.getName() + (ratio > 1 ? ' over' : ' under') + 'spending', msg +
      '\nNo changes were made. Review campaign budgets and bid strategies.');
  }
}
