// Problems go to the log, a Windows message, and (if set) the phone. Same approach as Stationwalk.
import {spawn} from 'node:child_process';
import {redact} from './config.ts';
import type {Db} from './db.ts';

export type Notify = (title: string, text: string) => Promise<void>;
export const notifier = (db: Db): Notify => async (title, text) => {
  const [t, b] = [redact(title), redact(text)];
  db.log('warning', `${t}: ${b}`);
  if (process.platform === 'win32') windowsMessage(t, b);
  const address = process.env.NOTIFY_WEBHOOK_URL?.trim();
  if (!address) return;
  try {
    const host = new URL(address).hostname;
    const key = /(^|\.)discord(app)?\.com$/.test(host) ? 'content' : host === 'hooks.slack.com' ? 'text' : null;
    const r = await fetch(address, {
      method: 'POST', signal: AbortSignal.timeout(15000),
      headers: key ? {'Content-Type': 'application/json'} : {Title: t.replace(/[^\x20-\x7e]/g, ''), 'Content-Type': 'text/plain; charset=utf-8'},
      body: key ? JSON.stringify({[key]: `${t}\n${b}`.slice(0, 1900)}) : b,
    });
    if (!r.ok) db.log('warning', `the phone message was refused (HTTP ${r.status})`);
  } catch { db.log('warning', 'the phone message could not be sent'); }
};

function windowsMessage(title: string, text: string) {
  // the texts travel as environment variables, so nothing in them can become a command
  const ps = `Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $n = New-Object System.Windows.Forms.NotifyIcon; $n.Icon = [System.Drawing.SystemIcons]::Information; $n.Visible = $true; $n.ShowBalloonTip(15000, $env:XB_TITLE, $env:XB_TEXT, 'Warning'); Start-Sleep 16; $n.Dispose()`;
  const p = spawn('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', ps], {detached: true, stdio: 'ignore', windowsHide: true, env: {...process.env, XB_TITLE: title.slice(0, 60), XB_TEXT: text.slice(0, 240)}});
  p.on('error', () => {});
  p.unref();
}
