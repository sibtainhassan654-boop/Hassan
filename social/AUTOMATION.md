# Automatic publishing

One new episode a day on Instagram, TikTok and YouTube, through [Buffer](https://buffer.com).
The program keeps the next seven days in the Buffer queue. Buffer publishes by itself, no phone reminder.

## Where it runs

Every day at 05:33 German time a Claude scheduled task starts a fresh cloud machine and runs `deploy/cloud/daily.sh`. No laptop is needed.
The machine has no memory of its own. It reads from Buffer what is already there, and from `approvals.json` what is allowed.

**To stop everything:** pause the queue of the channels in the Buffer app, or switch off the scheduled task. While a queue is paused, nothing is added to it.
**Use only one of these places at a time:** the cloud task, the laptop, or a server.

## Setup on a Windows laptop (only if you do not use the cloud task)

1. Install [Node.js 22](https://nodejs.org) and ffmpeg (`winget install Gyan.FFmpeg`), then open the project folder in PowerShell.
2. `git pull`, then `npm install`
3. `copy .env.example .env`, open `.env` and put the Buffer key after `BUFFER_API_KEY=`.
   The key needs every permission, `assets:read` and `assets:write` too. `.env` never goes to GitHub.
4. `npm run auto -- channels` must show three connected accounts.
5. `npm run auto -- run --dry-run` shows what would be sent. It sends nothing.
6. `npm run auto -- approve test`, then `npm run auto -- run`: one public post per platform, at its next posting time.
7. When all three are online: `npm run auto -- run`, then `npm run auto -- approve daily`
8. `powershell -ExecutionPolicy Bypass -File deploy\windows\install-task.ps1` starts it every day.

Without step 6 nothing is ever sent. Without step 7 it stops after the test posts.

## Commands

| `npm run auto -- …` | What it does |
|---|---|
| `run` | One full run. The daily task calls this |
| `run --dry-run` | Shows everything, changes and sends nothing |
| `dashboard` | Control page at http://localhost:4848 |
| `status` | Short list of all posts |
| `pause` / `resume` | Pause also takes the waiting posts back from Buffer |
| `retry bremen:tiktok` | Gives a failed post a new day |
| `self-test` | Uploads a video, makes private drafts, deletes them |
| `notify-test` | Sends you a test message |
| `channels` | Shows the connected accounts |

## What one run does

1. Checks the three accounts and reads from Buffer what was published, what failed, and the results.
2. Recognises episodes you posted by hand, and never posts them again.
3. Fills every free day of the coming week, in the order of `calendar.json`, separately for each platform.
4. For each new post: content checks, platform video, technical check (format, size, length, sound, damage), upload, schedule.
5. Tells you about problems: a Windows message, the dashboard, `.automation/automation.log`, and your phone when `NOTIFY_WEBHOOK_URL` is set.

Failed uploads are tried up to five times, with longer and longer waits. If the answer to a post gets lost, the next run looks in Buffer first, so it is not posted twice.

## Settings: `automation.json`

- `times`: posting times per platform (German time). Each gets the same number of posts until every one has four posts with results after 72 hours. Then the best one is used, and every fifth post tries another.
- `queueDays`: how far ahead Buffer is filled. Buffer's free plan holds 10 posts per channel.
- `producer.enabled`: `true` = make the next episode of `calendar.json` when fewer than `targetStockDays` finished videos are left. A render takes more than an hour.
- `producer.writer`: `manual` = the program researches the town and writes a draft, you finish its texts. `claude` = Claude Code on this computer writes them (it uses your Claude plan), the checks decide if they are good enough.

New towns come from `calendar.json`: add an entry there and the producer researches it. A new town has no hand-made corrections in `cities/`, so look at its video before it is due.

## Moving to a server

The program runs the same way on Linux. Only one computer may run it at a time.

1. Copy the project to `/opt/stationwalk` for a user `stationwalk`, run `npm ci`, install ffmpeg, and create `.env` (`chmod 600 .env`).
2. On the laptop: `install-task.ps1 -Remove`. Copy the folder `.automation` to the server.
3. `cp deploy/linux/* /etc/systemd/system/ && systemctl daemon-reload && systemctl enable --now stationwalk.timer stationwalk-dashboard`
4. Dashboard: `ssh -L 4848:localhost:4848 stationwalk@your-server`, then open http://localhost:4848. It is not reachable from the internet.

Publishing needs little power. Making new videos needs 4 CPU cores and 16 GB of memory.
