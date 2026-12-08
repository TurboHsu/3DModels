"""Fingerprint Module Enclosure (1:1 STEP Reconstruction + 4x D6x2 Magnet Pockets + Press-Fit Pins)."""

from __future__ import annotations

from typing import Any

from build123d import (
    Align,
    Box,
    Circle,
    Color,
    Compound,
    Cone,
    Cylinder,
    Face,
    Location,
    Part,
    Plane,
    Polygon,
    Rectangle,
    RectangleRounded,
    Rotation,
    Wire,
    extrude,
    loft,
)

# ============================================================================
# Default Parameters (units: mm)
# ============================================================================
PARAMS: dict[str, Any] = {
    # Original 1:1 enclosure dimensions
    "outer_x": 34.0,
    "outer_y": 24.0,
    "outer_r": 2.0,
    "wall_t": 1.5,
    "orig_base_h": 1.5,
    "cavity_h": 4.0,
    # Corner screw bosses
    "boss_x": 15.0,
    "boss_y": 10.0,
    "boss_r": 2.0,
    "screw_hole_d": 1.6,
    # USB-C cutout & internal support pad on +X wall
    "usbc_w": 9.0,
    "usbc_h": 3.3,
    "usbc_r": 1.25,
    "usbc_pad_x_min": 8.15,
    "usbc_pad_r": 1.5,
    # Bottom 4x D6x2 magnet recesses
    "enable_magnets": True,
    "magnet_d": 6.0,
    "magnet_h": 2.0,
    "magnet_d_tol": 0.2,
    "magnet_h_tol": 0.1,
    "magnet_chamfer": 0.3,
    "magnet_roof_h": 1.2,
    "magnet_x": 12.0,
    "magnet_y": 7.0,
    # 3D-printable L-shaped press-fit pin
    "pin_w": 1.44,
    "pin_w_S": 1.34,
    "pin_w_M": 1.44,
    "pin_w_L": 1.54,
    "pin_z": 1.00,
    "pin_chamfer": 0.20,
    "pin_shaft_len": 4.8,
    "pin_heel": 0.85,
    "pin_arm": 2.80,
    "pin_head_h": 1.2,
    "pin_head_chamfer": 0.30,
    "pin_arm_tip_chamfer": 0.20,
    "pin_neck_fillet": 0.25,
    "pin_barb_out": 0.05,
    "mock_pcb_t": 1.6,
    "mock_pcb_hole_d": 2.2,
}

EPS = 0.02


def _derived(p: dict[str, Any], use_magnets: bool) -> dict[str, float]:
    inner_x = p["outer_x"] - 2.0 * p["wall_t"]
    inner_y = p["outer_y"] - 2.0 * p["wall_t"]
    usbc_pad_h = p["cavity_h"] - p["usbc_h"]
    magnet_pocket_d = p["magnet_d"] + p["magnet_d_tol"]
    magnet_pocket_r = magnet_pocket_d / 2.0
    magnet_pocket_h = p["magnet_h"] + p["magnet_h_tol"]
    base_h = max(p["orig_base_h"], magnet_pocket_h + p["magnet_roof_h"]) if use_magnets else p["orig_base_h"]
    total_h = base_h + p["cavity_h"]

    magnet_wall_x = p["outer_x"] / 2.0 - p["magnet_x"] - magnet_pocket_r
    magnet_wall_y = p["outer_y"] / 2.0 - p["magnet_y"] - magnet_pocket_r
    magnet_gap_x = 2.0 * p["magnet_x"] - magnet_pocket_d
    magnet_gap_y = 2.0 * p["magnet_y"] - magnet_pocket_d
    actual_roof_h = base_h - magnet_pocket_h

    assert p["wall_t"] >= 1.2 - 1e-6, "Side wall too thin (< 1.2 mm)"
    assert usbc_pad_h > 0, "USB-C cutout height exceeds cavity height"
    if use_magnets:
        assert actual_roof_h >= 1.2 - 1e-6, "Solid roof above magnet pockets too thin (< 1.2 mm)"
        assert magnet_wall_x >= 1.2 - 1e-6, "Outer X wall around magnet pockets too thin (< 1.2 mm)"
        assert magnet_wall_y >= 1.2 - 1e-6, "Outer Y wall around magnet pockets too thin (< 1.2 mm)"
        assert magnet_gap_x >= 2.0 - 1e-6, "Left/right magnet pockets too close"
        assert magnet_gap_y >= 2.0 - 1e-6, "Front/back magnet pockets too close"
    assert p["pin_heel"] <= p["boss_r"] - 0.5 + 1e-6, "Pin heel too close to outer corner"
    assert p["pin_arm"] >= p["mock_pcb_hole_d"] / 2.0 + 1.0 - 1e-6, "Pin L-arm overlap on PCB too small"
    assert p["pin_w_L"] / 2.0 + p["pin_neck_fillet"] < p["mock_pcb_hole_d"] / 2.0, "Pin neck fillet interferes with PCB hole"
    assert 1.0 - 1e-6 <= p["pin_z"] <= p["screw_hole_d"] + 1e-6, "Pin height out of valid range"
    assert p["pin_w_S"] - 2.0 * p["pin_chamfer"] >= 0.8 - 1e-6, "Pin bed contact strip too narrow (< 0.8 mm)"
    assert p["pin_shaft_len"] <= p["mock_pcb_t"] + p["cavity_h"] - 0.2 + 1e-6, "Pin shaft bottoms out in blind hole"

    return {
        "inner_x": inner_x,
        "inner_y": inner_y,
        "usbc_pad_h": usbc_pad_h,
        "magnet_pocket_d": magnet_pocket_d,
        "magnet_pocket_r": magnet_pocket_r,
        "magnet_pocket_h": magnet_pocket_h,
        "base_h": base_h,
        "total_h": total_h,
    }


def _usbc_pad_2d(p: dict[str, Any], d: dict[str, float]) -> Face:
    """USB-C internal support pad: rounded at -X corners, flat against +X wall."""
    x_min = p["usbc_pad_x_min"]
    x_right = d["inner_x"] / 2.0 + EPS
    r = p["usbc_pad_r"]
    hw = p["usbc_w"] / 2.0

    # Union of two -X corner circles + main rectangles
    c_pos = (Location((x_min + r, hw - r)) * Circle(r)).face()
    c_neg = (Location((x_min + r, -(hw - r))) * Circle(r)).face()
    rect_main = (
        Location((x_min + r, -hw))
        * Rectangle(x_right - (x_min + r), 2.0 * hw, align=(Align.MIN, Align.MIN))
    ).face()
    rect_left = (
        Location((x_min, -(hw - r)))
        * Rectangle(r + 0.1, 2.0 * (hw - r), align=(Align.MIN, Align.MIN))
    ).face()
    fused = rect_main.fuse(rect_left, c_pos, c_neg)
    return fused.faces().sort_by(lambda f: f.area)[-1]


def _usbc_cutout_3d(p: dict[str, Any], d: dict[str, float]) -> Part:
    """USB-C cutout through +X wall: rounded bottom corners, open top rim."""
    z_bot = d["base_h"] + d["usbc_pad_h"]
    z_top = d["total_h"] + 1.0
    x_start = d["inner_x"] / 2.0 - EPS
    x_len = p["wall_t"] + 2.0 * EPS
    hw = p["usbc_w"] / 2.0
    r = p["usbc_r"]

    # Build in YZ plane (u=Y, v=Z), extrude along +X
    c_pos = (Location((hw - r, z_bot + r)) * Circle(r)).face()
    c_neg = (Location((-(hw - r), z_bot + r)) * Circle(r)).face()
    rect_top = (
        Location((-hw, z_bot + r))
        * Rectangle(2.0 * hw, z_top - (z_bot + r), align=(Align.MIN, Align.MIN))
    ).face()
    rect_bot = (
        Location((-(hw - r), z_bot))
        * Rectangle(2.0 * (hw - r), r + 0.1, align=(Align.MIN, Align.MIN))
    ).face()
    face_2d = rect_top.fuse(rect_bot, c_pos, c_neg).faces().sort_by(lambda f: f.area)[-1]
    placed = Plane.YZ.offset(x_start) * face_2d
    return extrude(placed, amount=x_len, dir=(1, 0, 0))


def _magnet_pocket_3d(p: dict[str, Any], d: dict[str, float]) -> Part:
    r = d["magnet_pocket_r"]
    h = d["magnet_pocket_h"]
    c = p["magnet_chamfer"]
    pocket = Location((0, 0, -EPS)) * Cylinder(r, h + EPS, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if c > 0:
        cham = Location((0, 0, -EPS)) * Cone(r + c, r, c + EPS, align=(Align.CENTER, Align.CENTER, Align.MIN))
        pocket = pocket + cham
    return pocket


def _build_case(p: dict[str, Any], with_magnets: bool) -> Part:
    d = _derived(p, use_magnets=with_magnets)
    base_h = d["base_h"]
    total_h = d["total_h"]
    cavity_h = p["cavity_h"]

    # 1. Outer shell minus rectangular cavity
    outer = extrude(RectangleRounded(p["outer_x"], p["outer_y"], p["outer_r"]).face(), amount=total_h)
    cavity = Location((0, 0, base_h)) * Box(
        d["inner_x"], d["inner_y"], cavity_h + EPS, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    shell = outer - cavity

    # 2. Corner bosses + USB-C support pad
    adds: list[Part] = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            adds.append(
                Location((sx * p["boss_x"], sy * p["boss_y"], base_h - EPS))
                * Cylinder(p["boss_r"], cavity_h + EPS, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )
    pad = Location((0, 0, base_h - EPS)) * extrude(_usbc_pad_2d(p, d), amount=d["usbc_pad_h"] + EPS)
    adds.append(pad)
    body = shell.fuse(*adds)

    # 3. Screw holes + USB-C cutout + optional magnet pockets
    cuts: list[Part] = [_usbc_cutout_3d(p, d)]
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cuts.append(
                Location((sx * p["boss_x"], sy * p["boss_y"], base_h))
                * Cylinder(p["screw_hole_d"] / 2.0, cavity_h + EPS, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )
    if with_magnets:
        mp = _magnet_pocket_3d(p, d)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                cuts.append(Location((sx * p["magnet_x"], sy * p["magnet_y"], 0.0)) * mp)

    body = body - Compound(children=cuts)
    body.label = "case" if with_magnets else "case_orig"
    return body


def _oct_face_xz(y: float, x0: float, x1: float, z0: float, z1: float, cb: float, ct: float) -> Face:
    """Asymmetric 45-deg chamfered octagon Face in XZ plane at Y = y."""
    pts = [
        (x0 + cb, y, z0),
        (x1 - cb, y, z0),
        (x1, y, z0 + cb),
        (x1, y, z1 - ct),
        (x1 - ct, y, z1),
        (x0 + ct, y, z1),
        (x0, y, z1 - ct),
        (x0, y, z0 + cb),
    ]
    return Face(Wire.make_polygon(pts))


def _build_pin(p: dict[str, Any], w: float) -> Part:
    hc = p["pin_head_chamfer"]
    atc = p["pin_arm_tip_chamfer"]
    y0 = p["pin_head_h"]
    c = p["pin_chamfer"]
    pin_z = p["pin_z"]
    pin_heel = p["pin_heel"]
    pin_arm = p["pin_arm"]
    neck = p["pin_neck_fillet"]
    barb = p["pin_barb_out"]

    head_poly = Polygon(
        (-pin_heel + hc, 0.0),
        (pin_arm - hc, 0.0),
        (pin_arm, hc),
        (pin_arm, y0 - atc),
        (pin_arm - atc, y0),
        (-pin_heel, y0),
        (-pin_heel, hc),
        align=None,
    )
    head = extrude(head_poly.face(), amount=pin_z)

    stations = [
        (-EPS, -w / 2.0, w / 2.0 + neck, 0.0, pin_z, c, c),
        (0.00, -w / 2.0, w / 2.0 + neck, 0.0, pin_z, c, c),
        (0.25, -w / 2.0, w / 2.0, 0.0, pin_z, c, c),
        (1.90, -w / 2.0, w / 2.0, 0.0, pin_z, c, c),
        (2.10, -w / 2.0 - barb, w / 2.0 + barb, 0.0, pin_z, c, c),
        (2.75, -w / 2.0, w / 2.0, 0.0, pin_z, c, c),
        (2.95, -w / 2.0 - barb, w / 2.0 + barb, 0.0, pin_z, c, c),
        (3.60, -w / 2.0, w / 2.0, 0.0, pin_z, c, c),
        (3.70, -w / 2.0, w / 2.0, 0.0, pin_z, c, c),
        (p["pin_shaft_len"], -0.40, 0.40, 0.0, 0.60, 0.10, 0.20),
    ]
    faces = [_oct_face_xz(y0 + s[0], s[1], s[2], s[3], s[4], s[5], s[6]) for s in stations]
    shaft = loft(faces, ruled=True)

    pin = head + shaft
    pin.label = f"pin_w{w:.2f}"
    return pin


def _installed_pin_at(p: dict[str, Any], d: dict[str, float], x: float, y: float, w: float, ang: float) -> Part:
    pin = _build_pin(p, w)
    placed = (
        Location((x, y, d["total_h"] + p["mock_pcb_t"] + p["pin_head_h"]))
        * Rotation(0, 0, ang)
        * Rotation(-90, 0, 0)
        * Location((0, 0, -p["pin_z"] / 2.0))
        * pin
    )
    placed.color = Color(0.95, 0.45, 0.15, 1.0)
    return placed


def _mock_pcb(p: dict[str, Any], d: dict[str, float]) -> Part:
    pcb = Location((0, 0, d["total_h"])) * extrude(
        RectangleRounded(p["outer_x"], p["outer_y"], p["outer_r"]).face(), amount=p["mock_pcb_t"]
    )
    holes = [
        Location((sx * p["boss_x"], sy * p["boss_y"], d["total_h"] - 0.1))
        * Cylinder(p["mock_pcb_hole_d"] / 2.0, p["mock_pcb_t"] + 0.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for sx in (-1.0, 1.0)
        for sy in (-1.0, 1.0)
    ]
    pcb = pcb - Compound(children=holes)
    pcb.color = Color(0.10, 0.55, 0.25, 0.45)
    pcb.label = "mock_pcb"
    return pcb


def build(part: str = "case", **overrides: Any) -> Part | Compound:
    p = {**PARAMS, **overrides}
    use_magnets = False if part == "case_orig" else bool(p["enable_magnets"])
    d = _derived(p, use_magnets=use_magnets)

    if part == "case":
        return _build_case(p, with_magnets=use_magnets)
    if part == "case_orig":
        return _build_case(p, with_magnets=False)
    if part in ("pin", "pin_M"):
        return _build_pin(p, p["pin_w_M"])
    if part == "pin_S":
        return _build_pin(p, p["pin_w_S"])
    if part == "pin_L":
        return _build_pin(p, p["pin_w_L"])
    if part == "pin_4pack":
        pin = _build_pin(p, p["pin_w_M"])
        dx0 = -(p["pin_arm"] - p["pin_heel"]) / 2.0
        dy0 = -(p["pin_head_h"] + p["pin_shaft_len"]) / 2.0
        children = [
            Location((ix * 7.0 + dx0, iy * 9.0 + dy0, 0.0)) * pin
            for ix in (-0.5, 0.5)
            for iy in (-0.5, 0.5)
        ]
        return Compound(label="pin_4pack", children=children)
    if part == "assembly":
        case = _build_case(p, with_magnets=use_magnets)
        case.color = Color(0.85, 0.78, 0.45, 1.0)
        pcb = _mock_pcb(p, d)
        pins = [
            _installed_pin_at(p, d, sx * p["boss_x"], sy * p["boss_y"], p["pin_w_M"], 0.0 if sx < 0 else 180.0)
            for sx in (-1.0, 1.0)
            for sy in (-1.0, 1.0)
        ]
        return Compound(label="assembly", children=[case, pcb, *pins])
    if part == "section_x":
        cut = Location((-50.0, -50.0, -5.0)) * Box(100.0, 50.0, 30.0, align=(Align.MIN, Align.MIN, Align.MIN))
        return _build_case(p, with_magnets=use_magnets) - cut
    if part == "section_magnet":
        cut = Location((-50.0, p["magnet_y"] - 50.0, -5.0)) * Box(100.0, 50.0, 30.0, align=(Align.MIN, Align.MIN, Align.MIN))
        return _build_case(p, with_magnets=use_magnets) - cut
    if part == "section_pin":
        cut = Location((-50.0, p["boss_y"] - 100.0, -5.0)) * Box(100.0, 100.0, 30.0, align=(Align.MIN, Align.MIN, Align.MIN))
        case = _build_case(p, with_magnets=use_magnets) - cut
        case.color = Color(0.85, 0.78, 0.45, 1.0)
        pcb = _mock_pcb(p, d) - cut
        pcb.color = Color(0.10, 0.55, 0.25, 1.0)
        pins = []
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                pin_c = _installed_pin_at(p, d, sx * p["boss_x"], sy * p["boss_y"], p["pin_w_M"], 0.0 if sx < 0 else 180.0) - cut
                if pin_c.solids():
                    pin_c.color = Color(0.95, 0.45, 0.15, 1.0)
                    pins.append(pin_c)
        return Compound(label="section_pin", children=[case, pcb, *pins])
    raise ValueError(f"Unknown part: {part}")
