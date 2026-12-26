# Social packages

One finished episode becomes three posts: Instagram Reels, TikTok and YouTube Shorts.
`npm run social` publishes nothing. Automatic publishing through Buffer is a separate program: see [AUTOMATION.md](AUTOMATION.md).

```bash
npm run generate -- --city "Görlitz" --hidden-gems --voiceover   # renders, then builds the packages
npm run social -- --episode bamberg                              # rebuild one package
npm run social -- --all --no-video                               # texts and covers of every finished video
```

| File | Purpose |
|---|---|
| `brand.json` | Name shown on covers and openers. Change it here only. |
| `calendar.json` | 90-day calendar (German time). Decides the order of the episodes, also for automatic publishing. Its dates and times only matter when you post by hand. `"published": true` = already online: never rendered or packaged again. |
| `copy/<episode>.json` | Hooks, titles, texts and questions of one episode |
| `../social-output/<episode>/` | Result: `instagram/`, `tiktok/`, `youtube/`, `CHECKLIST.md`, `ATTRIBUTION.md` |

Platform videos are not committed (about 60 MB each). They are rebuilt from `output/<episode>/<episode>.mp4`.

## Writing the copy for a new episode

The generator writes a draft with `"draft": true`. The package stays NOT READY until the draft is rewritten and that line is deleted. Rules:

1. Use only facts that are in `output/<episode>/research.json` with a source. Never add prices, dates or superlatives from memory.
2. `spokenHook` is read by the narrator and shown on screen in the next render. One sentence, one odd fact, digits for years. Name the town and Germany in it, so someone scrolling knows the place at once.
   `spokenOverview` is said while the whole route appears, `spokenCta` is the last line: a question only this town raises, or a hint at the next town in `calendar.json`.
   Name only stops that are on the route, and no numbers of stops or kilometres, because these can change.
3. Each platform gets its own hook, at most 13 words.
   Instagram: something worth sending to a friend. TikTok: something people want to answer. YouTube: town first, words people search for.
4. YouTube titles stay under 65 characters.
5. The pinned comment asks something only this town raises.
6. `photo` (per platform) is the stop the hook and cover headline talk about. It must show exactly that. `photos` are the stops that follow in the opener. Use `focus` when a tall crop cuts off the subject of a wide photo.
7. Do not reuse a hook from another file. The checks compare them.

## What the checks block

Automatic drafts, more than 5 Instagram hashtags, texts over the platform limits, the same text on two platforms,
a platform hook, spoken hook, overview line or ending that another episode already uses (also with only the town or a few words changed),
a video that was rendered with other lines than its copy file, numbers of stops or kilometres that do not match the route, facts without a source, incomplete photo credits, and GFDL-only photos.

## AI labels

The narrator is a realistic AI voice. Switch on the AI label on Instagram and TikTok for every episode.
For YouTube, read the AI question at upload. `post.md` in each folder repeats this.
