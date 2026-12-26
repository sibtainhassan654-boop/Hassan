# x-brand

A small digital magazine for one personal X account: researches, writes, fact-checks, draws, schedules through [Buffer](https://buffer.com), and learns from the results. It has nothing to do with Stationwalk: own folder, own database, own Buffer account. The Buffer client refuses every channel that is not an X account.

**This GitHub repository is public.** Drafts, pictures, strategy, results and the database are in `data/`, keys are in `.env`. Both stay on your computer.

## Setup on Windows

1. Install [Node.js 22](https://nodejs.org) (22.18 or newer) and [Claude Code](https://claude.com/claude-code). Start `claude` once and sign in. Edge or Chrome must be installed (Windows has Edge).
2. In PowerShell: `cd x-brand`, then `npm ci`
3. `copy .env.example .env`, open `.env`, put in the key of the separate Buffer account for X (not the Stationwalk key) and the Gemini key
4. Take over the prepared posts: `npm run xb -- import C:\path\to\start.xbrand.json`
5. `npm run xb -- channels` must show your X account, `npm run xb -- images` must say that the image model is offered to your key
6. `npm run xb -- pictures --free` draws the graphics on this computer
7. `npm run xb -- run --dry-run` shows what would be sent and sends nothing
8. `npm run xb -- approve`: from now on posts go out
9. `powershell -ExecutionPolicy Bypass -File deploy\windows\install-task.ps1`: runs by itself every day

`npm run xb -- dashboard` opens http://localhost:4850. `npm run xb` alone lists all commands.

## A day

Seven posts (6 to 8): three texts, two graphics, one AI image, one visual analysis (palette, camera drawing, photo or animation). Up to three threads a week. One full run in the morning, two short checks (`--light`).

1. **Results** come in from Buffer.
2. **Changed facts** are checked again.
3. **News desk:** reads the feeds, see below.
4. **Writing:** Claude Code researches and writes what the week still lacks.
5. **Fact check:** a second, separate Claude tries to prove every claim wrong, inside the graphics too. Whatever it does not confirm stays out of the calendar.
6. **Calendar:** each day gets its mix of kinds and topics, German time, a few minutes earlier or later each day.
7. **Pictures** are made. An AI image is looked at by Claude before it may be used.
8. **Buffer** is filled up to the limit of the plan.
9. **Conversations:** at least 10 comment drafts for other people's posts, posts worth a like, and answers to people who wrote to you. All of it waits for your click.
10. **Reports** every week and month, from measured numbers only.

## What always needs you

- Publishing at all: `approve`, once.
- Every post about politics, every news post and every quote post. Without your click they never leave the review list.
- Every post whose facts were not confirmed. "I checked the facts myself" is a separate button and is written to the log.
- Every reply. Answers to people who wrote to you go through Buffer after your click. For other people's posts X opens with the text filled in.

Not built, on purpose: automatic likes, follows, direct messages, replies.

## News desk

- Reads 22 public feeds of publishers in English, German, French and Urdu (`news-feeds.json`): news, politics, sport, film, technology. Titles, links and times come from the feeds, not from a model.
- Claude groups headlines about the same event, translates them into English, looks for a second independent publisher and suggests an angle and a format.
- **Status** is counted by the program: "Reported by 3 publishers" means three different ones. BBC and BBC Urdu are one. Allegations are marked as such.
- At most two news posts per run and five a day are drafted. Each goes through the separate fact check. If it fails, the writer may correct it once. If it fails again, it stays blocked.
- News needs your approval, in every category. A check older than six hours is repeated first. After one day (two for film, technology and viral subjects) a news post expires.
- **Approve and publish next** puts an approved news post out within minutes. The least important evergreen post gives up its place and returns to the calendar later. The number of posts in Buffer stays the same.
- **Videos** (trailers, highlights, news clips) are never downloaded. YouTube or X itself confirms title and owner, then the post links or quotes the original. X posts older than the news are marked.
- **Own films:** animated explainers, and slow camera moves over freely licensed photos with printed credit.
- No AI pictures for conflicts. For news, politics and sport they must be drawn and carry a visible note.
- Not built: downloading third-party clips, even free ones. Live scores.

Windows runs the news desk at 09:35, 11:35, 17:05 and 19:35, and with every normal run.

## Pictures

| Kind | Cost | Made with |
|---|---|---|
| Graphics: big number, list, idea, poster, comparison, timeline, bars, palette, camera drawings | free | HTML and CSS, photographed by Edge or Chrome |
| Animations, 15 to 25 seconds, silent | free | [Remotion](https://www.remotion.dev) (free for individuals), contains its own ffmpeg |
| Photos | free | Wikimedia Commons, only CC0, public domain, CC BY and CC BY-SA. The credit is printed on the picture |
| AI images | about $0.05 | Google Gemini, seven looks |

AI images are marked as AI-generated for X through Buffer, and their description starts with "AI-generated". The original file is not changed, so Google's own marks stay in it. AI images on political posts must be drawn, never photo-like, and carry a visible note.

**Another image service later:** write a file like `src/images/gemini.ts`, add it to `src/images/provider.ts` and its price to `src/images/budget.ts`.

## Money

- Limits in `settings.json` or under Settings: 2 paid images a day, €0.15 a day, €2 a month, €4.50 in total. Raise the total after you add credit.
- Each request is written down before it is sent. If the answer gets lost, the full estimate stays booked. Nothing is repeated automatically.
- You get a message at 50, 80 and 100%. After that, free graphics are used.
- Models without a known price are refused.
- **These are estimates**, counting $1 as €1. Only [Google AI Studio](https://aistudio.google.com) shows your real balance. The program cannot read it, and Google's own numbers can lag by about ten minutes.
- The program cannot buy credit. Keep automatic top-up switched off in Google's billing page.

## Limits you should know

| | |
|---|---|
| Buffer free plan | 10 waiting posts and 1 waiting thread. That is a bit less than one and a half days. The rest of the week waits on this computer and needs a run. |
| Buffer requests | 1,000 in 30 days. Three runs a day need roughly 800. |
| Followers | Buffer does not give this number. Enter it by hand, or set `X_BEARER_TOKEN`. |
| Finding posts to answer | Claude searches the web for links, then X's official embed service confirms text, author and date of each post. Posts are up to 10 days old. The paid X API (`X_BEARER_TOKEN`, reading only) finds newer ones. |
| Fact check | Careful, but not infallible. It can only use pages it can reach. |
| Political allowance | `approvalTopics` in `settings.json`. Leave politics in it. |

## Settings: `settings.json`

`topics` (shares), `news` (countries, age, number of drafts), `dailyMix` (kinds a day), `slots` (posting times), `threadsPerWeek`, `images` (model and budgets), `video.enabled`, `approvalTopics`, `engagement`. Changes from the dashboard are kept in `data/settings.local.json` and win.

Posting times change only when every starting time has 8 results. Experiments need at least 10 posts per variant and a clear difference.

## Your own facts

Dashboard, Settings, "About you": write a few true sentences. Only then may posts and comments say "I". Your changes to comment drafts teach the system how you write.

## Backup and moving

- `npm run xb -- backup` copies the database into `data/backups`. Before every upgrade of its structure this happens by itself.
- `export` and `import` move everything, finished AI images too. Run `pictures --free` afterwards to draw the graphics again.

**To a server:** copy the project to `/opt/x-brand` for a user `xbrand`, `npm ci`, install Claude Code and Chrome or Chromium, create `.env` (`chmod 600 .env`). On the laptop run `install-task.ps1 -Remove`. Only one computer may run it. Then `sudo cp deploy/linux/* /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now x-brand.timer x-brand-news.timer x-brand-dashboard`. Dashboard: `ssh -L 4850:localhost:4850 xbrand@your-server`.

## Tests

`npm test` and `npm run check`. They use a fake Buffer and a fake image service, send nothing and cost nothing.
