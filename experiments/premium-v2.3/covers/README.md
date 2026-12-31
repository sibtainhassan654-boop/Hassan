# Covers in use: `final/` (made by the owner, 31 December 2026)

Every Instagram and TikTok post gets the cover of its town from `final/<slug>.jpg`. YouTube Shorts cannot take one through Buffer.
A post that already waits: `npx tsx engine/cover.mts <slug> <hashtag> <instagram|tiktok> <film.mp4> --send` (same film, text and time).

---

# Earlier template (not in use): `series/`

One design for every town. **Only the name, the photo and the two numbers change.**

| Part | Fixed value |
|---|---|
| Name | Playfair Display 700, 172 px, warm white, always at the same height |
| Second line | "in one day", italic, gold |
| Route line | gold, 8 dots, the first one white (the station) |
| Label | "7 stops · 52 min on foot", numbers from the episode file |
| Colours | navy #0b1322, gold #f4c15d, white #f5f1e8 |
| Photo | the best known sight of the town, by day if possible, sky fades into navy |

New town: one line in `towns.json`, then `node engine/cover.mjs <photo root> covers/series <slug>`.
The script stops when a name is too wide or a photo does not fill the picture. Change the design only when the owner asks for it.
