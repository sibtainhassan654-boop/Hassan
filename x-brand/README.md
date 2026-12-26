# x-brand

A personal commentary account on X, made with care: researches, writes, fact-checks, draws, schedules through [Buffer](https://buffer.com), and learns from the results. It has nothing to do with Stationwalk: own folder, own database, own Buffer account. The Buffer client refuses every channel that is not an X account.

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

Seven posts (6 to 8): three texts, one graphic, one AI image, two for videos and visual analysis. Up to three threads a week. One full run in the morning, two short checks (`--light`).

1. **Results** come in from Buffer.
2. **Changed facts** are checked again.
3. **Studio:** researches events and videos and drafts commentary, see below.
4. **Writing:** Claude Code researches and writes what the week still lacks.
5. **Fact check:** a second, separate Claude tries to prove every claim wrong, inside the graphics too. Whatever it does not confirm stays out of the calendar.
6. **Calendar:** each day gets its mix of kinds and topics, German time, a few minutes earlier or later each day.
7. **Pictures** are made. An AI image is looked at by Claude before it may be used.
8. **Buffer** is filled up to the limit of the plan.
9. **Conversations:** at least 10 comment drafts for other people's posts, posts worth a like, and answers to people who wrote to you. All of it waits for your click.
10. **Reports** every week and month, from measured numbers only.

## What always needs you

- Publishing at all: `approve`, once.
- Every post about politics, every commentary on an event or video, and every quote post. Without your click they never leave the review list.
- Every post whose facts were not confirmed. "I checked the facts myself" is a separate button and is written to the log.
- Every reply. Answers to people who wrote to you go through Buffer after your click. For other people's posts X opens with the text filled in.

Not built, on purpose: automatic likes, follows, direct messages, replies.

## Commentary and Video Discovery Studio

The account does not report news. Events and videos are material, the product is a thought.

**Research:** 22 public feeds of publishers in four languages (`news-feeds.json`), 16 official YouTube channels through YouTube's public feeds (`video-channels.json`), a web search for videos on X, YouTube and TikTok, and archives with free footage. Titles, dates and owners come from the platforms, not from a model. The program counts how many different publishers report an event.

**Commentary:** each one comes in up to three versions with different positions, for example sceptical, hopeful, open question. All of them pass the fact check, and facts are listed apart from guesses. You take the one that is really yours, change it, approve it. Nothing goes out before that. Without a choice it expires (events 2 days, linked videos 3, free footage 14).

**Rights** are settled before anything is downloaded:

| Source | What happens |
|---|---|
| Wikimedia Commons with CC0, public domain, CC BY or CC BY-SA | may be downloaded and edited, with credit in the picture |
| YouTube, also with a Creative Commons licence | link only, because YouTube does not allow downloads |
| X | quote of the original post |
| TikTok, Reddit | link only, title and author confirmed by the platform |
| Instagram | link only. Instagram confirms nothing, so you describe the video yourself |

**Viral posts:** every run looks for X posts with a video that people share now (comedy, film, politics, conflict, accidents without serious harm, sport). X confirms author and date. They become quote reposts with one of three short captions: the video plays under the caption, the maker keeps the credit. Clips from other websites are never downloaded and uploaded: that breaks copyright and can cost the account.

For linked videos, Claude has **not** seen the pictures. It uses the title, the description and what reliable pages write, and says nothing about pictures that no source describes. Free footage is really looked at: 18 to 36 frames, then a clip of at most 75 seconds with your notes, optional rings on the picture, the original sound, real captions if the source has them, and visible credit. Watermarks are never removed.

**Approve and publish next** puts a commentary out within minutes. The least important evergreen post gives up its place and returns later.

Not possible: understanding speech without captions, live scores, automatic search inside Instagram, TikTok and Reddit (their official interfaces need an application). Windows runs the studio at 09:35, 11:35, 17:05 and 19:35, and with every normal run.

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
