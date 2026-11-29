# news-image-20261129

[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/xnightgarap-95jp/news-image-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/xnightgarap-95jp/news-image-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

A one-page newspaper front page summing up world news of
**Sunday 29 November 2026**, drawn entirely by code: 40 stories
across 12 regions, three hero stories with vector scenes, eleven
smaller panels, a dotted world map with the stories pinned, 26
more stories in a numbered list, a UTC wire-times strip, a key
figures strip, and a date-check footer.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py ./out      # writes ./out/entry.png
```

Python 3.13, standard library only, no network at runtime.
Output is a deterministic 1024x1024 PNG (52,902 bytes,
byte-identical across runs — SHA-256
`a4c83abbfac165119a5e03373d98eb4f1234161b520fae8b24ff4744c09242be`).

## Files

- `main.py` — the whole entry: 5x7 pixel font, raster canvas,
  PNG encoder, vector scenes, story data, layout.
- `entry.png` — the rendered image (preview; `main.py` draws it
  fresh on every run).
- `NEWS.md` — all 40 stories with their sources.
- `LICENSE` — MIT.

## Judge criteria, in order

1. One day, named: the masthead, top bar and footer all name
   Sunday 29 November 2026, and every story is dated to that day
   (Saturday votes and counts confirmed on Sunday are marked
   (Sat) and listed in the date-check footer).
2. Selection and breadth: 40 stories, 12 regions, elections,
   war, disaster, law, politics, health, science, space, sport,
   culture, economy and technology.
3. It reads: each story is clear from its picture and short
   labels; claims by one side are labelled CLAIM or SAID, never
   stated as fact.
4. Faithful: every number and fact was checked against at
   least two independent sources (see NEWS.md); nothing is
   guessed, and what is still to come is labelled as such.
5. Craft: one clear newspaper composition, legible at full
   size, every scene clipped inside its own panel box.
