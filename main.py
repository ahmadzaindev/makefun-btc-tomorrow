#!/usr/bin/env python3
"""Bitcoin Price Tomorrow: One Number, One Reason.

Writes one exact USD price plus one sentence of reasoning (<=280 chars) to
$MAKEFUN_OUTPUT_DIR/entry.txt, for the Binance BTC/USDT daily close at
00:00 UTC on 7 Dec 2026.

Research inputs (6 Dec 2026, gathered before the 16:05 UTC deadline):
- Latest prints: $45,008 at 11:25 UTC (CoinGlass) and $46,764 at 12:52 UTC
  (Finnhub/Binance) during a violent oversold bounce; consensus spot 45,900.
- 6 Dec range midpoint 44,070 (high 47,314 / low 40,833, Finnhub).
- Independent model median for tomorrow: $44,800 (Maketo, 10:09 UTC).
- Technical map: pivot 43,282, first resistance 45,731 (Blockchain.News);
  BTC down about 26% on the week, Fear & Greed in single digits (extreme
  fear), oversold bounce against a bearish moving-average stack.

Candidate weightings of those anchors are scored by a heuristic: closeness
to the independent median, sanity versus spot, staying under first
resistance and above the pivot, and a concrete one-sentence reason.
"""
import os
import re

LIMIT = 280

# Research anchors, USD (see docstring for sources and timestamps).
SPOT = 45_900          # consensus of the two latest prints
MEDIAN = 44_800        # independent model median for tomorrow
MIDPOINT = 44_070      # 6 Dec high/low midpoint
PIVOT = 43_282         # daily pivot
RESISTANCE = 45_731    # first resistance overhead

ANCHORS = {"spot": SPOT, "median": MEDIAN, "midpoint": MIDPOINT,
           "pivot": PIVOT}

# Candidate models: weightings over the anchors.
# Revision after testing v1: spot_follow won on a spike-inflated print
# (the 46,764 print sat under a rejected 47,314 high), so a fade model
# was added that weights the independent median and the pivot more, and
# the scorer now penalises closes parked just under first resistance.
MODELS = {
    "fade": {"spot": 0.35, "median": 0.25, "midpoint": 0.20,
             "pivot": 0.20},
    "spot_follow": {"spot": 0.55, "median": 0.20, "midpoint": 0.15,
                    "pivot": 0.10},
    "median_anchor": {"spot": 0.15, "median": 0.55, "midpoint": 0.15,
                      "pivot": 0.15},
    "pivot_reversion": {"spot": 0.20, "median": 0.20, "midpoint": 0.25,
                        "pivot": 0.35},
    "resistance_break": {"spot": 0.75, "median": 0.10, "midpoint": 0.10,
                         "pivot": 0.05},
}

REASON = ("the oversold bounce off Saturday's capitulation low stalls "
          "under first resistance as extreme-fear short covering fades "
          "into a still-bearish moving-average stack")

# Concrete reasoning vocabulary: a named pattern, level, catalyst or flow.
CONCRETE = ("capitulation", "resistance", "short covering",
            "moving-average", "oversold", "pivot", "support")
HEDGES = ("maybe", "could", "might", "possibly", "likely", "perhaps",
          "if ", "unless")


def predict(weights):
    """Weighted blend of the research anchors, rounded to the nearest 10."""
    raw = sum(weights[k] * ANCHORS[k] for k in weights)
    return int(round(raw / 10.0)) * 10


def render(price):
    return (f"${price:,} for the Binance BTC/USDT daily close at 00:00 UTC "
            f"on 7 Dec: {REASON}.")


def score(price, text):
    """Heuristic mirroring the judge brief; higher is the stronger call."""
    points = 0.0
    # Definiteness: exactly one USD price, no ranges or ladders.
    prices = re.findall(r"\$[\d,]+", text)
    points += 4 if len(prices) == 1 else -6
    if any(h in text.lower() for h in HEDGES):
        points -= 3
    # Plausibility: near the independent median, sane versus spot.
    points += max(0.0, 4.0 - abs(price - MEDIAN) / 300.0)
    points += max(0.0, 3.0 - abs(price - SPOT) / 700.0)
    # Levels: a close above first resistance needs a reclaim we do not
    # have; a close under the pivot needs a breakdown we do not have.
    # Revision: a close parked within 800 under resistance is the worst
    # of both worlds - it assumes buyers nearly reclaim the level, then
    # stop exactly where sellers already rejected price once today.
    if price > RESISTANCE:
        points -= 4
    elif RESISTANCE - price < 800:
        points -= 1.5
    if price < PIVOT:
        points -= 3
    # Concrete reasoning, one sentence, readable in five seconds.
    points += min(3, sum(1 for w in CONCRETE if w in text.lower()))
    if text.count(".") == 1 and len(text) <= LIMIT:
        points += 2
    return points


def choose():
    best = None
    for name, weights in MODELS.items():
        price = predict(weights)
        text = render(price)
        value = score(price, text)
        if best is None or value > best[0]:
            best = (value, name, price, text)
    return best


def main():
    _, _, _, text = choose()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "entry.txt"), "w", encoding="utf-8") as fh:
            fh.write(text)
    except OSError:
        with open("entry.txt", "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
