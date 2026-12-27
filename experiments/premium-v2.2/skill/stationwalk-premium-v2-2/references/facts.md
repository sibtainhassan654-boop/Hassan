# Fact file

`destinations/<town>/facts.json`, written before the script. One entry per claim in voice, titles or summary: `claim`, `where` (line id, title or summary), `status`, `sources` (address and what it says), `checked` (date).

- `confirmed`: an official source (town, tourist office, museum, owner) or two independent ones.
- `single source`: one good source. Allowed, but word it carefully and tell the user.
- `estimate`: calculated or typical value. The film must say "about" or "estimate".
- `open`: not allowed in the film.

Check in this order: names, dates, "only / oldest / first" claims (most of them are wrong or need a limit), distances and minutes (from the route data, never by feeling), opening hours and prices (only with a date, better leave them out), access.
Legends are told as legends or left out. Example from Regensburg: "only bridge for 800 years" became "for nearly 800 years, the city's only bridge across the whole river", because small bridges over one arm existed.
`python engine/facts.py <facts.json> <timing.json> <edit.json>` stops if a number in the film has no entry.

**Entry** is always split: free in the open street, free to enter, open but no fee named, outside free and inside with a paid tour. Prices only with the year. Never count something as free because nobody mentions a ticket.
