// Freely licensed photos from Wikimedia Commons. The licence is read from Commons itself, and the credit is printed on the picture.
export interface Photo {bytes: Buffer; mime: string; credit: string; page: string}
const FREE = /^(cc0|public domain|pd\b|cc by(-sa)? \d(\.\d)?)/i; // no "NC" and no "ND"
const plain = (s: string) => s.replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&#0?39;|&quot;/g, "'").replace(/\s+/g, ' ').trim();
/** Wikimedia asks busy clients to slow down (429). Wait and try again, a few times at most. */
export const polite = async (http: typeof fetch, url: string | URL, init: RequestInit, waits = [4000, 12000, 25000]) => {
  for (let i = 0; ; i++) {
    const r = await http(url, init);
    if (r.status !== 429 || i >= waits.length) return r;
    await new Promise((ok) => setTimeout(ok, Math.min(30000, Math.max(waits[i], (Number(r.headers.get('retry-after')) || 0) * 1000))));
  }
};
export async function commonsPhoto(name: string, http: typeof fetch = fetch): Promise<Photo> {
  const headers = {'User-Agent': 'x-brand/1.0 (personal publishing tool)'};
  const q = new URLSearchParams({action: 'query', titles: `File:${name.replace(/^File:/, '')}`, prop: 'imageinfo', iiprop: 'url|mime|extmetadata', iiurlwidth: '1920', format: 'json', formatversion: '2'});
  const r = await polite(http, `https://commons.wikimedia.org/w/api.php?${q}`, {headers, signal: AbortSignal.timeout(30000)});
  if (!r.ok) throw new Error(`Wikimedia Commons: HTTP ${r.status}`);
  const i = ((await r.json()) as any).query?.pages?.[0]?.imageinfo?.[0];
  if (!i) throw new Error(`the photo "${name}" does not exist on Wikimedia Commons`);
  const m = i.extmetadata ?? {}, licence = plain(m.LicenseShortName?.value ?? ''), author = plain(m.Artist?.value ?? '').slice(0, 70);
  if (!FREE.test(licence) || /\b(nc|nd)\b/i.test(licence)) throw new Error(`the licence of this photo does not allow this use (${licence || 'unknown'})`);
  if (!author && !/cc0|public domain|^pd/i.test(licence)) throw new Error('the photo has no named author, so it cannot be credited');
  const url = new URL(i.thumburl ?? i.url);
  if (url.protocol !== 'https:' || url.hostname !== 'upload.wikimedia.org' && url.hostname !== 'thumb.wikimedia.org') throw new Error('unexpected photo address');
  const f = await polite(http, url, {headers, signal: AbortSignal.timeout(60000)});
  const mime = f.headers.get('content-type')?.split(';')[0] ?? '';
  if (!f.ok || !/^image\/(jpeg|png|webp)$/.test(mime)) throw new Error('the photo could not be loaded');
  return {bytes: Buffer.from(await f.arrayBuffer()), mime, credit: [author, licence, 'Wikimedia Commons'].filter(Boolean).join(', '), page: i.descriptionurl};
}
