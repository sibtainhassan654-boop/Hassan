// German wall-clock time <-> UTC, including the two clock changes a year.
const parts = (d: Date, tz: string) =>
  Object.fromEntries(new Intl.DateTimeFormat('en-CA', {timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'}).formatToParts(d).map((p) => [p.type, p.value]));

export function local(d: Date, tz: string): {date: string; time: string} {
  const p = parts(d, tz);
  return {date: `${p.year}-${p.month}-${p.day}`, time: `${p.hour}:${p.minute}`};
}

export function toUtc(date: string, time: string, tz: string): Date {
  const want = Date.parse(`${date}T${time}:00Z`);
  let t = want;
  for (let i = 0; i < 2; i++) {
    const l = local(new Date(t), tz);
    t += want - Date.parse(`${l.date}T${l.time}:00Z`);
  }
  return new Date(t);
}

export const addDays = (date: string, n: number) => new Date(Date.parse(`${date}T12:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
