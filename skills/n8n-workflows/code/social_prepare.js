// n8n Code node: "Check post" (Run Once for All Items). Input: Webhook v2 or Form Trigger items with a post draft.
// Output: {ok, problems[], post{...}, approvalMessage}. Platform limits are character counts as of 2026.
const LIMITS = { linkedin: 3000, instagram: 2200, x: 280, facebook: 63206, tiktok: 4000, threads: 500 };
const out = [];
for (const item of $input.all()) {
  const b = item.json.body || item.json;
  const post = {
    client: String(b.client || '').trim(), platform: String(b.platform || '').toLowerCase().trim(),
    text: String(b.text || '').trim(), media_url: String(b.media_url || '').trim(),
    publish_at: String(b.publish_at || '').trim(), author: String(b.author || '').trim(),
  };
  const problems = [];
  if (!post.client) problems.push('client missing');
  if (!(post.platform in LIMITS)) problems.push(`platform must be one of ${Object.keys(LIMITS).join(', ')}`);
  else if ([...post.text].length > LIMITS[post.platform]) problems.push(`text is ${[...post.text].length} chars; ${post.platform} allows ${LIMITS[post.platform]}`);
  if (!post.text) problems.push('text missing');
  if (post.platform === 'instagram' && !post.media_url) problems.push('instagram needs media');
  if (post.media_url && !/^https:\/\//.test(post.media_url)) problems.push('media_url must be https');
  if (post.publish_at && isNaN(Date.parse(post.publish_at))) problems.push('publish_at is not a date');
  const tags = (post.text.match(/#\w+/g) || []).length;
  if (tags > 5) problems.push(`${tags} hashtags; keep to 5 or fewer`);
  if (/\b(guarantee[ds]?|best in the world|cure[sd]?|risk[- ]free)\b/i.test(post.text)) problems.push('claim needs substantiation (ASA/FTC)');
  const when = post.publish_at ? new Date(post.publish_at).toUTCString() : 'next free slot';
  out.push({ json: { ok: problems.length === 0, problems, post,
    approvalMessage: `Approve this ${post.platform} post for ${post.client}? Scheduled: ${when}\n\n${post.text}` +
      (post.media_url ? `\n\nMedia: ${post.media_url}` : '') } });
}
return out;
