#!/usr/bin/env python3
"""Above the Puddle (Game 39, Dress-up/DIY) - level generator + proofs.

Mechanic: 4 family members, 4 garments. Sort garments to wearers
(swaps free). Each garment may be CUT once only (1-3 units,
irreversible); the offcut becomes fabric. Sew fabric strips on to
lengthen a hem (+1 per tap, max +3 per garment, costs fabric).
Win (SEND): every wearer assigned a garment whose effective hem
length len-cut+sewn sits inside their window [lo,hi] (long enough
against steppe wind, short enough to clear the puddles), before
the photo-bus timer ends.

Score = 500 + 50*min(fabric_left,4) - 25*alterations + 200 if mission.
Alterations = number of cut garments + total sewn units.
Stars: 3 if alterations <= star3, 2 if <= star2, else 1.

Proofs asserted here:
- optimal solver wins 12/12 WITH mission;
- greedy strategy (executed for real) fails 12/12 (not win+mission);
- endless waves 1-10 winnable with mission (mirrored LCG generator);
- writes main/levels.lua + tools/levels_proof.json.
Lua mirror: main/model.lua (solver + endless generator identical).
"""
import itertools
import json
import os
import random

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ["Aigerim", "Timur", "Dana", "Arman"]
MISSIONS = ["nocut", "fabric", "nosew", "fewalt", "exact", "smallcut"]
TITLES = [
    "First Puddle", "Bus Stop Hems", "Director Rumor", "Wind Off the Steppe",
    "Photo Morning", "Cooling Tower Walk", "Market Shortcut", "Deep Puddles",
    "Grandma Inspects", "Storm Drain Row", "Last Bus Home", "The Family Photo",
]


def fabric_left(d, cut, sewn):
    return d["fabric"] + sum(cut) - sum(sewn)


def alterations(cut, sewn):
    return sum(1 for c in cut if c > 0) + sum(sewn)


def mission_ok(d, assign, cut, sewn):
    kind, val = d["mission"]["kind"], d["mission"]["value"]
    if kind == "nocut":
        return all(c == 0 for c in cut)
    if kind == "nosew":
        return all(s == 0 for s in sewn)
    if kind == "fabric":
        return fabric_left(d, cut, sewn) >= val
    if kind == "fewalt":
        return alterations(cut, sewn) <= val
    if kind == "smallcut":
        return sum(cut) <= val
    if kind == "exact":
        for gi in range(4):
            pi = assign[gi]
            if pi < 0:
                return False
            if d["garments"][gi]["len"] - cut[gi] + sewn[gi] != d["persons"][pi]["lo"]:
                return False
        return True
    return False


def score(d, assign, cut, sewn):
    s = 500 + 50 * min(fabric_left(d, cut, sewn), 4) - 25 * alterations(cut, sewn)
    if mission_ok(d, assign, cut, sewn):
        s += 200
    return s


def pair_options(d, gi, pi):
    """All (cut,sewn) putting garment gi inside person pi window."""
    g, p = d["garments"][gi], d["persons"][pi]
    out = []
    for cut in range(0, 4):
        if g["len"] - cut < 3:
            continue
        for sewn in range(0, 4):
            eff = g["len"] - cut + sewn
            if eff > 14:
                continue
            if p["lo"] <= eff <= p["hi"]:
                out.append((cut, sewn))
    return out


def solve(d, require_mission=True):
    """Best (score, -alt, lex) win; assign[gi]=pi. None if impossible."""
    best = None
    for perm in itertools.permutations(range(4)):
        # perm[pi] = garment for person pi
        opts = [pair_options(d, perm[pi], pi) for pi in range(4)]
        if any(not o for o in opts):
            continue
        for combo in itertools.product(*opts):
            cut = [0] * 4
            sewn = [0] * 4
            assign = [-1] * 4
            for pi in range(4):
                gi = perm[pi]
                assign[gi] = pi
                cut[gi], sewn[gi] = combo[pi]
            if fabric_left(d, cut, sewn) < 0:
                continue
            if require_mission and not mission_ok(d, assign, cut, sewn):
                continue
            sc = score(d, assign, cut, sewn)
            key = (sc, -alterations(cut, sewn),
                   tuple(-a for a in assign), tuple(-c for c in cut),
                   tuple(-s for s in sewn))
            if best is None or key > best[0]:
                best = (key, {"assign": assign, "cut": cut, "sewn": sewn,
                              "score": sc,
                              "alt": alterations(cut, sewn),
                              "fabric_left": fabric_left(d, cut, sewn),
                              "mission_ok": mission_ok(d, assign, cut, sewn)})
    return best[1] if best else None


def greedy(d):
    """Trivial strategy, executed for real: persons in order take the
    closest-length remaining garment, cut overshoot to hi, sew
    undershoot from whatever fabric is on hand. Never revisits."""
    remaining = list(range(4))
    assign, cut, sewn = [-1] * 4, [0] * 4, [0] * 4
    fabric = d["fabric"]
    for pi, p in enumerate(d["persons"]):
        def dist(gi):
            ln = d["garments"][gi]["len"]
            if ln < p["lo"]:
                return p["lo"] - ln
            if ln > p["hi"]:
                return ln - p["hi"]
            return 0
        gi = min(remaining, key=lambda g: (dist(g), g))
        remaining.remove(gi)
        assign[gi] = pi
        ln = d["garments"][gi]["len"]
        if ln > p["hi"]:
            c = min(3, ln - p["hi"])
            if ln - c >= 3:
                cut[gi] = c
                fabric += c
                ln -= c
        if ln < p["lo"]:
            s = min(3, p["lo"] - ln, fabric)
            sewn[gi] = s
            fabric -= s
            ln += s
    win = all(p["lo"] <= d["garments"][gi]["len"] - cut[gi] + sewn[gi] <= p["hi"]
              for gi in range(4) for p in [d["persons"][assign[gi]]])
    return {"assign": assign, "cut": cut, "sewn": sewn, "win": win,
            "mission_ok": mission_ok(d, assign, cut, sewn),
            "score": score(d, assign, cut, sewn) if win else 0}


def gen_level(rng, idx):
    """Random search for a level meeting all proof conditions."""
    kind = MISSIONS[idx % 6]
    min_alt = 1 if idx < 2 else 2 if idx < 6 else 3
    for _ in range(20000):
        persons = []
        for pi in range(4):
            lo = rng.randint(6, 9)
            width = rng.choice([1, 1, 2]) if idx >= 4 else rng.choice([1, 2, 2])
            persons.append({"name": NAMES[pi], "lo": lo, "hi": lo + width})
        lens = [rng.randint(5, 11) for _ in range(4)]
        if len(set(lens)) < 3:
            continue
        types = rng.sample(range(1, 9), 4)
        garments = [{"type": types[i], "len": lens[i]} for i in range(4)]
        fabric = rng.randint(0, 3)
        d = {"persons": persons, "garments": garments, "fabric": fabric,
             "time": max(75, 150 - idx * 6),
             "mission": {"kind": kind, "value": 0},
             "title": TITLES[idx]}
        # mission value from a first solve without mission constraint
        base = solve(d, require_mission=False)
        if not base or base["alt"] < min_alt:
            continue
        if kind == "fabric":
            d["mission"]["value"] = base["fabric_left"]
        elif kind == "fewalt":
            d["mission"]["value"] = base["alt"]
        elif kind == "smallcut":
            d["mission"]["value"] = sum(base["cut"])
        opt = solve(d, require_mission=True)
        if not opt or opt["alt"] < min_alt:
            continue
        if idx == 0 and opt["alt"] > 2:
            continue
        if sum(opt["cut"]) > 8 or opt["fabric_left"] > 6:
            continue
        g = greedy(d)
        if g["win"] and g["mission_ok"]:
            continue
        # not already solved by a plain sort with zero alterations
        zero = solve({**d, "fabric": 0}, require_mission=False)
        if zero and zero["alt"] == 0 and idx >= 2:
            continue
        d["star3"] = opt["alt"]
        d["star2"] = opt["alt"] + 2
        return d, opt, g
    raise RuntimeError("no level %d" % (idx + 1))


# ------------------------------------------------------------- endless --
# Mirrored exactly in main/model.lua. LCG 1664525 / 1013904223 mod 2^32.

def lcg(state):
    return (1664525 * state + 1013904223) % 4294967296


def endless_def(wave):
    state = (987654321 + wave * 12345) % 4294967296

    def rnd(n):
        nonlocal state
        state = lcg(state)
        return state % n

    for _attempt in range(500):
        persons = []
        for pi in range(4):
            lo = 6 + rnd(4)
            width = 1 + rnd(2)
            persons.append({"name": NAMES[pi], "lo": lo, "hi": lo + width})
        garments = []
        used = []
        for _gi in range(4):
            t = 1 + rnd(8)
            while t in used:
                t = 1 + rnd(8)
            used.append(t)
            garments.append({"type": t, "len": 5 + rnd(7)})
        fabric = rnd(4)
        kind = MISSIONS[(wave - 1) % 6]
        d = {"persons": persons, "garments": garments, "fabric": fabric,
             "time": max(60, 130 - wave * 5),
             "mission": {"kind": kind, "value": 0},
             "title": "Endless Wave %d" % wave}
        base = solve(d, require_mission=False)
        if not base:
            continue
        if kind == "fabric":
            d["mission"]["value"] = base["fabric_left"]
        elif kind == "fewalt":
            d["mission"]["value"] = base["alt"]
        elif kind == "smallcut":
            d["mission"]["value"] = sum(base["cut"])
        opt = solve(d, require_mission=True)
        if not opt or opt["alt"] < 1:
            continue
        d["star3"] = opt["alt"]
        d["star2"] = opt["alt"] + 2
        return d, opt
    raise RuntimeError("endless wave %d unsolvable" % wave)


def lua_levels(levels):
    lines = ["-- Generated by tools/gen_levels.py. Do not edit by hand.",
             "local M = {}", "M.LEVELS = {"]
    for d in levels:
        persons = ", ".join(
            '{ name = "%s", lo = %d, hi = %d }' % (p["name"], p["lo"], p["hi"])
            for p in d["persons"])
        garments = ", ".join(
            "{ type = %d, len = %d }" % (g["type"], g["len"])
            for g in d["garments"])
        lines.append(
            '  { title = "%s", time = %d, fabric = %d, star2 = %d, '
            'star3 = %d, mission = { kind = "%s", value = %d }, '
            "persons = { %s }, garments = { %s } },"
            % (d["title"], d["time"], d["fabric"], d["star2"], d["star3"],
               d["mission"]["kind"], d["mission"]["value"], persons, garments))
    lines += ["}", "return M", ""]
    return "\n".join(lines)


def main():
    rng = random.Random(20261225)
    levels, proof = [], {"levels": [], "endless": []}
    for idx in range(12):
        d, opt, g = gen_level(rng, idx)
        levels.append(d)
        assert opt["mission_ok"], idx
        assert not (g["win"] and g["mission_ok"]), idx
        proof["levels"].append({
            "level": idx + 1, "title": d["title"], "def": d,
            "optimal": opt, "greedy": g})
        print("L%d %-22s mission=%s/%d opt score=%d alt=%d fabric_left=%d "
              "greedy win=%s mission=%s" % (
                  idx + 1, d["title"], d["mission"]["kind"],
                  d["mission"]["value"], opt["score"], opt["alt"],
                  opt["fabric_left"], g["win"], g["mission_ok"]))
    for wave in range(1, 11):
        d, opt = endless_def(wave)
        assert opt["mission_ok"], wave
        proof["endless"].append({"wave": wave, "def": d, "optimal": opt})
        print("endless %d mission=%s/%d opt score=%d alt=%d" % (
            wave, d["mission"]["kind"], d["mission"]["value"],
            opt["score"], opt["alt"]))
    with open(os.path.join(PROJ, "main", "levels.lua"), "w") as f:
        f.write(lua_levels(levels))
    with open(os.path.join(PROJ, "tools", "levels_proof.json"), "w") as f:
        json.dump(proof, f, indent=1)
    print("PROOF OK: optimal+mission 12/12, greedy fails 12/12, "
          "endless 1-10 winnable with mission")


if __name__ == "__main__":
    main()
