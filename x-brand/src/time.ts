export const TZ = 'Europe/Berlin';
const fmt = new Intl.DateTimeFormat('en-GB', {timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'});
function parts(d: Date) {
  const p = Object.fromEntries(fmt.formatToParts(d).map((x) => [x.type, x.value]));
  return {date: `${p.year}-${p.month}-${p.day}`, time: `${p.hour}:${p.minute}`};
}
export const berlinDate = (d: Date) => parts(d).date;
export const berlinTime = (d: Date) => parts(d).time;

/** "2026-12-27" + "07:40" in German time -> the exact moment, summer time included */
export function berlin(date: string, time: string): Date {
  const want = Date.parse(`${date}T${time}:00Z`);
  let guess = want;
  for (let i = 0; i < 3; i++) {
    const p = parts(new Date(guess));
    const diff = want - Date.parse(`${p.date}T${p.time}:00Z`);
    if (!diff) break;
    guess += diff;
  }
  return new Date(guess);
}
export function addDays(date: string, n: number): string {
  return new Date(Date.parse(`${date}T12:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
}
export const weekday = (date: string) => new Date(`${date}T12:00:00Z`).getUTCDay();
export const minutes = (t: string) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3));
export const clock = (m: number) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
