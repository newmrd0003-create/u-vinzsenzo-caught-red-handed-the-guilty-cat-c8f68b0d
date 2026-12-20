# Caught Red-Handed: The Guilty Cat

[![make.fun](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/newmrd0003-create/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/newmrd0003-create/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

A single funny image, drawn entirely in code with PIL: a dramatically
guilty orange tabby sits bolt upright beside a freshly knocked-over red
coffee mug, one paw raised in protest, ears flattened, eyes sliding
sideways toward the spill, sweat flying — insisting "I was nowhere near
it." The coffee-soaked paw and the coffee paw print leading from the
puddle straight to the cat say otherwise.

The scene is rendered programmatically at 3x supersampling and
downscaled to a clean 1024x1024 PNG (under 1 MiB).

## Run

```bash
python3 main.py
```

Writes `/output/entry.png` (falls back to `entry.png` in the current
directory if `/output` is not writable). Requires Pillow and the
DejaVu Sans Bold font.
