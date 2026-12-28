/** Smooth curve through [time, ...values] without overshoot (monotone cubic); same method as in blender/kit.py. */
export function path(K: number[][]) {
  const T = K.map(k => k[0]), V = K.map(k => k.slice(1)), n = T.length, D = V[0].length, h = T.slice(1).map((t, i) => t - T[i]);
  const d = h.map((q, i) => V[i].map((v, k) => (V[i + 1][k] - v) / q)), m = V.map(v => v.map(() => 0));
  for (let i = 1; i < n - 1; i++) for (let k = 0; k < D; k++) if (d[i - 1][k] * d[i][k] > 0) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i][k] = (a + b) / (a / d[i - 1][k] + b / d[i][k]); }
  m[0] = d[0].map(x => x * 0.6); m[n - 1] = d[n - 2].map(x => x * 0.25);
  return (t0: number) => { const t = Math.min(T[n - 1], Math.max(T[0], t0)); let i = 0; while (i < n - 2 && t >= T[i + 1]) i++; const s = (t - T[i]) / h[i], a = s * s, b = a * s;
    return V[i].map((_, k) => (2 * b - 3 * a + 1) * V[i][k] + (b - 2 * a + s) * h[i] * m[i][k] + (3 * a - 2 * b) * V[i + 1][k] + (b - a) * h[i] * m[i + 1][k]); };
}
export const ease = (t: number, a: number, b: number) => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10); };
