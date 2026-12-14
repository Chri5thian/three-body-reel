# Three-body reel

A 37 s vertical reel about the three-body problem: three masses, Newton's gravity, nothing else.

1. **Figure-eight orbit**: three equal masses chase each other along one closed curve. It's a rare periodic solution, found numerically by Moore (1993) and proven by Chenciner and Montgomery (2000).
2. **Burrau's Pythagorean problem (1913)**: masses 3, 4 and 5 released from rest at the corners of a 3-4-5 triangle. The motion is chaotic until the lightest body is flung out and the other two leave as a pair.

## How it is made

| Step | Tool | File |
|---|---|---|
| Physics (G = 1, planar, DOP853, rtol 1e-13; relative energy drift below 1e-9) | Python, SciPy | `sim.py` |
| Body models: glowing core, faceted glass shell, orbital ring | [Sculta](https://github.com/wrong-nebula/sculta) | `bodies.sculta` |
| Scene: animated bodies, light trails, gravity-well grid (geometry nodes, depth ∝ m / r) | Blender 5.3, EEVEE | `build.py` |
| Bloom and vignette | OpenCV | `post.py` |
| Ambient score: Memory V pad, Mini V drone and plucks, VintageVerb | pedalboard (VST3) | `make_music.py` |
| Edit, titles, loudness (-14 LUFS) | Pillow, ffmpeg | `assemble.py` |

Run order: `python sim.py export 70`, `sculta eval --scene --out bodies.glb bodies.sculta`,
`blender -b -P build.py -- act1 anim` (and `act2`), `python post.py frames/act1 post/act1` (and act2), `python assemble.py`.

The video is attached to the [v1 release](../../releases/tag/v1).

License: MIT.
