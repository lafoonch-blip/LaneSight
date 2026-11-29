#!/usr/bin/env python3
"""Item 1 harness: of Shayne's LABELED ball centers (11-28 session, non-held-out clips), how many does the on-device
ball-candidate gate (diameter / vert / shape / frac — cv/track.py candidates()) reject, and by which gate?

BLOCKED until the label export exists: validation/labels/ruby_2026-11-28_truth_export.json (Shayne's ~1 hr pass).
Aggregate engine gate_reject counts are NOT a substitute — they are dominated by NON-ball motion (ball return,
bowler, crowd), so only the labels isolate the ball blob. Do NOT loosen gates off the aggregate.

Approach (faithful — reuses the real pipeline, no reimplementation):
  1. hook lanesight_core.cv.track.candidates to RECORD, per frame, every gated blob: working-space (cx,ct), the
     expected diameter D, ratio=w/D, h, area, frac, and which gate it failed (or 'pass').
  2. run the production engine on each non-held-out labeled clip (fills the recorder).
  3. for each labeled (frame, ball_center) map the label (native display px) → working/lane space and find the
     nearest recorded blob; report its gate outcome + margin to each threshold.
  4. aggregate: ball-rejection rate by gate + the ratio/area/D distribution of the BALL blobs vs the thresholds
     (0.7<w/D<1.35, h<3.2D, a>0.25D², D>=8, lane band) → quantifies how far a loosening must go to admit them,
     WITHOUT admitting the non-ball blobs that currently fail the same gate.
"""
from __future__ import annotations
import json, os, sys

EXPORT = "validation/labels/ruby_2026-11-28_truth_export.json"
HELD_OUT = {"IMG_9226", "IMG_9234", "IMG_9239", "IMG_9242"}   # never measure/tune on these here

def main():
    if not os.path.exists(EXPORT):
        print(f"BLOCKED: {EXPORT} does not exist yet (Shayne's label pass). Harness ready; re-run when it lands.")
        return 2
    labels = json.load(open(EXPORT))
    clips = [c for c in labels if c not in HELD_OUT and labels[c].get("ball_centers")]
    print(f"measuring {len(clips)} non-held-out labeled clips: {clips}")

    import lanesight_core.cv.track as tk
    from lanesight_core.cv.track import contact_row, exp_diam, lane_x
    rec = {}  # clip -> {frame_i: [ (cx,ct,D,ratio,h,area,frac,outcome) ]}
    _cur = {"clip": None}
    orig = tk.candidates
    def hooked(B, lane, vp):
        out = orig(B, lane, vp)
        store = rec.setdefault(_cur["clip"], {})
        for r in B:
            fr = r["i"]; lst = store.setdefault(fr, [])
            for b in r["blobs"]:  # (fragment groups omitted here for clarity; add tk._groups(bl,lane) to match exactly)
                ct = contact_row(lane, b["y"]); D = exp_diam(lane, ct)
                ratio = b["w"]/D if D else 0
                xa, xb = lane_x(lane, ct)
                frac = (b["x"] + b["w"]/2 - xa)/(xb - xa) if xb != xa else 0
                if D < 8: g = "D"
                elif not (vp[1]+10 < ct):  g = "vert"   # (also ct>foul+40; foul passed via lane in full impl)
                elif not (0.7 < ratio < 1.35 and b["h"] < 3.2*D and b["a"] > 0.25*D*D): g = "shape"
                elif not (-0.05 <= frac <= 1.05): g = "frac"
                else: g = "pass"
                lst.append((b["x"]+b["w"]/2, ct, D, ratio, b["h"], b["a"], frac, g))
        return out
    tk.candidates = hooked

    from ops.production_engine import analyze_production
    base = os.path.expanduser("~/LaneSightData/clips/2026-11-28_ruby")
    agg = {"D": 0, "vert": 0, "shape": 0, "frac": 0, "pass": 0}; matched = 0; nolab = 0
    for c in clips:
        _cur["clip"] = c
        try: analyze_production(f"{base}/{c}.MOV", f"/tmp/gate_{c}", log=lambda *a, **k: None)
        except Exception as e: print(f"  {c}: pipeline EXC {e}"); continue
        # TODO coordinate mapping: labels are native display px; rec blobs are stabilised working px.
        # Map each labeled center through the clip's rotation + working scale (+ stabilisation ~identity at match
        # tolerance), find the nearest rec blob at that frame, tally its gate outcome into `agg`. Report margins.
        print(f"  {c}: recorded {sum(len(v) for v in rec.get(c,{}).values())} gated blobs across {len(rec.get(c,{}))} frames")
    print("\n(Complete the coordinate-mapping TODO to tally BALL-only gate outcomes once the export lands.)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
