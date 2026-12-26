// Turns an idea into a detailed prompt. The looks differ on purpose, so that the account does not repeat one picture style.
export const STYLES: Record<string, {name: string; look: string}> = {
  tungsten: {name: 'Tungsten night', look: 'Cinematic still photograph look, 35mm film, one warm tungsten practical light against deep blue-green darkness, anamorphic wide composition, soft halation around the light, fine grain, large areas of shadow.'},
  overcast: {name: 'Quiet overcast', look: 'Restrained Northern European cinema look, flat overcast daylight, muted greens and greys with one saturated colour, static symmetrical composition, natural texture, shot on a 50mm lens.'},
  miniature: {name: 'Miniature set', look: 'Handmade miniature film set photographed with a macro lens, visible cardboard, paint and thread, shallow depth of field, practical lights inside the model, tactile and slightly imperfect.'},
  print: {name: 'Two-colour print', look: 'Editorial illustration as a two-colour risograph print, flat shapes, visible paper grain, slight misregistration, bold negative space, limited to deep navy and brick red on off-white paper.'},
  gouache: {name: 'Gouache poster', look: 'Mid-century travel poster painted in gouache, simplified shapes, confident brush edges, limited palette of four colours, strong diagonal composition, no lettering.'},
  noir: {name: 'Hard-light noir', look: 'Black and white film noir look, one hard key light, sharp geometric shadows, low camera angle, high contrast with rich mid-tones, silver gelatin grain.'},
  paper: {name: 'Cut paper', look: 'Layered cut-paper sculpture photographed from the front, real shadows between the layers, precise edges, side light, three colours plus white.'},
};
const RULES = 'Absolutely no text, letters, numbers, signs, logos, watermarks or interface elements anywhere. No recognisable real person, no celebrity, no politician, no famous film character, no scene copied from an existing film. One clear focal point that reads on a small phone screen. Leave the edges calm. Anatomy and perspective must be believable.';
export function buildPrompt(idea: string, style: string, o: {topic?: string; aspect?: string} = {}): string {
  const s = STYLES[style];
  if (!s) throw new Error(`unknown image style "${style}"`);
  // a political picture must never look like a photo of something that happened
  if (DRAWN_ONLY.includes(o.topic ?? '') && !ILLUSTRATED.includes(style)) throw new Error('Pictures about news and politics must be clearly drawn. Use the style print, paper or gouache.');
  return `${idea.trim().replace(/\s+/g, ' ')}\n\nVisual style: ${s.look}\nFormat: ${o.aspect ?? '16:9'}.\n${RULES}`;
}
/** topics where a picture must never look like a photo of a real event */
export const DRAWN_ONLY = ['politics', 'news', 'sport'];
export const ILLUSTRATED = ['print', 'paper', 'gouache'];
