"""V9.15 (2026-12-02): V9.14 with two clips rebuilt at an even pace. The V9.10 / V9.11 rebuilds gave retime.py the phase
that cadence.py prints, but cadence.py labels the doubled step n -> n+1 as (n+1) % 4 and retime.py expects n % 4, so both
came out fast-fast-slow-slow (phase ratios 1.5 1.55 0.43 0.68 and 1.78 1.24 0.47 0.79). Now 0.92-1.06 and 0.99-1.01.
  FAST:       python3 gen/retime.py v915_fast 40 24 1                     (gen/video/v915_fast.mp4 -> v910_fast.mp4)
  type wheel: python3 gen/evenspeed.py v915_type 0 12 420 510 420 860     (gen/video/v915_type.mp4 -> v911_type.mp4)
              the raw clip's own pace swings 0.7-1.2x over every 4 frames rather than dropping one, so it is resampled
              at even motion of the top row of type instead."""
import copy,cut_v914
SHOTS=copy.deepcopy(cut_v914.SHOTS)
TITLES=cut_v914.TITLES;START,END=cut_v914.START,cut_v914.END
CREDIT=cut_v914.CREDIT
def at(k):return next(i for i,s in enumerate(SHOTS) if s['start']==k)
SHOTS[at(279)]['src']='gen/retimed/v915_fast'
SHOTS[at(167)]['src']='gen/retimed/v915_type'
def schedule():
    rows=[]
    for i,s in enumerate(SHOTS):
        b=SHOTS[i+1]['start'] if i+1<len(SHOTS) else END
        rows.append(dict(s,shot=i+1,end=b,frames=b-s['start'],in_seconds=round(s['start']/24,3),out_seconds=round(b/24,3)))
    return rows
