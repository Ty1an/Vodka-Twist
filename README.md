# Vodka Twist

**A Windows performance fork of [VODKA v0.7.3](https://github.com/skuza-oss/vodka/releases/tag/v0.7.3) for people who already use the launcher.** Q25 pairs a modified runtime with eight tuned compute shaders and an optional CPU preset. The focus is real frame rate, first-use stalls and camera response.

[**Download Q25 for Windows x64**](https://github.com/Ty1an/Vodka-Twist/releases/download/twist-q25.1/Vodka-Twist-Q25-win64.zip) · [Release notes and checksums](https://github.com/Ty1an/Vodka-Twist/releases/tag/twist-q25.1) · [Benchmarks](#performance) · [Build from source](twist/BUILD.md)

## Install in your existing launcher

1. **Close the game and launcher.** Open the folder containing `vodka-launcher.exe`, `vodka.exe` and `shader-replace`.
2. **Back up** `vodka.exe` and the entire `shader-replace` folder by moving both outside the installation.
3. Extract the Windows ZIP and copy its contents into the launcher folder. Keep `vodka-launcher.exe` and your existing runtime DLLs. The new `shader-replace` folder should sit directly beside `vodka.exe`.
4. **For the tested CPU preset**, start `Start-Twist.cmd`, set **Rendering threads** to **8** and enable **Lazy Pipeline Compilation** in the launcher. Press **Play**. You can run `vodka-launcher.exe` directly to skip the script's temporary CPU settings.

If you use a custom core path, put the runtime and shaders together at that path. Keep the CMD file beside the launcher. [Full instructions](twist/INSTALL-TWIST.txt)

**Roll back** by closing both programs, moving the Twist runtime and shaders out, restoring the two backups and launching normally. Restore any launcher settings you changed. An upstream update may replace Twist. Back up your saves before testing. The launcher uses its usual save location.

This is an unsigned community build for an existing v0.7.3 installation. Supply your own supported game and runtime components. The overlay contains no game files, SDK binaries, caches, saves or replacement launcher.

## What changed in Q25

| Area | Change |
| --- | --- |
| CPU scheduling | The optional preset removes the game’s CPU affinity restriction, uses ten translation workers at normal priority and disables submit-ahead. The launcher controls rendering threads separately. |
| Memory and submission | Reuse GPU buffers after command-list release, retain a bounded scratch pool and skip redundant lifetime tracking. Common submission batches of up to 32 lists keep temporary arrays inline. |
| First-use hitches | Extend the bounded pipeline predictor to cover a shadow shader pair that took 3.85 seconds to create during a turn. A replay found the exact pipeline without prior draw history. The driver cache was warm. |
| GPU shaders | Eight [compute shader changes](shaders/experiments) cover material binning, irradiance and temporal history. The ZIP supplies the complete active replacement set. |
| Frame Warp and generation | Integrate [tomk134’s Build 21](https://github.com/tomk134/vodka-fw/tree/0ede3b29ba8c658b8227faf17767f3e6e2a54d45), reuse a compatible HUD-free output to avoid an extra copy and log focus changes. |
| Input | Manual input releases the benchmark camera and cancels future turns. Normal launcher play has no scripted camera. |

## Performance

On a **Core Ultra 7 265K and RTX 3080 12 GB**, the Q25 sweep averaged **35.26 real FPS** versus **29.25** for v0.7.3 with default CPU scheduling. That's a **20.5% difference in these runs**. A warm run of the official executable with the same CPU tuning reached **34.47 FPS**. The 0.79 FPS gap to Twist is too small to establish a code-only gain given the variation in draw load.

![Real FPS and 95th percentile frame time for the official build, tuned official build and Twist Q25](twist/benchmarks.svg)

| Configuration | Median draws/frame | Real FPS | During turns | p95 frame time | p99 frame time |
| --- | ---: | ---: | ---: | ---: | ---: |
| v0.7.3, default CPU scheduling | 7,017 | 29.25 | 28.56 | 44.60 ms | 51.80 ms |
| v0.7.3, tuned CPU, first pass with stall | 7,827 | 30.60 | 26.50 | 42.00 ms | 52.10 ms |
| v0.7.3, tuned CPU, warm repeat | 7,860 | 34.47 | 35.67 | 36.90 ms | 44.90 ms |
| Twist Q24 | 7,643 | 34.95 | 35.52 | 39.40 ms | 49.20 ms |
| **Twist Q25** | **8,182** | **35.26** | **36.60** | **41.40 ms** | **47.40 ms** |

**What still needs work** — Q25 missed the 33.33 ms budget on 18% of sweep frames. It did not sustain 45 FPS. Warm tuned stock had better p95 and p99 frame times. Q25’s p95 change between consecutive frames was 24.70 ms versus 19.80 ms on default stock. Frame generation can pause when focus or valid input buffers are lost. TV cadence, physical input latency and image parity remain unverified.

### How to read the results

- Series X with hardware RT, full textures, 30% draw distance, 65% crowds and 50% traffic. DLSS Quality from 1712×960 to 2560×1440, 60 FPS cap, 2× frame generation, Reflex Boost and Frame Warp. VSync, ray reconstruction and experimental neural rendering off. These are tuned scene settings. The CPU preset leaves graphics choices to you.
- The official Windows download and Twist used the same save, runtimes and camera script with lazy compilation enabled. Each accepted sweep includes 13 approximately five-second windows centered from 55 to under 122 seconds, including pipeline work. Turns use centers from 76 to under 101 seconds. Draw counts varied. Four attempted runs with a 1× sample were excluded.
- Real FPS is total rendered frames divided by total interval time. The p95 and p99 columns are medians of per-window percentiles. Streamline samples confirm generation at those moments only. No generated or estimated display FPS is included.
- Q25 sweep data predates the input handoff change and public path-remapped rebuild. A separate local handoff test averaged 34.03 FPS over 15 qualifying gameplay windows with 2× in eight samples. Q24 and Q25 are revision names. Both use DLSS Quality.

[Download the 65 measured windows (CSV)](twist/comparison.csv) · [Input script](twist/sweep.txt) · [Runtime analyzer](scripts/series_x_stats.py)

## Credits and source

Modified December 14, 2026. Built on [skuza-oss/vodka](https://github.com/skuza-oss/vodka/tree/bd9b7c28d36625fc541f960445a4099ea6f001ff) and larp, with Frame Warp work by [tomk134](https://github.com/tomk134/vodka-fw). Independent community fork. See the [upstream manual and contributor credits](UPSTREAM.md), [GPL-3.0-or-later license](LICENSE) and [build instructions](twist/BUILD.md). Source archives for each release are on its release page.
