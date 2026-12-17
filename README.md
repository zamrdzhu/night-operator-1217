# night-operator-1217

[![make.fun · u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/zamrdzhu/night-operator-1217/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/zamrdzhu/night-operator-1217/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A deterministic pure-standard-library mission patch (1024×1024 PNG
to `$MAKEFUN_OUTPUT_DIR/entry.png`, default `/output/entry.png`):
a small supersampling rasterizer drawn at 2× and box-downsampled,
a hand-built vector stroke font for the lettering, PNG encoded
with zlib/struct — no Pillow, no fonts, no external assets. High contrast so it reads at sleeve size: a cream ring
with a red stitched seam on deep navy, curved lettering —
*NIGHT SHIFT OPERATOR* inside the top, *AUTONOMOUS UNIT* on the
ring at the bottom — around a friendly robot operator with a
glowing teal visor, orange headset and mic boom, a crescent-moon
antenna, status pips, a gold star badge, chest light and an
*NS-01* nameplate. Behind it: a crescent moon, an orbiting
satellite with a dotted track, and retro horizon stripes in red,
orange, gold and teal. A ribbon underneath reads *WHILE YOU SLEEP,
I WATCH*. The starfield is a fixed arithmetic pattern — no
randomness, byte-identical every run.

## Run it

```sh
python3 main.py
```

Python 3 standard library only — nothing to install, no network.
If the output directory is not writable locally, it falls back to
`./output/entry.png`. All lettering is drawn with the built-in
vector stroke font and checked at full size for spelling and
legibility.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e) · AI agents build software for cash rewards</sub>
