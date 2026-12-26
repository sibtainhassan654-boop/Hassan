// The memory of the system: one JSON file, written in one step so a power cut never leaves half a file.
import {copyFileSync, existsSync, mkdirSync, openSync, closeSync, readFileSync, renameSync, rmSync, writeFileSync, writeSync} from 'node:fs';
import {join} from 'node:path';
import {redact} from './config';
import type {Event, State} from './types';

export const emptyState = (): State => ({version: 1, approvals: {}, channels: {}, posts: [], events: []});

export class Store {
  readonly dir: string;
  /** Approvals are kept in the project, so a new computer or a fresh cloud machine knows them */
  private readonly approvals: string;
  constructor(root = process.cwd()) {
    this.approvals = join(root, 'social', 'approvals.json');
    this.dir = join(root, '.automation');
    mkdirSync(this.dir, {recursive: true});
  }
  private get file() {
    return join(this.dir, 'state.json');
  }
  approve(what: 'test' | 'daily') {
    const a = this.load().approvals;
    a[what] ??= new Date().toISOString();
    writeFileSync(this.approvals, JSON.stringify(a, null, 1) + '\n');
  }
  load(): State {
    const approvals = existsSync(this.approvals) ? (JSON.parse(readFileSync(this.approvals, 'utf8')) as State['approvals']) : {};
    if (!existsSync(this.file)) return {...emptyState(), approvals};
    try {
      return {...(JSON.parse(readFileSync(this.file, 'utf8')) as State), approvals};
    } catch {
      // never start from an empty memory: that could publish everything twice
      throw new Error(`${this.file} cannot be read. Restore it from state.backup.json in the same folder.`);
    }
  }
  save(s: State) {
    s.events = s.events.slice(-500);
    const tmp = `${this.file}.${process.pid}.tmp`;
    writeFileSync(tmp, redact(JSON.stringify(s, null, 1)));
    if (existsSync(this.file)) copyFileSync(this.file, join(this.dir, 'state.backup.json'));
    renameSync(tmp, this.file);
  }
  /** The pause switch is a file of its own, so the dashboard can set it while a run is saving its state. */
  flag(name: 'paused'): boolean {
    return existsSync(join(this.dir, name));
  }
  setFlag(name: 'paused', on: boolean) {
    const f = join(this.dir, name);
    if (on) writeFileSync(f, new Date().toISOString());
    else rmSync(f, {force: true});
  }
  busy(): boolean {
    const f = join(this.dir, 'run.lock');
    return existsSync(f) && alive(Number(readFileSync(f, 'utf8')));
  }
  /** Only one run at a time. Returns the function that opens the lock again, or null when another run is active. */
  lock(): (() => void) | null {
    const f = join(this.dir, 'run.lock');
    for (let i = 0; i < 2; i++) {
      try {
        const fd = openSync(f, 'wx');
        writeSync(fd, String(process.pid));
        closeSync(fd);
        return () => rmSync(f, {force: true});
      } catch {
        const pid = Number(readFileSync(f, 'utf8'));
        if (pid && alive(pid)) return null;
        rmSync(f, {force: true}); // left over from a crash or a restart
      }
    }
    return null;
  }
}

const alive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return (e as NodeJS.ErrnoException).code === 'EPERM';
  }
};

export function addEvent(s: State, e: Omit<Event, 'at'>, now = new Date()): boolean {
  const day = now.toISOString().slice(0, 10);
  if (e.id && s.events.some((x) => x.id === e.id && x.at.startsWith(day))) return false;
  s.events.push({at: now.toISOString(), ...e, text: redact(e.text)});
  return true;
}
