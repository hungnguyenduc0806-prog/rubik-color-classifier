# Decision log

This file records **why** every number in the project has its current value.
The code says *what*, this file says *why*. When adding a constant or changing
direction, add an entry here with a date and evidence.

Paste this file at the start of a new conversation to restore the context.

---

## Status (2026-12-25)

| file | state |
|---|---|
| `src/capture.py` | works — `open_camera()` locks the camera, main loop, FPS measurement |
| `src/config.py` | has the constants, with notes on their origin |
| `src/sample_cells.py` | done — 4 corners → homography → 9 cell colors |
| `tools/pick_corners.py` | done — click 4 corners, print the 9 cells, save `data/corners.csv` |
| `tools/sweep_wb.py` `check_wb_settle.py` | done — white balance measurements |
| `tools/check_camera.py` | done |
| `tools/snapshot.py` | done — has condition labels, never overwrites |
| `src/detect_face.py` `classify_color.py` `vote.py` `solve.py` | empty |
| `eval/*.py` `README.md` | empty |

---

## Measured

### Camera backend — DSHOW

Measured 2026-12-06 with `tools/check_camera.py`:

| backend | can turn off AUTO_WB |
|---|---|
| DSHOW | yes (`set` → True, reads back 0.0) |
| MSMF | no (`set` → False, reads back −1.0) |
| ANY | no (`set` → False, reads back −1.0) |

Locking white balance is mandatory for a color classification problem → use DSHOW.

### Exposure

Can be locked. `AUTO_EXPOSURE = 0.25` takes effect (brightness follows
`EXPOSURE`), but `cap.get()` reads back −1.0 — the driver does not allow
reading it, so it can only be verified with images.

`EXPOSURE` −1, −2, −3 give the same result: exposure time is at its ceiling,
capped by 30 fps.

### gain — refused by the driver

Every value 0–255 returns `False` and the image does not change. The knob that
does control brightness is `CAP_PROP_BRIGHTNESS`.

### BRIGHTNESS = 128

Swept 2026-12-08 under the white LED lamp, ceiling light off:

| BRIGHTNESS | mean S | V of white cell | pixels ≥250 | Hue red–orange |
|---|---|---|---|---|
| **128** | **161** | **222** | **0.32%** | 16 |
| 144 | 143 | 239 | 1.20% | 17 |
| 160 | 139 | 254 | 4.62% | 15 |

Criterion: reject if clipped pixels ≥1% or lowest V <80; among the rest,
choose the highest mean S.

Note: the white cell at b160 gives S = 62, **lower** than b128 (S = 76). It
looks like better white balance, but it is actually clipped — clipped pixels
are pinned to the same value, so the neutrality is fake. The true color cast
is 76.

### WB_TEMPERATURE: selection criteria (fixed 2026-12-23, BEFORE the sweep)

Knob check, 2026-12-23 (`tools/sweep_wb.py`, whole-frame mean):

| WB_TEMPERATURE | B | G | R | B/R |
|---|---|---|---|---|
| 2800 | 100.6 | 81.2 | 73.0 | 1.379 |
| 6500 | 59.2 | 78.7 | 111.7 | 0.530 |

The driver obeys the setting: higher value = warmer image. The cube was
handheld, not in the standard LED setup, so these numbers only prove that the
knob works. They must not be used to pick a value.

Rules for the sweep:

| item | rule | origin |
|---|---|---|
| Setup | white LED only, ceiling light off, cube on its stand, camera fixed | same as the BRIGHTNESS sweep |
| Coarse sweep | 2800 to 6500, step 500, plus 6500 itself | both ends accepted by the driver |
| Fine sweep | best coarse value +/- 500, step 100 | choice, not measured |
| Reference | one plain white cell, never the white center (it has a logo) | seen in the images |
| Reject if | clipped pixels >= 1%, or any channel of the white cell >= 250 | 1% as in the BRIGHTNESS sweep |
| Choose | lowest S of the white cell | a neutral surface should have S = 0 |
| Tie | S within 4 units: take the middle value | measured repeatability is 4 units |
| Sweep invalid if | the first value, captured again at the end, moves > 4 units | same repeatability |

Clipped pixels = share of the whole frame with at least one channel >= 250:
`(img.max(axis=2) >= 250).mean()`. With this definition b128 / b144 / b160 give
0.78 / 1.11 / 2.11%, so the 1% limit still selects b128. These differ from the
BRIGHTNESS table above, which did not record how its numbers were computed.

Use S, not H: H is noise when S is close to 0. S may not reach 0, because color
temperature mainly moves the blue-yellow axis, not green-magenta.

Expectation: the best value is above 4500. At 4500 under the white LED the white
cell is bluish (B/G = 1.28, S = 77), and a higher value makes the image warmer.

### WB_TEMPERATURE: final repeat test, 6400 vs 6500 (2026-12-25)

The rules were proposed before the runs (22:32-22:38) and written here at 22:39,
after the runs but before the data was analyzed.

These rules replace the tie rule and the "sweep invalid" rule above. They were
changed AFTER seeing the sweeps, for one reason: the camera color depends on the
previous value, which the old rules did not account for.

What the measurements of 2026-12-24/25 showed:

- 6500 is the ceiling: the driver returns False for 6600 to 7000.
- 6000 settles at two different levels. Coming from 4500 the white cell has S
  about 33, coming from 6500 about 25 (`wb_settle_2026-12-25_221038.csv`). The old
  check compared 6000 reached from below with 6000 reached from above.
- The color settles in 2-3 s. The camera delivers 8 frames/s, so 25 dropped
  frames are enough. "Too few warmup frames" was my hypothesis; it is rejected.
- Not explained: in `wb_settle_2026-12-25_220747.csv` the color jumped from one
  level to the other by itself after 45 s.

Procedure: 5 runs of 6400 and 5 runs of 6500, alternating, camera reopened every
run, always coming up from 4500. Reference: plain white cell 0 of the wb_fixed4
setup. Only the middle shot of each run counts; the last 4500 comes from above.

| item | rule | origin |
|---|---|---|
| Repeatable | max S - min S over the 5 runs <= 4 | measured repeatability is 4 units |
| Reject if | clipped pixels >= 1%, or any channel of the white cell >= 250 | unchanged |
| Both repeatable | lower median S wins | a neutral surface should have S = 0 |
| Medians within 4 units | take 6500 | it is the ceiling, so it is only reached from below |
| Only one repeatable | take that one | |
| None repeatable | no decision, change the method | |

**Result (2026-12-25): 6500.** `WB_TEMPERATURE = 6500` in `config.py`.

| white cell 0 | 6400 | 6500 | rule |
|---|---|---|---|
| S, runs 1 to 5 | 20.5, 20.5, 23.3, 21.9, 23.3 | 19.0, 17.5, 19.0, 19.0, 19.0 | |
| max - min | 2.8 | 1.5 | <= 4: both repeatable |
| median S | 21.9 | 19.0 | 2.9 apart, within 4: take 6500 |
| clipped pixels, worst run | 0.66% | 0.65% | < 1% |
| highest channel | 164 | 161 | < 250 |

The second white cell (7) agrees: median S 33.9 at 6400, 29.3 at 6500.
Confirmed with the new config (`data/snapshot_b128_wb6500.png`): S = 21 for cell
0 and 29 for cell 7, clipped pixels 0.64%.

What changed from 4500 to 6500 (same runs, cube and light):

| | 4500 | 6500 |
|---|---|---|
| highest S of a white cell | 82 | 30 |
| lowest S of a colored cell | 112 | 148 |
| red-orange hue distance, worst pair | 15 | 13 |

White is now easy to separate by S. Red and orange are NOT easier to separate by
hue. G/R separates them better: orange 0.41-0.42, red 0.09-0.20 at 6500.

Limits:

- One cube face, one light, one position: 1 orange cell and 2 red cells. This
  shows that the camera is repeatable, not that a classifier works. Do not take
  thresholds from it.
- Not valid for yellow light.
- `config.py` now starts the camera at 6500, so a new sweep reaches lower values
  from above. Set 4500 first to compare with the runs here.

Reading the CSV files in `eval/results/`:

- `wb_sweep_2026-12-25_*.csv`: `is_white_ref` marks cell 6, which is ORANGE in this
  setup. The white cells are 0 and 7.
- `wb_sweep_2026-12-24_145425.csv`: rejected, the patch did not match the photo.
- `wb_sweep_2026-12-24_145931.csv`: rejected, it measured a yellow cell.

### Repeatability — passed

Two captures a few minutes apart, same setup: at most **4 units** apart over
all 9 cells and all three HSV channels. Whole-image brightness 127.1 versus
125.0.

### Performance — baseline 2026-12-06

```
loop  30.0 fps    <- limited by the camera, cap.read() blocks
proc  ~0 ms       <- the pipeline is still empty
budget 33.3 ms per frame, untouched
```

---

## Technical findings

### Lighting matters more than the algorithm

Switching from the yellow ceiling light to the white LED lamp:

```
yellow light (12-06):  red H=1    orange H=6   -> distance  5   | lowest V 57
white light  (12-08):  red H=170  orange H=7   -> distance 15   | lowest V 134
```

The hardest color pair improved **three times**, without writing a line of
code. In machine vision, improving the capture conditions is often cheaper than
improving the algorithm — which is also why industrial lines control the
lighting instead of compensating for it.

### BRIGHTNESS is an addition, not a multiplication

`S = (max − min) / max`. Multiplying all three channels by the same factor
(light twice as bright) leaves S unchanged — that is why HSV is useful. But
`CAP_PROP_BRIGHTNESS` **adds** a constant, so `min` rises, the denominator
grows, and S drops:

```
original:  B=49   G=75   R=173  -> S = 124/173 = 0.72
plus 60:   B=109  G=135  R=233  -> S = 124/233 = 0.53
```

This explains the 12-06 measurements: mean S 168 → 78 → 76 → 63 as BRIGHTNESS
goes from 160 to 255.

Same mechanism as fog, scattering inside the lens, and reflection on glossy
plastic: all of them add white light and wash the colors out.

### Hue is a circle — a silent error

Red sits at H ≈ 170, right next to the edge of the 0–179 scale. OpenCV stores
0–359° as 0–179 (halved to fit in one byte), and 179 is adjacent to 0.

`if H < 10: return "red"` will **silently misclassify** every red cell whose
hue falls near 170. No exception, just wrong results.

Solution: a circular distance function, then assign the label of the nearest
reference. Red is no longer a special case.

```python
def circular_distance(h1, h2):
    d = abs(h1 - h2)
    return min(d, 180 - d)
```

### The HSV scale changes with dtype

```
uint8   : H 0-179, S 0-255, V 0-255
float32 : H 0-360, S 0-1,   V 0-1
```

Same function, `cv2.cvtColor`. Dividing the image by 255 to get floats breaks
every threshold written for uint8. `matplotlib` and `skimage` use the 0–1
scale — copying thresholds from their examples into OpenCV is a common mistake.

→ State the scale next to every color threshold in `config.py`.

### Limits of HSV

HSV separates color from the **intensity** of the light, but not from the
**color** of the light, and it breaks down at both ends of the V scale:

- Low V → H becomes noisy (the blue cell with V=57 on 12-06)
- Saturated V → color information is lost entirely (the white cell with V=254
  on 12-08)
- S depends on the light source color: the white cell has S=97 under the yellow
  light, S=76 under the white LED

These three limits are the reason for: fixing the lamp, avoiding clipping, and
white balance.

### S of the white cell = a measure of the color cast

The white cell should have S = 0. Measured S = 76 (30%) → a gap of 66 levels
between the largest and smallest channel. H = 112 says the dominant channel is
B → the light is a cold blue, exactly what a white LED is known for.

→ Criterion for the `WB_TEMPERATURE` sweep: choose the value that minimizes S
of the white cell.

---

## Design decisions

| decision | reason |
|---|---|
| 2D, no deep learning | the problem can be solved with classical image processing; choosing the right tool is a plus |
| Rectify the cube face with a homography | needed for **reliable sampling**, not for looks |
| Postpone 3D (solvePnP, multiple faces) | needs camera calibration + pose ground truth that is hard to label by hand → weakens the measurement side |
| AR arrows with the inverse homography | gives the visual effect, no calibration needed |
| Control the lighting, do not estimate it | cheaper, more stable, and what industry does |
| A single light source when capturing the reference set | two sources with different color temperatures cannot be fixed by one white balance |
| Invariant features (channel ratios) | cancel the multiplicative factor when the light gets brighter or darker |

### Why a homography instead of detecting 9 separate cells

| | detect each cell | homography |
|---|---|---|
| what to look for | 9 separate squares | 4 corners of the face |
| cell order | sorted by coordinates → wrong when tilted | correct by construction |
| one cell fails | the whole face is lost | sampling still works |
| sampling region | boundingRect includes the white border | central part of the cell, controllable |

Failure probabilities multiply: if each cell is right 97% of the time, all nine
are right only 76% of the time.

The price: the error is concentrated in the 4 corners, and the whole face must
be visible.

---

## Working principles

1. **Record the origin next to every constant.** Separate measured numbers from
   guessed ones. The two look identical once they are in a file.
2. **Fix the evaluation criterion before looking at the results.**
3. **Report the worst case too**, not only the average. A system with 95% on
   average but 60% on `backlit` is very different from one with 92% everywhere.
4. **Set every camera parameter explicitly at the start of each run.** The
   driver keeps the values of the previous run — there is no "default".
5. **The final criterion is classification accuracy on the test set.** Mean S
   and Hue distance are only temporary proxies.
6. **Visual overlays are for finding hypotheses, the test set is for verifying
   them.** Tuning thresholds while watching video is evaluation by feeling.

### Literature check (2026-12-08)

- **Avoiding clipped pixels: supported.** Saturation in one channel changes the
  relation between the RGB values. The SFU dataset even underexposes scenes
  with specular highlights on purpose. Underexposed is better than clipped.
- **Measuring color distance: use ΔE₀₀ in CIELAB**, not Hue distance. HSV is not
  perceptually uniform, so 15 Hue units in the red region cannot be compared
  with 15 units in the blue region. `cv2.COLOR_BGR2LAB`.
- **The `V_min > 80` threshold: not supported.** It has to be measured: capture
  the same cell at several exposure levels and see from which V the standard
  deviation of H starts to rise.
- The color constancy literature measures the **angular error** between the
  estimated and true light source, and reports mean / median / worst 25%. That
  is a different problem, but the way of reporting is worth borrowing.

---

## Lighting conditions for the test set

| label | condition |
|---|---|
| `led_white` | white LED desk lamp only — the standard setup |
| `ceiling_warm` | yellow ceiling light only |
| `mixed` | both — the hardest case |
| `daylight` | daytime next to a window, no direct sunlight |
| `backlit` | light source behind the cube |

The names describe the **light source**, not the brightness — color temperature
is what causes the problem.

Physical setup: lamp at ~45° from the upper front (not straight on, to avoid
specular glare), cube on a fixed stand, camera does not move.

---

## Open tasks

1. [x] Fix `config.py`: `BRIGHTNESS = 128` + update the origin note — done 2026-12-25
2. [x] Write `sample_cells(img, corners)` — click 4 corners, homography, sample
       the central part of each cell — done 2026-12-22
3. [x] Sweep `WB_TEMPERATURE`, choose the lowest S of the white cell, remove the
       `!!! NOT VERIFIED !!!` mark in `config.py` — done 2026-12-25: 6500
4. [ ] Capture data under 5 lighting conditions (~30 face images = 270 cells)
5. [ ] Look at the feature distributions per label **before** writing the
       classifier
6. [ ] `eval_color.py` → first baseline, write to `eval/results/`
7. [ ] Photograph the physical setup with a phone, add it to the repo
8. [ ] Measure the minimum V at which H is still stable

## Book chapters needed for the next steps

Ch 8 (geometric transformations), Ch 9 (warping), Ch 24 (projective geometry,
homography) — for step 2.
Ch 18.3 (color spaces, HSV), Ch 19 (k-means on color data) — for step 5.
