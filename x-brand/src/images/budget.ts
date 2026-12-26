// Guards the prepaid credit. Every paid request is written down BEFORE it is sent, with a careful (too high) estimate.
// These are our own estimates. Only Google AI Studio shows the real balance, and it can lag about ten minutes behind.
import type {Settings} from '../config.ts';
import type {Db} from '../db.ts';
import {berlinDate} from '../time.ts';

export interface Price {inputPerM: number; textPerM: number; imagePerM: number; imageTokens: number; /** booked before the request, covers thinking tokens too */ reserve: number; checked: string}
/** US dollars, from Google's price page. Models without a known price are refused.
    First real pictures: about 1,550 output tokens instead of 1,120, so about $0.048 with the Lite model. */
export const PRICES: Record<string, Price> = {
  'gemini-3.1-flash-lite-image': {inputPerM: 0.25, textPerM: 1.5, imagePerM: 30, imageTokens: 1120, reserve: 0.07, checked: '2026-12-26'},
  'gemini-2.5-flash-image': {inputPerM: 0.3, textPerM: 2.5, imagePerM: 30, imageTokens: 1290, reserve: 0.08, checked: '2026-12-26'},
  'gemini-3.1-flash-image': {inputPerM: 0.5, textPerM: 3, imagePerM: 60, imageTokens: 1120, reserve: 0.1, checked: '2026-12-26'},
};
// 1 dollar is counted as 1 euro. The euro has been worth more, so this errs on the safe side and covers small extras.
export const EUR_PER_USD = 1;

export interface Budget {today: number; requestsToday: number; month: number; total: number; left: number; blocked: string | null}
export function budget(db: Db, s: Settings, reserveUsd = PRICES[s.images.model]?.reserve ?? 0, now = new Date()): Budget {
  const day = berlinDate(now);
  const sum = (where: string, ...a: string[]) => ((db.sql.prepare(`SELECT COALESCE(sum(estUsd), 0) x FROM spend WHERE ${where}`).get(...a) as {x: number}).x) * EUR_PER_USD;
  const requestsToday = (db.sql.prepare("SELECT count(*) n FROM spend WHERE day = ? AND status <> 'refused'").get(day) as {n: number}).n;
  const [today, month, total] = [sum('day = ?', day), sum('substr(day, 1, 7) = ?', day.slice(0, 7)), sum('1')];
  const next = reserveUsd * EUR_PER_USD, i = s.images, over = (used: number, max: number) => used + next > max + 1e-9;
  const blocked = !PRICES[i.model] ? `the price of ${i.model} is not known, so it is not used`
    : requestsToday >= i.perDay ? `the limit of ${i.perDay} paid images a day is reached`
    : over(today, i.dayBudget) ? 'the daily budget is used up' : over(month, i.monthBudget) ? 'the monthly budget is used up' : over(total, i.totalBudget) ? 'the total budget is used up' : null;
  return {today, requestsToday, month, total, left: Math.max(0, i.totalBudget - total), blocked};
}

/** Books a request. Throws when any limit would be passed. Checking and booking are one step, so two programs cannot both take the last slot. */
export function book(db: Db, s: Settings, purpose: string, postId: number | null, now = new Date()): number {
  return db.tx(() => {
    const b = budget(db, s, undefined, now);
    if (b.blocked) throw new BudgetError(b.blocked);
    const day = berlinDate(now);
    return Number(db.sql.prepare("INSERT INTO spend (at, day, provider, model, postId, purpose, status, estUsd) VALUES (?, ?, ?, ?, ?, ?, 'open', ?)").run(now.toISOString(), day, s.images.provider, s.images.model, postId, purpose.slice(0, 200), PRICES[s.images.model].reserve).lastInsertRowid);
  });
}
export class BudgetError extends Error {}
/** ok = image received; failed = perhaps charged, the full estimate stays; refused = rejected before any work, costs nothing */
export function settle(db: Db, id: number, r: {status: 'ok' | 'failed' | 'refused'; tokensIn?: number; tokensOut?: number; usd?: number; error?: string}) {
  db.sql.prepare('UPDATE spend SET status = ?, tokensIn = ?, tokensOut = ?, error = ?, estUsd = CASE WHEN ? = \'refused\' THEN 0 WHEN ? IS NOT NULL THEN ? ELSE estUsd END WHERE id = ?')
    .run(r.status, r.tokensIn ?? null, r.tokensOut ?? null, r.error?.slice(0, 300) ?? null, r.status, r.usd ?? null, r.usd ?? null, id);
}
/** 50, 80 or 100 when that share of the total or monthly budget has just been passed */
export function budgetAlert(db: Db, s: Settings): string | null {
  const b = budget(db, s);
  const month = berlinDate(new Date()).slice(0, 7);
  for (const [name, used, max, key] of [['total', b.total, s.images.totalBudget, 'total'], ['monthly', b.month, s.images.monthBudget, month]] as const) {
    if (max <= 0) continue;
    const share = (used / max) * 100, step = share >= 97 ? 100 : share >= 80 ? 80 : share >= 50 ? 50 : 0;
    if (step && Number(db.get(`alert:${key}`) ?? 0) < step) { db.set(`alert:${key}`, String(step)); return `About ${Math.round(share)}% of the ${name} image budget is used (estimate: €${used.toFixed(2)} of €${max.toFixed(2)}).${step === 100 ? ' Free graphics are used from now on.' : ''}`; }
  }
  return null;
}
