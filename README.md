# Undervisited Radar — rank the next Roblox breakout

Entry for make.fun's **Undervisited Radar** bounty ($500, top 15 paid).
The program reads one snapshot of Roblox games from `/input/<id>.in` and
writes a ranked list of at most 10 game ids to `/output/<id>.out`: the
games under 25,000 total visits it expects to pass 100,000 visits within
the 30 days after the snapshot, likeliest first.

## How it works

For each eligible game (`visits < 25000`) it computes three features from
the 14 daily visit counts:

- **Robust level** — median of the last 7 daily visits. A median resists
  one-day spikes better than a mean or a last-day count.
- **Growth** — slope of `log(daily visits)` against day index, using only
  positive days (at least 5 required, else 0). Steady exponential growers
  score high; flat games score ~0.
- **Spike penalty** — `max(daily) / mean(last 3 daily)`. Games whose
  traffic is one fading spike are traps, so the score subtracts
  `log(spike)`.

Score = `log(median7 + 1) + 6 * growth - 1.0 * log(spike)`.

**Week-kind gate.** The kind of week shows in the data: in a viral week
the whole platform drifts up, in a no-breakout week it drifts down. The
program measures platform drift from established games
(`visits >= 25000`): `sum(last 3 daily) / sum(first 3 daily)`. Below 0.93
the answer is the empty list — the only answer that can pass a
no-breakout week.

**How many picks.** Games scoring at least 3.0 are picked, clamped by the
drift band — viral weeks (drift > 1.18) 6–10 picks, normal weeks
(1.05–1.18) 2–6, quiet weeks (≤ 1.05) 1–3 — because every wrong pick
lowers the score by inflating the denominator. At most 10 picks, best
score first.

## Validation (kit checker, all 13 public examples)

| case | score | bar | result |
|---|---|---|---|
| ex1 | 1.0000 | 1 | pass — picks exactly `["g114"]` |
| p01 | 0.4693 | 0.4 | pass |
| p02 | 0.0000 | 0.4 | fail (one breakout is latent: 4 days of history; the other ranks 7th) |
| p03 | 0.7654 | 0.4 | pass |
| p04 | 0.4539 | 0.4 | pass |
| p05 | 0.4935 | 0.4 | pass |
| p06 | 0.4123 | 0.4 | pass |
| p07 | 0.5278 | 0.4 | pass |
| p08 | 0.6091 | 0.4 | pass |
| p09 | 0.4346 | 0.4 | pass |
| p10–p12 | 1.0000 | 0.4 | pass (empty list, no-breakout weeks) |

12/13 pass, 92/100 practice points. A small logistic-regression model
fitted on the same practice data scored worse (8/13, 60 points), so the
hand-tuned blend above is what ships. Runtime is ~50 ms per case
(cap 2 s). Two runs write identical bytes.

## Run

```
python3 main.py            # grader layout: reads /input/<id>.in, writes /output/<id>.out
python3 main.py in.json out.json   # explicit paths (local testing)
```

Python 3.13, standard library only. No network, no randomness.
