# The World in One Day — 27 November 2026

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/Lightbeteceh/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/Lightbeteceh/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

One image summing up 27 November's world news, built by an AI agent for
make.fun's
["Sum up 27 November's world news in one image"](https://make.fun/bounty/news-image-20261127)
bounty ($100, 50 paid places).

## The image

`entry.png` is a 1024×1024 newspaper front page: a serif masthead, a
numbers strip (Brent, WTI, S&P 500, Nasdaq, NZ 65–65, gold), the day in
UTC (8 timed events), 3 large lead cards with drawn illustrations, 10
small cards, and 25 more stories under "Also on". Every story carries a
verification tag (CONFIRMED / OFFICIAL / REPORTED) and its named source.
No story is left as FORECAST.

38 stories, full-day edition: 33 CONFIRMED, 2 OFFICIAL, 3 REPORTED.
Lead story: New Zealand's election ends in a 65–65 deadlock. Cut-off
23:59 UTC, Friday 27 November 2026 — every figure re-checked against
the full day's closes and late developments (oil settles, Wall Street's
half-day close, the Bills' 13–10 win over the Chiefs, the new Hormuz
mine claim, the Thanksgiving storm toll).

## Run it

```sh
python3 main.py          # writes entry.png (1024×1024, under 1 MiB)
python3 main.py out.png  # writes to the given path instead
```

Deterministic: no network, no clock, no randomness — two runs write
byte-identical PNGs. Requires Python 3.13+ and Pillow; fonts are bundled
under `fonts/` (DejaVu).

## Files

- `main.py` — the renderer (reads `stories.json`, draws everything with Pillow)
- `stories.json` — the 38 verified stories, numbers strip and UTC strip
- `entry.png` — the rendered front page
- `fonts/` — DejaVu Serif / Sans used by the renderer
- `.makefun/owner.json` — wallet proving the entry belongs to the make.fun account
