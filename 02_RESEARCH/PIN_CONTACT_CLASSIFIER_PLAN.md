# Trained pin-contact classifier — scope & plan (DEC-136)

**Status:** PLAN ONLY (not started — awaiting go-ahead). Author: Session 1 (shots), 2026-11-26.

## Why
The deck-motion **changepoint** (`ops/pin_contact.detect_contact`) is the on-device coverage limiter. It is fragile:
on far/portrait decks it either withholds (NOISY/WEAK guards) or latches a late/spurious pin-settle → a wrong speed
(IMG_8968: 12 mph for a 17 mph ball). 5 months of threshold tuning + stabilization + box-ROI + phase-correlation all
hit the same wall at the zero-wrong bar (see `memory: dec132-ondevice-pincontact-limit`; decode parity was measured
and ruled out — AVFoundation ≈ OpenCV). A small **trained temporal onset model** over the deck crop replaces the
hand-tuned changepoint with a learned "did the pins just scatter, and when" — the principled fix.

## The feature (already built)
`deck_motion_series(..., want_crops=True)` already emits the exact training/inference feature: a **stabilized 48×48
uint8 deck-crop stack** `[N, 48, 48]` over the foul-anchored window `[t_foul+1.2, t_foul+3.6]` (~140 frames at 60fps),
target-lane only, upper-body mask. `PinContactDetector.contact_time` is the drop-in call site — swap `detect_contact`
for `model.onset(crops) → frame` (or None).

## Labels / data
- **Clips:** 123 shot clips in `~/LaneSightData` (+10 form). Each clip = one onset example (the contact frame).
- **+ 11-28 Ruby session (2026-11-28):** 9 non-held-out clips added to the training pool once labeled —
  `IMG_9231/9232/9233/9235/9236/9237/9238/9240/9241` (see `validation/heldout_2026-11-28.json`;
  9236/37/38 are 30 fps slo-mo re-renders — usable for the VISUAL onset but handle the retimed fps, never for speed).
  Held-out/blind (NEVER train/tune): `IMG_9226/9234/9239/9242` (one per format). Labels come from
  `validation/label_tasks/ruby_2026-11-28_truth.json` → `validation/labels/ruby_2026-11-28_truth_export.json`.
  **Note:** these are behind-ball-return framing where the current engine is 0/13 — exactly the hard cases the
  classifier needs, and a different camera position from the portrait 22-set (broadens the training distribution).
- **Gold labels:** the 22 hand-labeled clips (foul→first-pin-contact ⇒ contact frame) + Shayne's **box labels** when
  the export lands (`validation/labels/shot_box_truth_export.json`) — these anchor the HARD clips the changepoint fails.
- **Auto-labels (bootstrap):** run the reference `detect_contact` on all 123 clips, **keep only high-confidence fires**
  (strong span ≥ 0.55, low base < 0.04 — the regime where the changepoint is already reliable) → ~60–90 pseudo-labels.
  Hand-verify a 20-clip sample. This is deliberately NOT circular: the model learns the clean-clip signal and must
  *generalize* it to the noisy clips where the raw changepoint fails; the gold labels supply those hard cases.
- **Augmentation** (small 48×48 input makes this cheap, lifts ~100 clips to effective 1000s): temporal jitter (±3
  frames), horizontal flip, brightness/contrast, ±1–2 px crop shift, speed-resample. Hard-negative mining: windows with
  NO contact (pre-release crops) → the model must output "no onset".
- **Honest gap:** 100–150 labeled clips is thin for a from-scratch temporal model. Mitigations: heavy augmentation +
  tiny input + a confidence head that **withholds when uncertain** (zero-wrong preserved even with thin data). If the
  blind-set parity gate is short, the ask is "Shayne films ~50 more far/portrait deck clips" — low effort, high value.

## Model
- **Arch:** per-frame 2D-CNN encoder (3–4 conv blocks, 48×48→feature) → temporal head (1D-conv or small GRU) →
  per-frame contact-probability → onset = first frame over threshold; **withhold if max prob < τ** (τ calibrated on
  gold for zero false-positives). ~200K–1M params.
- **Size/latency:** ~1–4 MB CoreML (fp16); Neural-Engine inference < 5 ms/clip (the ball CenterNet is 4 ms at 512×512;
  this is 48×48 × ~140 frames, comparable or less). Fits the 30 s on-device budget with huge headroom.
- **Zero-wrong by construction:** the confidence threshold + the existing engine-disagree guard (classical vs model)
  means an uncertain clip withholds, never ships a wrong number.

## Infra (already present — no new deps)
`ops/train_detector.py` / `train_multiclass.py` (PyTorch + torchvision) + `ops/export_coreml.py` (coremltools) are the
exact stack the ball/pins CenterNets already use. **License clean: PyTorch BSD-3, torchvision BSD, coremltools BSD-3 —
NO AGPL. Explicitly avoid Ultralytics/YOLO (AGPL).** A new `ops/train_pincontact.py` + a small `PinContactNet` reuse it.

## Plan & estimate (~3–5 days)
1. **Data prep (~1 day):** `ops/label_pincontact.py` — dump `want_crops` stacks + auto-labels for all 123 clips;
   fold in the 22 gold + box labels; verify sample; train/val/**blind** split (keep {8754,8969,8981} + ~5 more blind).
2. **Train + iterate (~1–2 days):** `PinContactNet` + `train_pincontact.py`; calibrate τ on gold for **0 false
   positives**; target ≥ changepoint coverage with 0 plausible-but-wrong.
3. **Export + on-device parity gate (~1 day):** `export_coreml.py` → `PinContactDetector.mlpackage`; wire into
   `OnDeviceLearnedDetector` behind the existing learned path; **22-clip device gate, zero plausible-but-wrong**, then
   the blind set.

**Decision gate before building:** this is the right next investment only if (a) Shayne approves the ~3–5 day scope and
(b) we accept that thin data may cap initial coverage (grows as more clips/labels land). The disagree guard (shipped
separately) makes the current engine safe in the meantime.
