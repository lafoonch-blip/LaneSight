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
