"""Level 2: the reference kinematics of 9.4 and the join rules of 9.6.

The board has no thickness here. Face joins and edge joins between panels of one piece
are verified at the end of every step from the one they take effect in. Slot joins,
joins between pieces and fit placements are recorded but not verified.
"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, Polygon

from .diagnostics import Diagnostic
from .geometry import loop_points
from .model import EdgeRef, Face


def _rot(u, deg):
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    x, y, z = u
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def _p3(p):
    return np.array([p[0], p[1], 0.0])


def hinge_sign(ev, h, parent):
    """s of 9.4: the sign of (u x n) . z_in for the hinge direction u and the outward normal n of the parent."""
    a, b = h.ends()
    u = np.array([b[0] - a[0], b[1] - a[1]])
    u = u / np.linalg.norm(u)
    n = np.array([u[1], -u[0]])
    mid = h.segs[len(h.segs) // 2].point(0.5) if h.curved is False else ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    poly = parent.poly()
    for eps in (10 * ev.tol, 100 * ev.tol, ev.tol):
        inside_minus = poly.contains(Point(mid[0] - n[0] * eps, mid[1] - n[1] * eps))
        inside_plus = poly.contains(Point(mid[0] + n[0] * eps, mid[1] + n[1] * eps))
        if inside_minus != inside_plus:
            if inside_plus:
                n = -n
            break
    z_in = 1.0 if ev.drawn_side == "inside" else -1.0
    cross_z = u[0] * n[1] - u[1] * n[0]
    return (1.0 if cross_z * z_in > 0 else -1.0), a, u


def poses(ev, state, only=None):
    """Position of every panel: name -> (R, t), or None behind a curved hinge."""
    out = {}
    for piece in ev.pieces:
        if piece.name not in ev.fold_trees:
            continue
        base, tree = ev.fold_trees[piece.name]
        out[base.name] = (np.eye(3), np.zeros(3))
        for h, parent, child in tree:
            pp = out.get(parent.name)
            if pp is None or h.curved:
                out[child.name] = None
                continue
            s, a, u = hinge_sign(ev, h, parent)
            rl = _rot((u[0], u[1], 0.0), s * state.get(h.name, 0.0))
            a3 = _p3(a)
            tl = a3 - rl @ a3
            out[child.name] = (pp[0] @ rl, pp[0] @ tl + pp[1])
    return out


def _z_in(ev):
    return np.array([0.0, 0.0, 1.0 if ev.drawn_side == "inside" else -1.0])


def _angle_between(u, v):
    c = abs(float(np.dot(u, v))) / (np.linalg.norm(u) * np.linalg.norm(v))
    return math.degrees(math.acos(min(1.0, c)))


def check_face(ev, a, b, pose, tol):
    pa, pb = pose[a.panel.name], pose[b.panel.name]
    na, nb = pa[0] @ _z_in(ev), pb[0] @ _z_in(ev)
    ang = _angle_between(na, nb)
    m = {"angle": round(ang, 4)}
    if ang > 1.0:
        return False, m, f"the panels are not parallel ({ang:.2f} degrees apart)"
    same = a.side == b.side
    d = float(np.dot(na, nb))
    pts_b = [pb[0] @ _p3(p) + pb[1] for p in loop_points(b.panel.outline, 0.05)]
    local = [pa[0].T @ (q - pa[1]) for q in pts_b]
    dist = max(abs(float(q[2])) for q in local)
    centre = sum(abs(float(q[2])) for q in local) / len(local)
    m["distance"] = round(centre, 4)
    poly = Polygon([(float(q[0]), float(q[1])) for q in local])
    if not poly.is_valid:
        poly = poly.buffer(0)
    overlap = a.panel.poly().intersection(poly).area
    m["overlap"] = round(overlap, 3)
    if (d > 0) == same:
        want = "opposite" if same else "equal"
        return False, m, (f"the inside normals must be {want} for `{a.side}` to `{b.side}`; the faces named do not "
                          "lie against each other")
    if centre > tol:
        return False, m, f"the planes are {centre:.3f} mm apart, more than the tolerance {tol:g} mm"
    if overlap <= tol * tol:
        return False, m, "the panels do not overlap"
    return True, m, ""


def check_edge(ev, a, b, pose, tol):
    def ends(e):
        r, t = pose[e.panel.name]
        return r @ _p3(e.start) + t, r @ _p3(e.end) + t
    a0, a1 = ends(a)
    b0, b1 = ends(b)
    la, lb = np.linalg.norm(a1 - a0), np.linalg.norm(b1 - b0)
    ang = _angle_between(a1 - a0, b1 - b0)
    m = {"angle": round(ang, 4)}
    if ang > 1.0:
        return False, m, f"the edges are not parallel ({ang:.2f} degrees apart)"
    (s0, s1), (l0, l1) = ((a0, a1), (b0, b1)) if la <= lb else ((b0, b1), (a0, a1))
    u = (l1 - l0) / np.linalg.norm(l1 - l0)
    dist = max(float(np.linalg.norm((p - l0) - np.dot(p - l0, u) * u)) for p in (s0, s1))
    m["distance"] = round(dist, 4)
    ts = sorted([float(np.dot(s0 - l0, u)), float(np.dot(s1 - l0, u))])
    overlap = min(ts[1], float(np.linalg.norm(l1 - l0))) - max(ts[0], 0.0)
    m["overlap"] = round(max(overlap, 0.0), 4)
    if dist > tol:
        return False, m, f"the edges are {dist:.3f} mm apart, more than the tolerance {tol:g} mm"
    if overlap <= min(la, lb) / 2:
        return False, m, f"the edges overlap over {max(overlap, 0):.3f} mm, not more than half the shorter one"
    return True, m, ""


def verify(ev, out, joins, states, bases, closing, tol, node):
    n_steps = len(out["steps"])
    pose_at = {}

    def pose(k):
        if k not in pose_at:
            pose_at[k] = poses(ev, states[max(0, min(k, len(states)) - 1)] if n_steps else states[0])
        return pose_at[k]

    # closing hinges: the stated angle must be the one the tree gives (E420)
    for k, step in enumerate(out["steps"], 1):
        for f in step["folds"]:
            if not f.get("closing"):
                continue
            h = ev.hinges[f["hinge"]]
            ps = pose(k)
            pa, pb = ps.get(h.a.name), ps.get(h.b.name)
            if pa is None or pb is None or h.curved:
                continue
            s, a, u = hinge_sign(ev, h, h.a)
            rl = _rot((u[0], u[1], 0.0), s * f["angle"])
            a3 = _p3(a)
            want_r, want_t = pa[0] @ rl, pa[0] @ (a3 - rl @ a3) + pa[1]
            dev = max(float(np.linalg.norm((want_r @ _p3(p) + want_t) - (pb[0] @ _p3(p) + pb[1])))
                      for p in loop_points(h.b.outline, 0.5))
            if dev > tol:
                ev.diags.append(Diagnostic(
                    "E420", f"closing hinge `{h.name}` does not reach {f['angle']:g}deg at the end of step {k}: "
                    f"panel `{h.b.name}` is {dev:.3f} mm from where that angle puts it", node,
                    entities=[h.name], values={"deviation": round(dev, 4), "step": k}))
                ev.failed = True

    for j in joins:
        a, b = j["_operands"]
        jt = j["_tol"] if j["_tol"] is not None else tol
        if j["form"] == "slot":
            ev.warn("X-UNVERIFIED", f"join `{j['name']}`: slot joins are recorded, not verified, by this processor",
                    j["_node"])
            continue
        if a.panel.piece is not b.panel.piece:
            ev.warn("X-UNVERIFIED", f"join `{j['name']}` is between two pieces; fit placements are not computed by "
                    "this processor, so it is not verified", j["_node"])
            continue
        first = max(j["after_step"], 1) if n_steps else 0
        last = n_steps
        reported = False
        result = None
        for k in range(first, last + 1):
            ps = pose(k)
            if ps.get(a.panel.name) is None or ps.get(b.panel.name) is None:
                ev.warn("W423", f"join `{j['name']}` is not verified: one of its panels hangs behind a curved hinge",
                        j["_node"])
                result = None
                break
            ok, measured, why = (check_face if isinstance(a, Face) else check_edge)(ev, a, b, ps, jt)
            result = (ok, measured)
            if not ok and not reported:
                reported = True
                ev.diags.append(Diagnostic(
                    "E421", f"join `{j['name']}` does not hold at the end of step {k}: {why}", j["_node"],
                    entities=[a.panel.name, b.panel.name], values=dict(measured, step=k, tolerance=jt)))
                ev.failed = True
        if result is not None:
            j["verified"] = bool(result[0]) and not reported
            j["measured"] = result[1]
