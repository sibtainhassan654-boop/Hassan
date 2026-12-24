// Fish Audio (cloud text-to-speech), official TypeScript SDK. The key is read from FISH_API_KEY only.
import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {FishAudioClient} from 'fish-audio';

/** Free tier of S3 Pro. Paid models are deliberately not selectable anywhere in this project. */
export const FISH_MODEL = 's3-pro-free';

export function fishClient(): FishAudioClient {
  const envFile = join(process.cwd(), '.env');
  if (existsSync(envFile)) process.loadEnvFile(envFile); // does not override variables that are already set
  if (!process.env.FISH_API_KEY) {
    throw new Error('FISH_API_KEY is not set. Copy .env.example to .env and put your key there (https://fish.audio/app/api-keys).');
  }
  return new FishAudioClient();
}

/** One line of speech as WAV bytes. A retry never falls back to a paid model. */
export async function fishSpeak(client: FishAudioClient, text: string, voiceId: string): Promise<Buffer> {
  const audio = await client.textToSpeech.convert({text, reference_id: voiceId, format: 'wav', sample_rate: 44100, latency: 'normal', language: 'en'}, FISH_MODEL);
  return Buffer.from(await new Response(audio).arrayBuffer());
}
