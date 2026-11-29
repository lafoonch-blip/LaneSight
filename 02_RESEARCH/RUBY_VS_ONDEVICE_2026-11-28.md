# On-device engine vs Ruby — 2026-11-28 practice session (UNSEEN)

**Run:** Session 1, on Shayne's iPhone 17 Pro Max, engine = feat/ios-lane-parity (v17 shot + DEC-136 disagree guard
+ MediaPipe form), via the OnDeviceGateTests / OnDeviceFormGateTests harness (same as the 22-clip gate).
**Clips:** 13 (IMG_9226–9242), copied to `~/LaneSightData/clips/2026-11-28_ruby/`. Ruby values in
`validation/ruby_session_2026-11-28.json`. **These clips are UNSEEN and were NOT tuned on.**

**Ruby is a REFERENCE, not ground truth:** Ruby is a wrist sensor; its speed definition differs from the app's
foul→first-pin-contact; rev and loft are best_effort on both. Treat Δ as "how close to a different instrument,"
not accuracy vs truth. **Loft and tilt/rotation are NOT measured on-device** (loft = NOT_MEASURED_FROM_VIDEO).
Ruby #20 excluded (false trigger). 9237/9238 map to Ruby 15/16 at medium confidence.
**9236/9237/9238 are 30 fps Photos slo-mo re-renders (time-stretched): any plausible speed from these would be a bug.**

## Headline
- **Shot coverage: 0/13.** Every clip was WITHHELD — **zero plausible-but-wrong** (including the 3 slo-mo clips,
  which correctly produced no speed). The engine refused rather than guessing.
- **Form: 3/13 produced swing metrics, all with large errors** (backswing/downswing off 0.3–0.5 s on ~0.5 s values).
  These are lane-view *shot* clips; the bowler is far/small, so form (MediaPipe pose) is unreliable here — form is
  designed for dedicated side/rear close-ups, not down-lane shot framing.
- **Root cause of the shot 0/13:** this is a **different camera setup** than the 22-clip validation set (all 13 are
  `rot=r0` / landscape-ish; the 22 are portrait). Lane detection worked on all 13, but ball **tracking** fails on 6
  and the **pin-contact/speed** stage withholds on the other 7 — the same two limiters documented in
  `memory: dec132-ondevice-pincontact-limit`, now at 0 through on this unseen framing.

## Shot table (speed = app foul→pins; Ruby = wrist sensor)
| clip | fmt | Ruby# | Ruby mph | on-device | status | withhold reason | track pts | first-fail |
|---|---|---|---|---|---|---|---|---|
| IMG_9226 | 120fps | 3 | 16.15 | — | withheld | TRACK_TOO_SPARSE_FOR_SPEED | 27 | speed |
| IMG_9231 | 120fps | 8 | 16.29 | — | withheld | BALL_TRACK_NOT_FOUND | 0 | track |
| IMG_9232 | 120fps | 9 | 16.30 | — | withheld | BALL_TRACK_NOT_FOUND | 0 | track |
| IMG_9233 | 120fps | 10 | 16.52 | — | withheld | TRACK_TOO_SPARSE_FOR_SPEED | 126 | speed |
| IMG_9234 | 4K30 | 12 | 16.68 | — | withheld | TRACK_TOO_SPARSE_FOR_SPEED | 10 | speed |
| IMG_9235 | 4K30 | 13 | 16.44 | — | withheld | TRACK_TOO_SPARSE_FOR_SPEED | 40 | speed |
| IMG_9236 | 30fps slo-mo | 14 | 16.34 | — | withheld | TRACK_TOO_SPARSE_FOR_SPEED | 22 | speed |
| IMG_9237 | 30fps slo-mo | 15* | 16.89 | — | withheld | TRACK_TOO_SPARSE_FOR_SPEED | 18 | speed |
| IMG_9238 | 30fps slo-mo | 16* | 16.25 | — | withheld | BALL_TRACK_NOT_FOUND | 0 | track |
| IMG_9239 | 60fps | 17 | 16.68 | — | withheld | BALL_TRACK_NOT_FOUND | 0 | track |
| IMG_9240 | 60fps | 18 | 16.38 | — | withheld | BALL_TRACK_NOT_FOUND | 0 | track |
| IMG_9241 | 4K30 | 19 | 16.23 | — | withheld | BALL_TRACK_NOT_FOUND | 0 | track |
| IMG_9242 | 120fps | 21 | 16.79 | — | withheld | TRACK_TOO_SPARSE_FOR_SPEED | 46 | speed |

**Coverage 0/13; accuracy: n/a (no on-device speed to compare). Plausible-but-wrong: 0** — the honesty gates held on
an entirely new camera position, including the slo-mo re-renders. Rev: 0/13 (all unavailable). Loft: not measured
on-device (Ruby reports 1.9–4.3 ft; app = NOT_MEASURED_FROM_VIDEO).

Per-stage: lane detected on all 13; the chain fails at **track** (6 clips: 9231/32/38/39/40/41, ~0 track points) or
**pin-contact/speed** (7 clips: tracked but the deck-motion changepoint / geometry withholds). The learned detector
tracked several (e.g. 9233 = 117 learned pts) but the pin-contact still withheld — consistent with the deck-timing
limiter.

## Form table (on-device MediaPipe vs Ruby; best_effort both sides)
| clip | view (detected) | backswing R/dev/Δ | downswing R/dev/Δ | approach R/dev/Δ |
|---|---|---|---|---|
| IMG_9231 | rear | 0.48 / 0.96 / +0.48 | 0.24 / 0.37 / +0.13 | 2.40 / 1.40 / −1.00 |
| IMG_9235 | down-lane | 0.54 / 0.25 / −0.29 | 0.24 / 0.78 / +0.54 | 2.40 / 1.38 / −1.02 |
| IMG_9239 | rear | 0.51 / 0.82 / +0.31 | 0.25 / 0.34 / +0.09 | 1.60 / 1.55 / −0.05 |
| other 10 | rear / down-lane | — (no swing metric surfaced) | — | — |

**Form coverage 3/13, and the 3 are inaccurate** (backswing/downswing off 0.3–0.5 s). Ruby `setup_s` has no on-device
equivalent. The engine's view classifier labeled these "rear"/"down-lane" (they are shot framings), so form swing
timing is out of its design envelope here — not a form-engine regression, just the wrong clip type for form.

## Takeaways
1. **The honesty gates generalize:** on a brand-new camera setup, the shot engine produced **0 wrong numbers** and
   withheld everything it couldn't measure — exactly the intended behavior. The 3 slo-mo re-renders did NOT yield a
   bogus speed (no bug).
2. **Coverage does not generalize to this framing:** 0/13. These landscape/down-lane clips are a different setup from
   the portrait 22-set; ball tracking + pin-contact both fail. Recovering them is the same open problem (deck-timing /
   tracking), tracked in the pin-contact-classifier plan (`02_RESEARCH/PIN_CONTACT_CLASSIFIER_PLAN.md`).
3. **Form needs the right clips:** these lane-view clips can't drive form timing. To compare form to Ruby we need
   dedicated side/rear close-ups of the bowler (as the form gate's labeled set uses).
4. **No tuning was done on these clips** (held as unseen, per instruction).

---

## Follow-up (2026-11-29): orientation check, capture tiers, rev blind-test, labeling (no engine tuning)

### A. Is the 0/13 an orientation bug? — NO.
The 22-set is 1920×1080 HEVC + a −90 rotation tag (engine rotates to upright, `rot=r90cw`); the 11-28 clips are
1080×1920 h264 upright, no tag (`rot=r0`). Test: re-saved 3 OK 22-clips upright (like 11-28) and rotated 2 11-28
clips into the 22-set format. Result (all withheld, **0 plausible-but-wrong**):
| clip | what | rot | result | vs reference |
|---|---|---|---|---|
| UP8751 / UP8752 / UP8966 | 22-clips re-saved upright (r0) | r0 | withheld | originals measure |
| **CT8751 (control)** | 8751, SAME r90cw, codec-only h264 re-encode | r90cw | **withheld** | original measures 18.13 |
| RT9226 / RT9242 | 11-28 clips rotated into 22-set r90cw format | r90cw | withheld (TRACK_TOO_SPARSE) | upright also withheld |

**The control is the key:** CT8751 keeps the working orientation and only re-encodes HEVC→h264, and it STILL
withholds → the UP drop is a **re-encode artifact, not the `r0` input path**. And RT clips in the exact 22-set
format still withhold → rotation is not a recovery lever. **Conclusion: not an orientation bug; the 11-28
behind-ball-return framing is a genuine detection failure (DECISIONS #3 — must be supported; fix detection, don't
change filming).** Side finding: the engine's tracking is **sensitive to re-encoding** (a clean HEVC clip broke after
an h264 transcode) — relevant because it confounds any transcode-based test (below).

### B. Capture tiers (representative; transcode-confounded)
120 fps `IMG_9233` → 60 fps / 30 fps; 4K30 `IMG_9235` → 1080p. All **withheld (TRACK_TOO_SPARSE), 0 plausible-but-wrong
at every tier**; track points fall with fps (59@60, 31@30) as expected. Native already 0/13, so no tier helps — but
critically **no lower tier introduces a wrong number.** Caveat: these tiers are transcodes, and §A shows re-encoding
alone degrades tracking, so this can't cleanly separate "tier" from "re-encode." A clean tier test needs clips
RECORDED natively at each tier.

### C. Rev blind-test — existing `REV_SENSOR_FACTOR = 1.12`, NOT refit
Rev is measurable only on the **120 fps** clips (4/13; 60 fps / 4K30 / slo-mo → unavailable — rev needs the temporal
resolution). Blind error vs Ruby (dev − Ruby rpm):
| clip | dev rev | Ruby rev | Δ | held-out |
|---|---|---|---|---|
| IMG_9226 | 402.6 | 410 | −7.4 | held-out |
| IMG_9232 | 391.2 | 413 | −21.8 | — |
| IMG_9233 | 384.9 | 413 | −28.1 | — |
| IMG_9242 | 398.6 | 455 | −56.4 | held-out |

**mean |Δ| = 28 rpm, max 56** (non-held-out only, 9232/9233: ~25 rpm). The dev **consistently under-reads** Ruby
(all negative) — a small systematic low bias; **not refit** (per instruction). Ruby rev is best_effort (a wrist
sensor), so this is a cross-check, not ground truth.

### D. Labeled data produced
- **Held-out set** (`validation/heldout_2026-11-28.json`): `IMG_9226/9234/9239/9242` (one per format) — NEVER
  tune/train on these. Training-eligible: the other 9 (slo-mo 9236/37/38 flagged: visual-onset only, retimed fps).
- **Labeler batch** (`validation/label_tasks/ruby_2026-11-28_truth.json`): all 13 clips — foul_cross + first_pin_contact
  (speed truth = foul→first-contact), 5–8 ball centers, pin-deck box; plus form E2/E3/E4/E7/E8 on the 5 120 fps clips.
  Foul/pin hints are empty (the engine withheld all 13, so nothing to pre-fill); form E-event hints pre-filled from the
  on-device form detections. **Estimate: ~45–60 min to label all 13.** Export →
  `validation/labels/ruby_2026-11-28_truth_export.json`.
- The 9 non-held-out clips are queued into the pin-contact classifier training pool
  (`02_RESEARCH/PIN_CONTACT_CLASSIFIER_PLAN.md`).

### F. Codec/bitrate vs framing — codec does NOT explain the 0/13 (report only)
Does h264/bitrate (not framing) cause the 11-28 0/13? **No.**

**(1) Native h264 already measures.** Of the 5 MEASURED 22-set clips, **4 are native h264** (IMG_8752/8963/8966/8967,
bt709, ~16–17 Mbps); only IMG_8751 is HEVC. So the engine's working set is mostly h264 — the codec is demonstrably
fine. The 11-28 clips are also native h264 (bt709, ~25 Mbps, higher bitrate), yet 0/13.

**(2) Per-stage: the 11-28 clips fail at candidate-gating/linking, not segmentation.** Medians, 11-28 (h264) vs the
22-set:
| stage signal | 22-set | 11-28 | reading |
|---|---|---|---|
| frames-with-blobs | 393 | **673** | 11-28 has MORE foreground (decode isn't starving segmentation) |
| candidate frames | 145 | **32** | far fewer blobs pass the ball candidate gates |
| track points | 27.5 | 10 | sparse tracks |
| learned pts | 31.5 | 26 | learned detector comparable |
| reached deck | 10/22 | **0/13** | never reach pin-contact |
More blobs but fewer candidates = a **geometry/framing** signature (behind-ball-return → ball scale/trajectory doesn't
fit the diameter/shape/lane gates tuned on the portrait set). Codec degradation would give FEWER blobs, not more.

**(3) Generation loss ≠ h264.** Re-encoded 3 SDR working clips h264→h264 at high bitrate, then the gate:
| clip | re-encode | result | native original |
|---|---|---|---|
| H264hi_8966 | h264 **29 Mbps** (near-lossless, > native 16.8) | BALL_TRACK_NOT_FOUND, 0 track pts | 8966 → 17.23 |
| H264_25M_8966 | h264 25 Mbps | BALL_TRACK_NOT_FOUND, 0 track pts | 17.23 |
| H264_25M_8752 | h264 25 Mbps | TRACK_TOO_SPARSE, 85 pts | 8752 → 17.59 |
A working clip re-encoded at a bitrate HIGHER than native still breaks → it's **not bitrate and not h264-the-codec**;
it's the ffmpeg re-encode itself (generation loss — the ball-segmentation background-diff is gain/level-sensitive, so
the libx264 output, likely a full↔limited color-range shift, falls outside it). This is the same artifact behind
CT8751 (§A), the tiers (§B), and corrects §A's "re-encode" note: **CT8751 was ALSO HDR** (HLG→8-bit = the DEC-137
tone-map), so §A conflated two effects; the clean statement is here. **Does NOT affect real users** (they upload
native clips, never ffmpeg re-encodes).

**Conclusion:** the 11-28 0/13 is **framing** (behind-ball-return), not codec or bitrate. Native h264 measures;
only ffmpeg re-encodes break — a test-harness artifact, not a product path. No engine change made.

### E. LIVE BUG — the app's HDR→SDR conversion costs coverage on real uploads (report before fixing)
Follow-up to §A (re-encode sensitivity): the production path runs HDR clips through `CaptureProbe.convertToSDR`
(AVAssetExportSession, BT709 videoComposition, HighestQuality) BEFORE analysis. The gate normally analyzes the RAW
clip (skips `convertToSDR`), so the shipped 5/22 coverage is measured on raw clips — including the HLG-HDR IMG_8751.
Ran 3 working clips through the REAL `convertToSDR` (gate `LS_GATE_SDR=1`), then the engine:
| clip | dynamic range | raw clip | via convertToSDR | Δ |
|---|---|---|---|---|
| **IMG_8751** | **HLG HDR** | **18.13 (OK)** | **WITHHELD (TRACK_TOO_SPARSE)** | **lost** |
| IMG_8752 | SDR (bt709) | 17.59 | 17.21 | −0.38 (still OK) |
| IMG_8966 | SDR (bt709) | 17.23 | 17.25 | +0.02 |
**IMG_8751 still TRACKED (119 pts) but the pin-contact/speed stage WITHHELD** — the HLG→BT709 tone-map changes the
deck contrast enough to break the deck-motion changepoint. The SDR clips (709→709, no real tone-map) survived (one
shifted −0.38), so it's the **HDR tone-map**, not the re-encode alone, that's destructive. **Impact: every HDR upload
(iPhone default is HDR) goes through this path, so a shot the engine WOULD measure can be silently withheld.** This is
a coverage bug, distinct from the known `convertToSDR` on-device *crash*. **Reported, not fixed** (per instruction).
Likely directions (to scope next): tone-map that preserves deck luma contrast, or analyze the engine on the raw HDR
frames with an on-the-fly luma conversion instead of a full SDR re-encode (DEC-113 said a bad HDR tone-map broke ball
tracking — this is the deck-motion analogue). 1 HDR clip in the OK set, so this is one clear data point.
