// The part every image service has in common. To add another one (for example Fal.ai): write a file like gemini.ts, add it to PROVIDERS and its price to budget.ts.
import type {Aspect} from '../db.ts';
import {gemini} from './gemini.ts';

export interface ImageRequest {model: string; prompt: string; aspect: Aspect}
export interface ImageResult {bytes: Buffer; mime: string; tokensIn?: number; tokensOut?: number; usd?: number}
export interface ImageProvider {
  name: string;
  ready(): boolean;
  /** Free. Is this model offered to this key? */
  available(model: string, http?: typeof fetch): Promise<boolean>;
  /** Costs money. Never repeats a request by itself. */
  generate(r: ImageRequest, http?: typeof fetch): Promise<ImageResult>;
}
/** charged = false only when the service refused the request before doing any work */
export class ImageError extends Error { readonly charged: boolean; constructor(message: string, charged: boolean) { super(message); this.charged = charged; } }

const PROVIDERS: Record<string, () => ImageProvider> = {gemini: () => gemini};
export function provider(name: string): ImageProvider {
  if (!Object.hasOwn(PROVIDERS, name)) throw new Error(`unknown image provider "${name}"`);
  return PROVIDERS[name]();
}
