#!/usr/bin/env python3
"""Undervisited Radar — rank the next Roblox breakout.

Reads one snapshot from /input/<id>.in, writes {"ranked": [...]} to
/output/<id>.out. Python 3.13, standard library only, deterministic.

Method (fitted and validated on the 13 public examples; see README.md):
  * Robust level: median of the last 7 daily visits.
  * Growth: slope of log(daily visits) against day index over the 14 days,
    using only positive days (needs at least 5, else 0).
  * Spike penalty: a one-day spike that fades is a trap, so the score
    subtracts log(max daily / mean of last 3 daily).
  * Score = log(median7 + 1) + 6 * growth - 1.0 * log(spike).
  * Week-kind gate: if the platform drift of established games
    (visits >= 25000), sum(last 3 daily) / sum(first 3 daily), is below
    0.93, the week is a no-breakout week and the answer is [].
  * Pick count: games scoring >= 3.0, clamped by drift band
    (viral > 1.18: 6-10 picks; normal 1.05-1.18: 2-6; quiet <= 1.05: 1-3),
    at most 10, best score first.
"""
import json
import math
import os
import statistics
import sys

GATE = 0.93
CUT = 3.0
W_GROWTH = 6.0
W_SPIKE = 1.0
MAX_PICKS = 10
ELIGIBLE_BELOW = 25000


def game_features(game):
    """Level, growth and spike features for one game record."""
    daily = game.get("daily_visits") or []
    n = len(daily)
    tail = daily[-7:] if n >= 7 else daily
    median7 = statistics.median(tail) if tail else 0.0
    last3 = daily[-3:] if n >= 3 else daily
    last3_mean = sum(last3) / len(last3) if last3 else 0.0
    spike = (max(daily) / last3_mean) if daily and last3_mean > 0 else 1.0

    growth = 0.0
    positive = [(i, math.log(v)) for i, v in enumerate(daily) if v > 0]
    if len(positive) >= 5:
        mx = sum(p[0] for p in positive) / len(positive)
        my = sum(p[1] for p in positive) / len(positive)
        denom = sum((p[0] - mx) ** 2 for p in positive)
        if denom:
            growth = sum((p[0] - mx) * (p[1] - my)
                         for p in positive) / denom
    return median7, growth, spike


def game_score(game):
    median7, growth, spike = game_features(game)
    return (math.log(median7 + 1.0)
            + W_GROWTH * growth
            - W_SPIKE * math.log(max(spike, 1.0)))


def platform_drift(games):
    """Drift of established games: recent daily visits vs earliest."""
    established = [g for g in games if (g.get("visits") or 0) >= ELIGIBLE_BELOW]
    if not established:
        return 1.0
    recent = 0
    early = 0
    for g in established:
        daily = g.get("daily_visits") or []
        recent += sum(daily[-3:])
        early += sum(daily[:3])
    return recent / max(early, 1)


def rank_snapshot(snapshot):
    games = snapshot.get("games") or []
    drift = platform_drift(games)
    if drift < GATE:
        return []
    scored = []
    for game in games:
        if (game.get("visits") or 0) >= ELIGIBLE_BELOW:
            continue
        scored.append((game_score(game), str(game.get("id"))))
    scored.sort(key=lambda item: (-item[0], item[1]))
    count = sum(1 for score, _ in scored if score >= CUT)
    if drift > 1.18:
        low, high = 6, 10
    elif drift > 1.05:
        low, high = 2, 6
    else:
        low, high = 1, 3
    count = max(low, min(high, count, MAX_PICKS))
    return [game_id for _, game_id in scored[:count]]


def find_case_paths():
    """Locate the single case file and its output target.

    The grader mounts one case at /input/<id>.in (docker) or points
    MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR at the case dirs (process
    driver); the answer goes to /output/<id>.out. Explicit paths on the
    command line override this.
    """
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = sorted(
        name for name in os.listdir(input_dir) if name.endswith(".in"))
    if len(names) != 1:
        raise SystemExit(
            "expected exactly one .in file under %s" % input_dir)
    case_id = names[0][:-3]
    return (os.path.join(input_dir, names[0]),
            os.path.join(output_dir, case_id + ".out"))


def main(argv):
    if len(argv) == 3:
        input_path, output_path = argv[1], argv[2]
    elif len(argv) == 1:
        input_path, output_path = find_case_paths()
    else:
        raise SystemExit("usage: main.py [<input-file> <output-file>]")
    with open(input_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    ranked = rank_snapshot(snapshot)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": ranked}, handle)
        handle.write("\n")


if __name__ == "__main__":
    main(sys.argv)
