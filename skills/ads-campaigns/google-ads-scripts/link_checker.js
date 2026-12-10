/* Broken final URL checker (Google Ads Scripts). Fetches each unique final URL of enabled ads/keywords; emails 4xx/5xx. Read-only. */
var CONFIG = { EMAILS: 'alerts@example.com', MAX_URLS: 400 };

function main() {
  var urls = {}, q = ["SELECT ad_group_ad.ad.final_urls FROM ad_group_ad WHERE ad_group_ad.status = 'ENABLED' AND campaign.status = 'ENABLED' AND ad_group.status = 'ENABLED'",
    "SELECT ad_group_criterion.final_urls FROM keyword_view WHERE ad_group_criterion.status = 'ENABLED' AND campaign.status = 'ENABLED'"];
  q.forEach(function (query) {
    var it = AdsApp.search(query);
    while (it.hasNext()) { var r = it.next(), list = (r.adGroupAd ? r.adGroupAd.ad.finalUrls : r.adGroupCriterion.finalUrls) || [];
      list.forEach(function (u) { urls[u.split('#')[0]] = true; }); }
  });
  var bad = [], n = 0;
  Object.keys(urls).slice(0, CONFIG.MAX_URLS).forEach(function (u) {
    n++;
    try { var code = UrlFetchApp.fetch(u, { muteHttpExceptions: true, followRedirects: true, validateHttpsCertificates: true }).getResponseCode();
      if (code >= 400) bad.push(code + '  ' + u);
    } catch (e) { bad.push('ERR  ' + u + '  ' + e); }
  });
  Logger.log('Checked ' + n + ' URLs, ' + bad.length + ' broken');
  if (bad.length) MailApp.sendEmail(CONFIG.EMAILS, '[Broken URLs] ' + AdsApp.currentAccount().getName() + ': ' + bad.length,
    bad.join('\n') + '\nFix the page or the final URL. Ads were not paused.');
}
