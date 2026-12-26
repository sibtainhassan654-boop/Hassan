// Tells a person about a problem: always in the log, as a Windows message, and optionally on the phone.
import {spawn} from 'node:child_process';
import {appendFileSync} from 'node:fs';
import {join} from 'node:path';
import {redact} from './config';

export type Notify = (title: string, text: string) => Promise<void>;

export const notifier = (dir: string): Notify => async (title, text) => {
  const [t, b] = [redact(title), redact(text)];
  appendFileSync(join(dir, 'automation.log'), `${new Date().toISOString()} NOTIFY ${t}: ${b}\n`);
  if (process.platform === 'win32') windowsMessage(t, b);
  const url = process.env.NOTIFY_WEBHOOK_URL;
  if (!url) return;
  const discord = /discord(app)?\.com$/.test(new URL(url).hostname);
  const slack = new URL(url).hostname === 'hooks.slack.com';
  const json = discord || slack;
  // ntfy and most other services take the plain text as the body
  await fetch(url, {
    method: 'POST',
    headers: json ? {'Content-Type': 'application/json'} : {Title: t.replace(/[^\x20-\x7e]/g, ''), 'Content-Type': 'text/plain; charset=utf-8'},
    body: json ? JSON.stringify({[discord ? 'content' : 'text']: `${t}\n${b}`.slice(0, 1900)}) : b,
    signal: AbortSignal.timeout(15000),
  }).catch(() => appendFileSync(join(dir, 'automation.log'), `${new Date().toISOString()} the phone message could not be sent\n`));
};

function windowsMessage(title: string, text: string) {
  // the texts travel as environment variables, so nothing in them can become a command
  const ps = `Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $n = New-Object System.Windows.Forms.NotifyIcon; $n.Icon = [System.Drawing.SystemIcons]::Information; $n.Visible = $true; $n.ShowBalloonTip(15000, $env:SW_TITLE, $env:SW_TEXT, 'Warning'); Start-Sleep 16; $n.Dispose()`;
  const p = spawn('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', ps], {detached: true, stdio: 'ignore', windowsHide: true, env: {...process.env, SW_TITLE: title.slice(0, 60), SW_TEXT: text.slice(0, 240)}});
  p.on('error', () => {});
  p.unref();
}
