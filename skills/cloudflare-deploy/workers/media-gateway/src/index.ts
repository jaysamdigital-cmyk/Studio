/**
 * GET  /m/<key>          -> stream object from R2 (Range + conditional requests, immutable cache headers)
 * HEAD /m/<key>          -> metadata only
 * PUT  /m/<key>          -> upload (Authorization: Bearer $UPLOAD_TOKEN); content-type taken from request
 * DELETE /m/<key>        -> delete (same auth)
 * GET  /list?prefix=     -> JSON listing (same auth)
 * Keys look like clients/<client>/<project>/<file>. Never expose UPLOAD_TOKEN in client-side code.
 */
interface Env { MEDIA: R2Bucket; UPLOAD_TOKEN?: string; CACHE_SECONDS?: string; }

const authed = (req: Request, env: Env) =>
  !!env.UPLOAD_TOKEN && req.headers.get('Authorization') === `Bearer ${env.UPLOAD_TOKEN}`;

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const url = new URL(req.url);
    if (url.pathname === '/list') {
      if (!authed(req, env)) return new Response('Unauthorized', {status: 401});
      const l = await env.MEDIA.list({prefix: url.searchParams.get('prefix') || undefined, limit: 1000});
      return Response.json(l.objects.map((o) => ({key: o.key, size: o.size, uploaded: o.uploaded})));
    }
    if (!url.pathname.startsWith('/m/')) return new Response('Not found', {status: 404});
    const key = decodeURIComponent(url.pathname.slice(3));
    if (!key || key.includes('..')) return new Response('Bad key', {status: 400});

    switch (req.method) {
      case 'PUT': {
        if (!authed(req, env)) return new Response('Unauthorized', {status: 401});
        const obj = await env.MEDIA.put(key, req.body, {
          httpMetadata: {contentType: req.headers.get('content-type') || 'application/octet-stream'}});
        return Response.json({key, size: obj?.size, url: `${url.origin}/m/${encodeURI(key)}`}, {status: 201});
      }
      case 'DELETE': {
        if (!authed(req, env)) return new Response('Unauthorized', {status: 401});
        await env.MEDIA.delete(key);
        return new Response(null, {status: 204});
      }
      case 'GET':
      case 'HEAD': {
        const obj = await env.MEDIA.get(key, {range: req.headers, onlyIf: req.headers});
        if (!obj) return new Response('Not found', {status: 404});
        const headers = new Headers();
        obj.writeHttpMetadata(headers);
        headers.set('etag', obj.httpEtag);
        headers.set('accept-ranges', 'bytes');
        headers.set('cache-control', `public, max-age=${env.CACHE_SECONDS || '86400'}, immutable`);
        if (!('body' in obj)) return new Response(null, {status: 304, headers}); // precondition matched
        const range = (obj as R2ObjectBody).range as {offset: number; length?: number} | undefined;
        if (range && req.headers.has('range')) {
          const end = range.offset + (range.length ?? obj.size - range.offset) - 1;
          headers.set('content-range', `bytes ${range.offset}-${end}/${obj.size}`);
          return new Response(req.method === 'HEAD' ? null : obj.body, {status: 206, headers});
        }
        return new Response(req.method === 'HEAD' ? null : obj.body, {headers});
      }
      default:
        return new Response('Method not allowed', {status: 405, headers: {allow: 'GET, HEAD, PUT, DELETE'}});
    }
  },
};
