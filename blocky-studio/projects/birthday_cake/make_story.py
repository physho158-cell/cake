"""Rebuilds birthday_cake story.json in the skill's measured style.

Reads story_v1.json (the original 30-shot story) and writes story.json with:
 - shots split to a mean of about 1.46 s (the target's pacing: 40 cuts/min)
 - a real push-in on every shot, alternating medium / close / wide framings,
   a whip pan where the set changes and a shake on every "hit"
 - walking crowds behind the subject in every outdoor shot (frame fill + motion)
 - day shots get haze and bloom; the night gets brighter and less red
   (luma 77 -> closer to 101, warmth 2.56 -> closer to 1.71)
usage: python projects/birthday_cake/make_story.py   (run from the studio folder)
"""
import json, os, math, copy, sys

HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))["words"]
fr = lambda i: round(W[i]["t"] * 30)
T = [w["t"] for w in W]
END = 134.5                      # the finished video's length in seconds
TARGET_SHOT = 1.46               # target profile: shot_mean 1.457 s

v1 = json.load(open(os.path.join(HERE, "story_v1.json"), encoding="utf-8"))
orig = v1["shots"]
shots = []

# ---------------------------------------------------------------- looks
DAY_FOG = {"color": "#dbe7f7", "density": 0.004}
DAY_POST = {"toneMapping": "none", "exposure": 1.06,
            "bloom": {"strength": 0.3, "radius": 0.7, "threshold": 0.92},
            "grade": {"saturation": 1.0, "contrast": 1.0, "lift": [0, 0, 0], "gain": [1, 1, 1], "gamma": 1, "vignette": 0}}
# NIGHT_EMBER, brighter and de-reddened: exposure up, bloom down, warm gain neutralised
NIGHT_LOOK = {
    "sky": {"top": "#2a1a1a", "horizon": "#6f433a", "gradientHeight": 0.5, "haze": "#6f453c",
            "hazeHeight": 0.03, "cloudLight": "#6f433a", "cloudDark": "#2c1b19",
            "cloudCover": 0.2, "cloudScale": 1, "cloudSeed": 3},
    "fog": {"color": "#4c342e", "density": 0.0035},
    "lights": {"hemi": {"sky": "#9d7a70", "ground": "#38241e", "intensity": 1.45},
               "key": {"color": "#ffd9c4", "intensity": 3.0, "from": [-0.35, 0.6, 0.8], "shadow": True}},
    "post": {"toneMapping": "none", "exposure": 1.22,
             "bloom": {"strength": 0.35, "radius": 0.8, "threshold": 0.92},
             "ao": {"radius": 1.5, "intensity": 1},
             "grade": {"saturation": 0.97, "contrast": 1.0, "lift": [0, 0, 0], "gain": [1.02, 0.99, 0.97], "gamma": 1, "vignette": 0}}}

def apply_look(shot, look):
    if look.startswith("DAY"):
        shot.setdefault("lookOverrides", {}).update({"fog": dict(DAY_FOG), "post": dict(DAY_POST)})
    elif look == "NIGHT_EMBER":
        shot["lookOverrides"] = dict(NIGHT_LOOK)     # complete groups (reel.ts shallow-merges)
    return shot

# ---------------------------------------------------------------- camera
def cam(target, frm, push=0.2, whip=None, shake=None, fov=47):
    t = list(target); p0 = list(frm)
    near = math.dist(p0, t) < 9.5                   # close-ups barely push so the head stays framed
    p1 = [p0[i] + (t[i] - p0[i]) * (min(push, 0.05) if near else push * 1.3) for i in range(3)]
    p1[0] += 0.9 * (1 if p0[0] >= t[0] else -1) * (-1 if len(shots) % 2 else 1)   # alternating drift
    keys = []
    if whip: keys += [{"f": -1, "pos": p0, "target": [t[0] + whip, t[1], t[2]]},
                      {"f": 4, "pos": p0, "target": t, "ease": "easeOutCubic"}]
    else: keys += [{"u": 0, "pos": p0, "target": t}]
    keys += [{"u": 1, "pos": p1, "target": t, "ease": "linear"}]
    c = {"fov": fov, "keys": keys}
    if shake: c["shake"] = shake
    return c

def recipe(kind, tx, ty, tz, fov, push=0.22, whip=None, shake=None):
    if kind == "close":   frm, tgt = [tx + 1.6, ty + 0.9, tz + 8.0], [tx, ty + 0.8, tz]
    elif kind == "wide":  frm, tgt = [tx + 7, 9.0, tz + 26], [tx, ty + 1.5, tz]
    else:                 frm, tgt = [tx + 3.0, 4.4, tz + 11.5], [tx, ty, tz]      # med
    return cam(tgt, frm, push=push, whip=whip, shake=shake, fov=fov)

IMPACT = lambda f=0: [{"f0": f, "f1": f + 10, "ampDeg": [0.5, 0.5], "mode": "alt", "decay": 0.75}]

def sample_path(keys, u):
    """linear sample of a camera path at u in (0, 1)"""
    ks = sorted(keys, key=lambda k: k.get("u", 0))
    if u <= ks[0].get("u", 0): return list(ks[0]["pos"]), list(ks[0]["target"])
    if u >= ks[-1].get("u", 1): return list(ks[-1]["pos"]), list(ks[-1]["target"])
    for i in range(len(ks) - 1):
        a, b = ks[i], ks[i + 1]
        ua, ub = a.get("u", 0), b.get("u", 1)
        if ua <= u <= ub:
            t = (u - ua) / (ub - ua) if ub > ua else 0
            pos = [a["pos"][d] + (b["pos"][d] - a["pos"][d]) * t for d in range(3)]
            tgt = [a["target"][d] + (b["target"][d] - a["target"][d]) * t for d in range(3)]
            return pos, tgt
    return list(ks[-1]["pos"]), list(ks[-1]["target"])

# ---------------------------------------------------------------- crowds
def crowds_for(set_id, mood="calm", cheer=0.0, seed=1):
    if set_id == "kitchen":
        return []
    w = dict(mood=mood, walk=0.5, walkDir=0, bothWays=True)
    return [
        {"palette": "water", "count": 30, "area": [-12, -66, 16, -22], "facing": 0, "seed": seed, **w},
        {"palette": "fire", "count": 22, "area": [-12, -58, 16, -14], "facing": 0, "cheer": cheer, "seed": seed + 7, **w},
        {"palette": "fire", "count": 5, "area": [9, -16, 15, -4], "facing": -50, "cheer": cheer, "seed": seed + 3},
    ]

def mood_for(shot_id, cheer_ids):
    if shot_id in cheer_ids: return "calm", 0.35
    if any(k in shot_id for k in ("panic", "fail", "forget", "warning")): return "worried", 0.0
    return "calm", 0.0

# ---------------------------------------------------------------- splits
cues = [s["cue"] for s in orig]
bounds = cues + [len(W)]
cheer_ids = {s["id"] for s in orig if "share" in s["id"] or "blow" in s["id"]}

def quantile(q):
    """inverse CDF of the target's shot_hist (bins 0, .5, 1, 1.5, 2, 3, inf)"""
    edges = [0, 0.5, 1, 1.5, 2, 3, 8]
    hist = [0.11904761904761904, 0.21428571428571427, 0.2619047619047619,
            0.09523809523809523, 0.23809523809523808, 0.07142857142857142]
    cum = 0.0
    for i, h in enumerate(hist):
        if q <= cum + h:
            frac = (q - cum) / h if h else 0
            return edges[i] + frac * (edges[i + 1] - edges[i])
        cum += h
    return edges[-1]

def split_range(c0, c1, t0, t1):
    """word indices starting this shot's sub-shots, ending at c1;
    sub-durations follow the target's length distribution, scaled to the shot"""
    d = t1 - t0
    k = max(1, round(d / TARGET_SHOT))
    raw = [quantile((j + 0.5) / k) for j in range(k)]
    scale = d / sum(raw)
    raw = [x * scale for x in raw]
    out = [c0]
    acc = t0
    for want in raw[:-1]:
        acc += want
        cand = list(range(out[-1] + 1, c1))
        if not cand: break
        out.append(min(cand, key=lambda i: (abs(T[i] - acc), i)))
    if out[-1] != c1: out.append(c1)
    return out

# ---------------------------------------------------------------- build
n = 0
for si, o in enumerate(orig):
    c0 = o["cue"]
    c1 = bounds[si + 1]
    t0 = T[c0] if c0 < len(T) else END
    t1 = T[c1] if c1 < len(T) else END
    subs = split_range(c0, c1, t0, t1)
    prev_set = orig[si - 1]["set"] if si else None
    scene_change = o["set"] != prev_set
    tgt = o["camera"]["keys"][0]["target"]
    tx, ty, tz = tgt[0], tgt[1], tgt[2]
    fov = o["camera"].get("fov", 47)
    keep_cam = abs(o["camera"]["keys"][-1]["pos"][0] - o["camera"]["keys"][0]["pos"][0]) + \
               abs(o["camera"]["keys"][-1]["pos"][2] - o["camera"]["keys"][0]["pos"][2]) > 20   # aerial etc.
    mood, cheer = mood_for(o["id"], cheer_ids)
    for j in range(len(subs) - 1):
        s0, s1 = subs[j], subs[j + 1]
        n += 1
        s = {"id": f"{o['id']}_{j}", "cue": s0}
        for k in ("set", "setParams", "look", "shadow"):
            if k in o: s[k] = copy.deepcopy(o[k])
        apply_look(s, s.get("look", ""))
        if j == 0 and "lookOverrides" in o and not s.get("lookOverrides"):
            s["lookOverrides"] = copy.deepcopy(o["lookOverrides"])
        elif j > 0 and "lookOverrides" in o and o.get("look", "").startswith("INTERIOR"):
            s["lookOverrides"] = copy.deepcopy(o["lookOverrides"])
        # actors: remap local timings into this sub-shot
        a0 = fr(s0)
        a1 = fr(s1) if s1 < len(W) else round(END * 30)
        oa0 = fr(c0)
        acts = []
        for a in o.get("actors", []):
            a = copy.deepcopy(a)
            faces = []
            for f in a.get("faces", []):
                loc = (oa0 + f["f"]) - a0 if "f" in f else None
                if loc is None: faces.append(f)                    # word-based: keep
                elif loc >= 0: faces.append({"f": loc, "v": f["v"]})
            base = next((f["v"] for f in reversed(a.get("faces", [])) if "f" in f and (oa0 + f["f"]) <= a0), None)
            if base and not any(f.get("f") == 0 for f in faces):
                faces.insert(0, {"f": 0, "v": base})
            if faces: a["faces"] = faces
            clips = []
            for c in a.get("clips", []):
                if "word" in c: clips.append(copy.deepcopy(c))
                else:
                    c = copy.deepcopy(c); c["at"] = (oa0 + c["at"]) - a0; clips.append(c)
            if clips: a["clips"] = clips
            acts.append(a)
        if acts: s["actors"] = acts
        # vfx: static furniture rides in every sub-shot
        if o.get("vfx"): s["vfx"] = copy.deepcopy(o["vfx"])
        # crowds: fill the frame behind the subject
        cr = crowds_for(o.get("set", ""), mood, cheer, seed=1 + n)
        if cr: s["crowds"] = cr
        # camera
        if keep_cam:            # the fly-over continues where it was: sample its path for this slice
            lo, hi = j / (len(subs) - 1), (j + 1) / (len(subs) - 1)
            p0, t_0 = sample_path(o["camera"]["keys"], lo)
            p1, t_1 = sample_path(o["camera"]["keys"], hi)
            s["camera"] = {"fov": fov, "keys": [{"u": 0, "pos": p0, "target": t_0},
                                                {"u": 1, "pos": p1, "target": t_1, "ease": "linear"}]}
        else:
            kind = ("med", "close", "med", "wide")[n % 4]
            whip = -9 if (j == 0 and scene_change and si > 0) else None
            shake = IMPACT(0) if (j == 0 and o.get("sound") == "hit") else None
            s["camera"] = recipe(kind, tx, ty, tz, fov, push=0.24 if kind != "close" else 0.05,
                                 whip=whip, shake=shake)
        # sound + sfx
        if j == 0 and o.get("sound"): s["sound"] = o["sound"]
        elif j == 0 and scene_change and si > 0: s["sound"] = "whoosh"
        sfx = []
        for x in o.get("sfx", []):
            if x.get("dur") == "shot":                        # ambience loops through the whole scene
                y = dict(x); y["at"] = 0; sfx.append(y); continue
            if "word" in x:
                if s0 <= x["word"] < s1: sfx.append(copy.deepcopy(x))
            else:
                abs_f = oa0 + x.get("at", 0)
                if a0 <= abs_f < a1: sfx.append({**x, "at": abs_f - a0})
        if sfx: s["sfx"] = sfx
        shots.append(s)

story = {"audio": v1["audio"], "names": v1["names"], "sfx": v1.get("sfx", []), "shots": shots}
json.dump(story, open(os.path.join(HERE, "story.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- stats
lens = [(T[shots[i + 1]["cue"]] if shots[i + 1]["cue"] < len(T) else END) - T[shots[i]["cue"]]
        for i in range(len(shots) - 1)]
lens += [END - T[shots[-1]["cue"]]]
import statistics
bins = [0, 0.5, 1, 1.5, 2, 3, 99]
hist = [sum(1 for x in lens if bins[i] <= x < bins[i + 1]) / len(lens) for i in range(6)]
print(f"shots: {len(shots)}  mean {statistics.mean(lens):.2f} s  median {statistics.median(lens):.2f} s  "
      f"cuts/min {(len(shots) - 1) / (END / 60):.1f}")
print("shot_hist:", [round(h, 3) for h in hist])
print("target    : [0.119, 0.214, 0.262, 0.095, 0.238, 0.071]")
