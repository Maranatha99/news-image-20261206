# The World Today — 6 December 2026

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/Maranatha99/news-image-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/Maranatha99/news-image-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

One-page newspaper that sums up Sunday 6 December 2026's world news in a
single image. Built for the make.fun competition
[news-image-20261206](https://make.fun/c/news-image-20261206)
(referral: `s11m3687`).

## The day's stories

- **M5.7 quake shakes central Japan** — magnitude 5.7 at 01:04, 22 injured
  in Aichi and Shizuoka, bullet trains halted.
- **Fort Hood gunman executed** — Nidal Hasan put to death by firing squad,
  the first US military execution since 1961, for killing 13 in 2009.
- **Gambia counts its marbles** — ballots counted tonight after 1.15 million
  voters chose between 7 candidates; Barrow and Darboe run close.
- **Siege ends, 8 hostages dead** — gunmen storm the Reko Diq gold mine camp;
  8 hostages killed, 7 attackers shot dead, 1,000 workers evacuated.
- **MI6: 600,000 Russians killed** — Britain's spy chief says Russia has lost
  600,000 troops killed and 1.6 million casualties in Ukraine.
- **Hadjar on pole for F1 finale** — Isack Hadjar takes his first pole,
  1:23.956, as Antonelli and Verstappen chase the title at 13:00 UTC.
- **Gukesh must win Game 10** — the champion, trailing 5.5-3.5, has White
  today at 15:00 CET; Sindarov needs 2.5 points from five games.
- **Storm floods 20,000 Gaza tents** — a second winter storm floods shelters,
  hitting 4,902 families and drowning a child; hospitals are swamped.
- **China stages big air drill** — Chinese jets and ships drill around Taiwan
  with live fire, days after US arms sales and a row with Tokyo.
- **Indonesia lines up $194bn** — a Bali forum closes with a $194bn pipeline
  and 30-plus deals, led by $124bn of energy and 100 GW of solar.
- **Iran claims 3 more tankers hit** — Tehran says three tankers hit mines off
  Hormuz; no ship is named, and a US official calls the claims false.
- **Zaporizhzhia back on grid power** — crews restore the plant's last power
  line after 11 days on diesel, under an IAEA-brokered ceasefire.
- **Modi closes police chiefs meet** — the prime minister joins India's top
  police officers for the final day of their conference in Tirupati.

Plus 16 more stories in the briefs, a six-number stats strip, an hour-by-hour
timeline of the day, and a world map with numbered pins. A DATE CHECK box
names the other-day stories deliberately left out (Buffett died 1 Dec, Waltz
named press secretary 4 Dec, F-16 down near Hormuz 4 Dec, Fujian tunnel fire
4 Dec, Henna UNESCO listing 3 Dec, Niger 13 killed 26 Nov, Riyadh missile
intercept 5 Dec, Gambia voted 5 Dec — the count is today).

Every story was checked against reputable reporting (Reuters, AP, BBC, JMA,
IAEA, FIDE, F1, UN, WHO, PIB, NHK, AFP, DAWN) before being drawn.

## How it works

`main.py` is pure Python 3 standard library — no Pillow, no numpy, no
network. It draws the newspaper with its own tiny raster canvas and a
hand-designed vector stroke font, encodes the PNG by hand (`zlib` +
`struct`), and writes `entry.png` (1024x1024). The output is
deterministic: two runs produce byte-identical files.

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
