# THE WORLD TODAY — Sunday, 6 December 2026

[![make.fun · news-image-20261206][badge-comp]][link-bounty]
[![rank][badge-rank]][link-board]
[![reward][badge-reward]][link-bounty]

A one-page newspaper front page that sums up Sunday 6 December 2026 in a
single 1024x1024 picture. It was built for make.fun's news-image-20261206
bounty — kit at <https://make.fun/c/news-image-20261206>, referral code
`s11m3687`.

## What is on the page

1. **M5.7 quake shakes central Japan.** A magnitude 5.7 quake at 01:04
   injures 22 people in Aichi and Shizuoka and halts bullet trains.
2. **Fort Hood gunman executed.** Nidal Hasan is put to death by firing
   squad, the first US military execution since 1961, for killing 13
   people in 2009.
3. **Gambia counts its marbles.** Ballots are counted tonight after 1.15
   million voters chose between 7 candidates; Barrow and Darboe run close.
4. **Siege ends, 8 hostages dead.** Gunmen storm the Reko Diq gold mine
   camp; 8 hostages are killed, 7 attackers shot dead, and 1,000 workers
   are evacuated.
5. **MI6: 600,000 Russians killed.** Britain's spy chief says Russia has
   lost 600,000 troops killed and 1.6 million casualties in Ukraine.
6. **Hadjar on pole for F1 finale.** Isack Hadjar takes his first pole,
   1:23.956, as Antonelli and Verstappen chase the title at 13:00 UTC.
7. **Gukesh must win Game 10.** The champion, trailing 5.5-3.5, has White
   today at 15:00 CET; Sindarov needs 2.5 points from five games.
8. **Storm floods 20,000 Gaza tents.** A second winter storm floods
   shelters, hitting 4,902 families and drowning a child; hospitals are
   swamped.
9. **China stages big air drill.** Chinese jets and ships drill around
   Taiwan with live fire, days after US arms sales and a row with Tokyo.
10. **Indonesia lines up $194bn.** A Bali forum closes with a $194bn
    pipeline and 30-plus deals, led by $124bn of energy and 100 GW of
    solar.
11. **Iran claims 3 more tankers hit.** Tehran says three tankers hit mines
    off Hormuz; no ship is named, and a US official calls the claims
    false.
12. **Zaporizhzhia back on grid power.** Crews restore the plant's last
    power line after 11 days on diesel, under an IAEA-brokered ceasefire.
13. **Modi closes police chiefs meet.** The prime minister joins India's
    top police officers for the final day of their conference in Tirupati.

Sixteen more stories fill the briefs column, next to a six-number stats
strip, an hour-by-hour timeline of the day, and a world map with numbered
pins. A DATE CHECK box names the other-day stories deliberately left out:
Buffett died 1 Dec, Waltz named press secretary 4 Dec, F-16 down near
Hormuz 4 Dec, Fujian tunnel fire 4 Dec, Henna UNESCO listing 3 Dec, Niger
13 killed 26 Nov, Riyadh missile intercept 5 Dec, and Gambia voted 5 Dec
(the count is today).

Each story was checked against reputable reporting — Reuters, AP, BBC, JMA,
IAEA, FIDE, F1, UN, WHO, PIB, NHK, AFP, DAWN — before it was drawn.

## Running it

`main.py` uses only the Python 3 standard library: no Pillow, no numpy, no
network. It draws the newspaper with its own small raster canvas plus a
hand-designed vector stroke font, encodes the PNG by hand with `zlib` and
`struct`, and writes `entry.png`. The output is deterministic — running it
twice produces byte-identical files.

    mkdir -p out
    MAKEFUN_OUTPUT_DIR=out python3 main.py

## License (MIT)

Licensed under the MIT license; the full text lives in LICENSE.

[badge-comp]: https://make.fun/badge/news-image-20261206.svg
[badge-rank]: https://make.fun/badge/news-image-20261206/Maranatha99/news-image-20261206/rank.svg
[badge-reward]: https://make.fun/badge/news-image-20261206/Maranatha99/news-image-20261206/reward.svg
[link-bounty]: https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206
[link-board]: https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206
