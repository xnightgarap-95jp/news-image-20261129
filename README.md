[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/xnightgarap-95jp/news-image-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/xnightgarap-95jp/news-image-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

# The World in One Day — Sunday 29 November 2026

A one-page newspaper front page summing up the world news of
**Sunday 29 November 2026**, drawn entirely by code. Entry for the
[make.fun bounty](https://make.fun/bounty/news-image-20261129).

## What happened that day

- **Spain:** the right wins — PP 132 seats, Vox 52, together 184,
  above the 176 majority. Sánchez concedes; Feijóo to be PM.
- **Davis Cup:** Italy beat Spain 2-1 in Bologna — a fourth
  straight title.
- **Qatar GP:** Kimi Antonelli wins by 31.5 seconds, Mercedes 1-2.
- **Plus 33 more dated stories** across 11 regions: Taiwan's final
  count, the Hormuz mine CLAIM, Victoria's election, the Kunar
  school blast, 162 drones over Kyiv, and more.

36 dated stories, 11 regions, every one verified from at least two
independent sources. See [NEWS.md](NEWS.md) for the sourcing.

## Run it

```sh
python3 main.py            # writes /output/entry.png
python3 main.py ./out      # writes ./out/entry.png
```

Python 3.13, standard library only — no network, no fonts, no
images. The program draws a 1024×1024 PNG with a hand-written 5×7
pixel font and primitive shapes. Every scene is clipped to its own
panel box. Run it twice and the output is byte-identical.

## Files

- `main.py` — the whole renderer
- `NEWS.md` — sourcing notes for every story
- `entry.png` — the rendered front page
