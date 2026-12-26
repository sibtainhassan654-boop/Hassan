// Google Gemini API, image generation. Docs: https://ai.google.dev/gemini-api/docs/image-generation
import {redact} from '../config.ts';
import {PRICES} from './budget.ts';
import {ImageError, type ImageProvider} from './provider.ts';

const API = 'https://generativelanguage.googleapis.com/v1beta/models';
const key = () => process.env.GEMINI_API_KEY?.trim() ?? '';
interface Answer {
  candidates?: {finishReason?: string; content?: {parts?: {text?: string; thought?: boolean; inlineData?: {mimeType: string; data: string}}[]}}[];
  promptFeedback?: {blockReason?: string}; usageMetadata?: {promptTokenCount?: number; candidatesTokenCount?: number; thoughtsTokenCount?: number}; error?: {message?: string};
}
export const gemini: ImageProvider = {
  name: 'gemini',
  ready: () => !!key(),
  async available(model, http = fetch) {
    if (!key()) return false;
    const r = await http(`${API}/${encodeURIComponent(model)}`, {headers: {'x-goog-api-key': key()}, signal: AbortSignal.timeout(20000)});
    if (r.status === 404) return false;
    if (!r.ok) throw new Error(`Gemini: ${redact((await r.json().catch(() => ({})) as Answer).error?.message ?? `HTTP ${r.status}`).slice(0, 200)}`);
    return ((await r.json()) as {supportedGenerationMethods?: string[]}).supportedGenerationMethods?.includes('generateContent') ?? false;
  },
  async generate({model, prompt, aspect}, http = fetch) {
    if (!key()) throw new ImageError('GEMINI_API_KEY is not set', false);
    let r: Response, j: Answer;
    try {
      r = await http(`${API}/${encodeURIComponent(model)}:generateContent`, {
        method: 'POST', headers: {'x-goog-api-key': key(), 'Content-Type': 'application/json'}, signal: AbortSignal.timeout(150000),
        body: JSON.stringify({contents: [{role: 'user', parts: [{text: prompt}]}], generationConfig: {responseModalities: ['IMAGE'], imageConfig: {aspectRatio: aspect, imageSize: '1K'}}}),
      });
      j = await r.json() as Answer;
    } catch { throw new ImageError('no usable answer from Gemini', true); }
    if (!r.ok) throw new ImageError(`Gemini: ${redact(j.error?.message ?? `HTTP ${r.status}`).slice(0, 250)}`, r.status >= 500);
    const c = j.candidates?.[0];
    const image = c?.content?.parts?.find((p) => p.inlineData && !p.thought)?.inlineData;
    const u = j.usageMetadata, p = PRICES[model];
    if (!image) throw new ImageError(`Gemini made no image (${j.promptFeedback?.blockReason ?? c?.finishReason ?? 'no reason given'})`, true);
    // image tokens at the image price, thinking at the text price
    const usd = p && u ? ((u.promptTokenCount ?? 0) * p.inputPerM + (u.candidatesTokenCount ?? p.imageTokens) * p.imagePerM + (u.thoughtsTokenCount ?? 0) * p.textPerM) / 1e6 : undefined;
    return {bytes: Buffer.from(image.data, 'base64'), mime: image.mimeType, tokensIn: u?.promptTokenCount, tokensOut: (u?.candidatesTokenCount ?? 0) + (u?.thoughtsTokenCount ?? 0), usd};
  },
};
