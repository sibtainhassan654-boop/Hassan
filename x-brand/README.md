# x-brand

Plans, writes, checks and schedules posts for one personal X account, through [Buffer](https://buffer.com). It has nothing to do with Stationwalk: own folder, own database, own schedule. The Buffer client refuses every channel that is not an X account.

**This GitHub repository is public.** Drafts, strategy, results and the database are in `data/`, keys are in `.env`. Both stay on your computer.

## Setup on Windows

1. Install [Node.js 22](https://nodejs.org) (22.18 or newer) and [Claude Code](https://claude.com/claude-code). Start `claude` once and sign in.
2. In PowerShell: `cd x-brand`, then `npm ci`
3. `copy .env.example .env`, open `.env`, put the key of the separate Buffer account for X behind `BUFFER_API_KEY=` (not the Stationwalk key)
4. Take over the prepared week: `npm run xb -- import C:\path\to\start.xbrand.json`
5. `npm run xb -- channels` must show your X account
6. `npm run xb -- run --dry-run` shows what would be sent and sends nothing
7. `npm run xb -- approve`: from now on posts go out
8. `powershell -ExecutionPolicy Bypass -File deploy\windows\install-task.ps1`: runs by itself every day

## Every day

`npm run xb -- dashboard` opens http://localhost:4850. There you approve replies, edit posts, pause, or press the emergency stop. `npm run xb` alone lists all commands.

## What one run does

1. Reads from Buffer what was published, what failed, and the results.
2. Lets Claude Code research and write what is missing for seven days. A second, separate Claude run tries to prove every fact wrong. Only confirmed posts go into the calendar, the rest waits under "Needs your look".
3. Checks each text: length, copies of earlier posts, worn-out phrases, invented personal experiences, missing sources.
4. Gives each post a time (German time, a few minutes earlier or later each day) and fills Buffer up to the limit of your plan.
5. Collects comments and mentions, and drafts answers for you to decide.
6. Makes weekly and monthly reports from measured numbers.

A short run (`--light`, twice a day) does the same without writing new posts.

## Limits you should know

| | |
|---|---|
| Buffer free plan | 3 channels, 10 waiting posts and 1 waiting thread per channel. With 6 posts a day, that is a bit more than one and a half days. The other days wait in the local calendar and need a run. A paid plan holds the full seven days. |
| Buffer requests | The free plan allows 1,000 in 30 days for one channel, so about 33 a day. One full run and two short checks need roughly 25 a day. |
| Followers | Buffer does not give this number. Enter it by hand, or set `X_BEARER_TOKEN`. |
| Finding posts to answer | Needs the paid X API (`X_BEARER_TOKEN`, reading only). Without it you paste posts into the dashboard. |
| Answering other people | Never automatic. "Approve" opens X with the text filled in, you press Reply. |
| Answering your own comments | Goes through Buffer, only after your click. |
| Likes, follows, direct messages | Not built, on purpose. |

## What it learns

A post counts 48 hours after publishing. Posting times change only when every starting time has 8 results. Experiments need at least 10 posts per variant and a clear difference.

## Your own facts

Write a few true sentences about yourself into `data/profile.md` (studies, city, projects, whatever may be public). Only then may posts say "I". Without this file, no personal experience is ever written.

## Moving to a server

1. Copy the project to `/opt/x-brand` for a user `xbrand`, run `npm ci`, install Claude Code and sign in, create `.env` (`chmod 600 .env`).
2. On the laptop: `install-task.ps1 -Remove`, then `npm run xb -- export move.xbrand.json`. On the server: `npm run xb -- import move.xbrand.json`. Only one computer may run it.
3. `sudo cp deploy/linux/* /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now x-brand.timer x-brand-dashboard`
4. Dashboard: `ssh -L 4850:localhost:4850 xbrand@your-server`, then http://localhost:4850

## Tests

`npm test` and `npm run check`. They use a fake Buffer and send nothing.
