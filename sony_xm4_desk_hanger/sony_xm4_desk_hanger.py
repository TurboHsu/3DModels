"""Sony WH-1000XM4 Desk Clip Headphone Hanger (29.3mm Desk, PETG, Support-Free)."""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Axis,
    Box,
    Circle,
    Face,
    Kind,
    Location,
    Part,
    Plane,
    Polygon,
    Rectangle,
    Wire,
    extrude,
    loft,
    offset,
    revolve,
)

# ============================================================================
# Default Parameters (units: mm)
# ============================================================================
PARAMS: dict[str, Any] = {
    # Desk & Clamp
    "desk_thickness": 29.3,
    "clamp_preload": 0.7,
    "clamp_back_clear": 0.15,
    "top_arm_len": 46.0,
    "bot_arm_len": 44.0,
    "top_arm_root_t": 7.5,
    "top_arm_tip_t": 4.5,
    "bot_arm_root_t": 9.0,
    "bot_arm_tip_t": 5.5,
    "spine_t": 9.5,
    # Headphone Cradle (Sony WH-1000XM4)
    "hanger_width": 34.0,
    "cradle_flat_len": 34.0,
    "cradle_drop": 11.0,
    "hook_arm_t": 7.2,
    "back_fillet_r": 11.0,
    "lip_height": 12.0,
    "arch_radius": 85.0,
    # Printability & Aesthetics
    "edge_chamfer": 0.8,
    "corner_relief_r": 1.3,
    "grip_rib_r": 0.4,
}


def _hull_two_circles(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> Face:
    """Exact analytical 2D convex hull of two circles (x, y, r) using tangent lines & arcs."""
    from build123d import Edge

    x1, y1, r1 = c1
    x2, y2, r2 = c2
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    if d <= abs(r1 - r2) + 1e-9:
        cx, cy, r = c1 if r1 >= r2 else c2
        return (Location((cx, cy)) * Circle(r)).face()

    base_ang = math.atan2(dy, dx)
    cos_a = max(-1.0, min(1.0, (r1 - r2) / d))
    alpha = math.acos(cos_a)

    t1a = (x1 + r1 * math.cos(base_ang + alpha), y1 + r1 * math.sin(base_ang + alpha))
    t2a = (x2 + r2 * math.cos(base_ang + alpha), y2 + r2 * math.sin(base_ang + alpha))
    t2b = (x2 + r2 * math.cos(base_ang - alpha), y2 + r2 * math.sin(base_ang - alpha))
    t1b = (x1 + r1 * math.cos(base_ang - alpha), y1 + r1 * math.sin(base_ang - alpha))

    mid2 = (x2 + r2 * math.cos(base_ang), y2 + r2 * math.sin(base_ang))
    mid1 = (x1 - r1 * math.cos(base_ang), y1 - r1 * math.sin(base_ang))

    edges = [
        Edge.make_line(t1a, t2a),
        Edge.make_three_point_arc(t2a, mid2, t2b),
        Edge.make_line(t2b, t1b),
        Edge.make_three_point_arc(t1b, mid1, t1a),
    ]
    return Face(Wire(edges))


def _hull_three_circles(
    c1: tuple[float, float, float],
    c2: tuple[float, float, float],
    c3: tuple[float, float, float],
) -> Face:
    """Exact 2D convex hull of three circles by uniting pairwise hulls and center triangle."""
    h12 = _hull_two_circles(c1, c2)
    h23 = _hull_two_circles(c2, c3)
    h31 = _hull_two_circles(c3, c1)
    tri = Face(Wire.make_polygon([(c1[0], c1[1]), (c2[0], c2[1]), (c3[0], c3[1])]))
    fused = h12.fuse(h23, h31, tri)
    return fused.faces().sort_by(lambda f: f.area)[-1]


def _clamp_body_2d(p: dict[str, Any]) -> Face:
    dt = p["desk_thickness"]
    pre = p["clamp_preload"] / 2.0
    clr = p["clamp_back_clear"] / 2.0
    lead = 2.0
    top_arm_len = p["top_arm_len"]
    bot_arm_len = p["bot_arm_len"]
    top_arm_root_t = p["top_arm_root_t"]
    top_arm_tip_t = p["top_arm_tip_t"]
    bot_arm_root_t = p["bot_arm_root_t"]
    bot_arm_tip_t = p["bot_arm_tip_t"]
    spine_t = p["spine_t"]
    corner_relief_r = p["corner_relief_r"]

    pts = [
        (-top_arm_len, dt - pre + lead),
        (-top_arm_len + 5.0, dt - pre),
        (0.0, dt + clr),
        (0.0, -clr),
        (-bot_arm_len + 5.0, pre),
        (-bot_arm_len, pre - lead),
        (-bot_arm_len, -bot_arm_tip_t),
        (0.0, -bot_arm_root_t),
        (spine_t, -bot_arm_root_t - 2.2),
        (spine_t, dt + top_arm_root_t),
        (-top_arm_len, dt + top_arm_tip_t),
    ]
    poly = Polygon(*pts, align=None)
    # OpenSCAD fillet_2d(2.0): offset(r=2) offset(r=-2)
    profile = offset(offset(poly, amount=-2.0, kind=Kind.ARC), amount=2.0, kind=Kind.ARC)

    # Corner relief notches
    profile = profile - (Location((0.2, dt + clr - 0.1)) * Circle(corner_relief_r))
    profile = profile - (Location((0.2, -clr + 0.1)) * Circle(corner_relief_r))
    return profile.faces()[0]


def _clamp_3d(p: dict[str, Any]) -> Part:
    """Extrude C-clamp with crisp 45-degree Z=0 / Z=width chamfers and anti-slip ribs."""
    from build123d import Cylinder, chamfer

    h = p["hanger_width"]
    c = p["edge_chamfer"]
    body = extrude(_clamp_body_2d(p), amount=h)
    if c > 0:
        end_edges = body.edges().filter_by(lambda e: abs(e.center().Z) < 1e-3 or abs(e.center().Z - h) < 1e-3)
        body = chamfer(end_edges, length=c)

    # Anti-slip grip pads: radius r=0.4 vanishes once Z chamfer > 0.4, so spans [c - r, h - c + r]
    dt = p["desk_thickness"]
    pre = p["clamp_preload"] / 2.0
    clr = p["clamp_back_clear"] / 2.0
    top_arm_len = p["top_arm_len"]
    bot_arm_len = p["bot_arm_len"]
    r = p["grip_rib_r"]
    z0 = max(0.0, c)
    rib_h = max(0.1, h - 2.0 * z0)

    rib_coords: list[tuple[float, float]] = []
    for gx in (-top_arm_len + 9.0, -top_arm_len + 17.0):
        y_pad = dt + clr - (clr + pre) * (-gx / (top_arm_len - 5.0))
        rib_coords.append((gx, y_pad))
    for gx in (-bot_arm_len + 9.0, -bot_arm_len + 17.0):
        y_pad = -clr + (clr + pre) * (-gx / (bot_arm_len - 5.0))
        rib_coords.append((gx, y_pad))

    for gx, gy in rib_coords:
        rib = Location((gx, gy, z0)) * Cylinder(r, rib_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
        body = body + rib

    return body


def _hook_2d(p: dict[str, Any]) -> Face:
    cradle_drop = p["cradle_drop"]
    hook_arm_t = p["hook_arm_t"]
    spine_t = p["spine_t"]
    back_fillet_r = p["back_fillet_r"]
    cradle_flat_len = p["cradle_flat_len"]
    lip_height = p["lip_height"]
    bot_arm_root_t = p["bot_arm_root_t"]

    y_floor = -cradle_drop
    y_bot = y_floor - hook_arm_t
    x_fillet = spine_t + back_fillet_r
    x_mid = x_fillet + cradle_flat_len * 0.5
    x_end = x_fillet + cradle_flat_len
    x_lip_tip = x_end + 8.5
    y_lip_tip = y_floor + lip_height
    r_arm = hook_arm_t / 2.0

    h1 = _hull_three_circles(
        (spine_t - 3.5, y_floor + back_fillet_r + 1.5, 3.5),
        (spine_t - 3.5, -bot_arm_root_t + 1.0, 3.5),
        (x_fillet, y_bot + r_arm, r_arm),
    )
    h2 = _hull_two_circles(
        (x_fillet, y_bot + r_arm, r_arm),
        (x_mid, y_bot + r_arm - 0.8, r_arm),
    )
    h3 = _hull_two_circles(
        (x_mid, y_bot + r_arm - 0.8, r_arm),
        (x_end, y_bot + r_arm, r_arm),
    )
    h4 = _hull_two_circles(
        (x_end, y_bot + r_arm, r_arm),
        (x_lip_tip, y_lip_tip - 2.8, 2.8),
    )

    body = h1 + h2 + h3 + h4
    # OpenSCAD offset(r=-2) offset(r=2) closing
    body = offset(offset(body, amount=2.0, kind=Kind.ARC), amount=-2.0, kind=Kind.ARC)

    # Subtract exact tangent quarter-circle fillet & upper trim
    body = body - (Location((x_fillet, y_floor + back_fillet_r)) * Circle(back_fillet_r))
    trim = Location((spine_t, y_floor + back_fillet_r)) * Rectangle(
        back_fillet_r + 5.0, 40.0, align=(Align.MIN, Align.MIN)
    )
    body = body - trim
    return body.faces()[0]


def _arched_hook_3d(p: dict[str, Any]) -> Part:
    hanger_width = p["hanger_width"]
    y_floor = -p["cradle_drop"]
    arch_radius = p["arch_radius"]
    y_center = y_floor - arch_radius

    sweep_half_deg = math.degrees(math.asin((hanger_width / 2.0 + 3.0) / (arch_radius - 15.0)))
    face = _hook_2d(p)

    # Place hook_2d at Z = hanger_width/2, rotate by -sweep_half around axis parallel to X at (0, y_center, width/2)
    rev_axis = Axis((0.0, y_center, hanger_width / 2.0), (1.0, 0.0, 0.0))
    placed = Location((0.0, 0.0, hanger_width / 2.0)) * face
    rotated = placed.rotate(rev_axis, -sweep_half_deg)
    swept = revolve(rotated, axis=rev_axis, revolution_arc=2.0 * sweep_half_deg)

    # Clip to Z = [0, hanger_width]
    clip = Location((-10.0, -100.0, 0.0)) * Box(
        200.0, 200.0, hanger_width, align=(Align.MIN, Align.MIN, Align.MIN)
    )
    return swept & clip


def build(part: str = "default", **overrides: Any) -> Part:
    p = {**PARAMS, **overrides}
    clamp_solid = _clamp_3d(p)
    hook_solid = _arched_hook_3d(p)
    result = clamp_solid + hook_solid
    result.label = "sony_xm4_desk_hanger"
    return result


if __name__ == "__main__":
    model = build()
    print(model.bounding_box())
