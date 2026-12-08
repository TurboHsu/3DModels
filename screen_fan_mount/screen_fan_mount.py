"""80mm Screen Window Exhaust Fan Mount (Indoor + Outdoor Flat Elbow/Spigot + Cover)."""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Axis,
    Box,
    Color,
    Compound,
    Cone,
    Cylinder,
    Face,
    Location,
    Part,
    Plane,
    RectangleRounded,
    RegularPolygon,
    Rotation,
    extrude,
    loft,
)

# ============================================================================
# Default Parameters (units: mm)
# ============================================================================
PARAMS: dict[str, Any] = {
    "outdoor_kind": "flat_elbow",  # "flat_elbow" | "spigot"
    # Plate & airflow
    "plate_side": 116.0,
    "out_shape": "round",          # "round" | "square"
    "plate_t": 5.5,
    "plate_fillet": 24.0,
    "cover_fillet": 12.0,
    "gap_half": 1.0,
    "bore_d": 74.0,
    "wall_th": 5.9,
    "wall_inner": 81.2,
    "wall_h": 26.0,
    "cover_t": 4.0,
    "cover_hose": True,
    # Fan
    "fan_pitch": 72.0,
    "fan_screw_d": 5.0,
    "pilot_d": 3.9,
    "nut_free": 1.5,
    # Magnets
    "mag_d": 6.25,
    "mag_t": 2.25,
    "mag_stack": 1,
    "mag_ring": 51.0,
    "mag_ang0": 22.5,
    # Mesh grip pins
    "grip_h": 0.95,
    "grip_pitch": 3.6,
    "grip_r0": 38.0,
    "grip_r1": 46.0,
    "grip_base": 1.3,
    "grip_tip": 0.35,
    "mag_boss": 0.8,
    # Outdoor interface
    "out_bore": 70.0,
    "hose_od": 74.4,
    "hose_len": 30.0,
    "hose_rib_d": 76.0,
    "hose_stop_d": 86.0,
    "hose_stop_h": 3.0,
    # Flat elbow
    "elbow_od": 74.6,
    "elbow_id": 70.6,
    "inlet_len": 10.0,
    "bend_r": 52.0,
    "mouth_long": 65.2,
    "mouth_thin": 24.7,
    "mouth_vert": False,
    "mouth_len": 90.0,
    "mouth_wall": 3.4,
    "bend_seg": 24,
    # Lanyard / tie lug
    "lug_r": 62.0,
    "lug_ang_in": 180.0,
    "lug_ang_out": 180.0,
    "lug_hole": 4.2,
    "lug_boss": 0.6,
    "lug_boss_out": 2.0,
    "lug_d": 12.0,
}


def _rsq(size: float, r: float, h: float, z0: float = 0.0) -> Part:
    if r <= 0:
        return Location((0, 0, z0)) * Box(size, size, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    face = Location((0, 0, z0)) * RectangleRounded(size, size, r).face()
    return extrude(face, amount=h)


def _rrect_face(w: float, h: float, r: float) -> Face:
    # Keep tiny straight flat (>=0.01mm) matching OpenSCAD rrect() so all loft sections share topology
    r_eff = min(r, min(w, h) / 2.0 - 0.005)
    return RectangleRounded(w, h, r_eff).face()


def _lug(x: float, y: float, h: float, p: dict[str, Any]) -> Part:
    lug_d = p["lug_d"]
    lug_boss = p["lug_boss"]
    lug_boss_out = p["lug_boss_out"]

    # Hull of two cylinders at (0.94*x, 0.94*y) and (x, y)
    x0, y0 = x * 0.94, y * 0.94
    dx, dy = x - x0, y - y0
    dist = math.hypot(dx, dy)
    ang = math.degrees(math.atan2(dy, dx))
    cx, cy = (x0 + x) / 2.0, (y0 + y) / 2.0

    c1 = Location((x0, y0, 0)) * Cylinder(lug_d / 2.0, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    c2 = Location((x, y, 0)) * Cylinder(lug_d / 2.0, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    bridge = (
        Location((cx, cy, 0))
        * Rotation(0, 0, ang)
        * Box(dist, lug_d, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    )
    boss_in = Location((x, y, -lug_boss)) * Cylinder(
        lug_d / 2.0, lug_boss + 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    boss_out = Location((x, y, h)) * Cylinder(
        lug_d / 2.0, lug_boss_out, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    return c1 + c2 + bridge + boss_in + boss_out


def _grip_pins(phase: float, p: dict[str, Any]) -> list[Part]:
    r0, r1 = p["grip_r0"], p["grip_r1"]
    pitch = p["grip_pitch"]
    grip_h = p["grip_h"]
    tip_r = p["grip_tip"] / 2.0
    base_r = p["grip_base"] / 2.0

    # Build a single prototype 4-sided frustum (matches OpenSCAD cylinder($fn=4))
    bot = Location((0, 0, -grip_h)) * RegularPolygon(tip_r, 4).face()
    top = RegularPolygon(base_r, 4).face()
    proto = loft([bot, top], ruled=True)

    pins: list[Part] = []
    n = int(math.floor((2.0 * r1) / pitch))
    for ix in range(n + 1):
        x = -r1 + ix * pitch
        if x > r1 + 1e-6:
            break
        xx = x + phase
        for iy in range(n + 1):
            y = -r1 + iy * pitch
            if y > r1 + 1e-6:
                break
            rad = math.hypot(xx, y)
            if r0 < rad < r1:
                pins.append(Location((xx, y, 0.0)) * proto)
    return pins


def _mag_xy(p: dict[str, Any]) -> list[tuple[float, float]]:
    pts = []
    for i in range(8):
        ang = math.radians(p["mag_ang0"] + 45.0 * i)
        pts.append((p["mag_ring"] * math.cos(ang), p["mag_ring"] * math.sin(ang)))
    return pts


def _mag_bosses(p: dict[str, Any]) -> list[Part]:
    r = (p["mag_d"] + 2.2) / 2.0
    h = p["mag_boss"]
    proto = Location((0, 0, -h + 0.01)) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return [Location((x, y, 0)) * proto for x, y in _mag_xy(p)]


def _mag_pockets(p: dict[str, Any]) -> list[Part]:
    r = p["mag_d"] / 2.0
    h = 0.05 + p["mag_stack"] * p["mag_t"]
    proto = Location((0, 0, -p["mag_boss"] - 0.05)) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return [Location((x, y, 0)) * proto for x, y in _mag_xy(p)]


def _hose_cone(p: dict[str, Any]) -> Part:
    r_od = p["hose_od"] / 2.0
    r_rib = p["hose_rib_d"] / 2.0
    r_stop = p["hose_stop_d"] / 2.0

    cone = Cylinder(r_od, p["hose_len"], align=(Align.CENTER, Align.CENTER, Align.MIN))
    for z in (8.0, 18.0):
        c1 = Location((0, 0, z)) * Cone(r_od, r_rib, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        c2 = Location((0, 0, z + 2.0)) * Cone(r_rib, r_od, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        cone = cone + c1 + c2
    stop = Cylinder(r_stop, p["hose_stop_h"], align=(Align.CENTER, Align.CENTER, Align.MIN))
    return cone + stop


def _flat_elbow(d_in: float, w_end: float, h_end: float, extend: bool, p: dict[str, Any]) -> Part:
    plate_t = p["plate_t"]
    inlet_len = p["inlet_len"]
    bend_r = p["bend_r"]
    mouth_len = p["mouth_len"]
    bend_seg = int(p["bend_seg"])

    z0 = plate_t + inlet_len
    e0 = 2.0 if extend else 0.0

    # Inlet straight section
    inlet = Location((0, 0, plate_t - e0)) * extrude(_rrect_face(d_in, d_in, d_in / 2.0), amount=inlet_len + e0)

    # 90-deg morphing bend via multi-section loft
    sections: list[Face] = []
    for i in range(bend_seg + 1):
        t = i / bend_seg
        w = d_in + (w_end - d_in) * t
        h = d_in + (h_end - d_in) * t
        phi = 90.0 * t
        phi_rad = math.radians(phi)
        cx = bend_r * (1.0 - math.cos(phi_rad))
        cz = z0 + bend_r * math.sin(phi_rad)
        sec = Location((cx, 0.0, cz)) * Rotation(0.0, phi, 0.0) * _rrect_face(w, h, min(w, h) / 2.0)
        sections.append(sec)
    bend = loft(sections, ruled=True)

    # Outlet straight section
    out_face = Location((bend_r, 0.0, z0 + bend_r)) * Rotation(0.0, 90.0, 0.0) * _rrect_face(
        w_end, h_end, min(w_end, h_end) / 2.0
    )
    outlet = extrude(out_face, amount=mouth_len + e0, dir=(1, 0, 0))

    return inlet + bend + outlet


def _elbow_duct(p: dict[str, Any]) -> Part:
    mw = p["mouth_long"] if p["mouth_vert"] else p["mouth_thin"]
    mh = p["mouth_thin"] if p["mouth_vert"] else p["mouth_long"]
    outer = _flat_elbow(p["elbow_od"], mw, mh, False, p)
    fillet_root = Location((0, 0, p["plate_t"])) * Cone(
        (p["elbow_od"] + 7.0) / 2.0,
        p["elbow_od"] / 2.0,
        3.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    inner = _flat_elbow(p["elbow_id"], mw - 2.0 * p["mouth_wall"], mh - 2.0 * p["mouth_wall"], True, p)
    return (outer + fillet_root) - inner


def _build_indoor(p: dict[str, Any]) -> Part:
    plate_t = p["plate_t"]
    wall_inner = p["wall_inner"]
    wall_th = p["wall_th"]
    wall_h = p["wall_h"]
    lug_ang = math.radians(p["lug_ang_in"])
    lx, ly = p["lug_r"] * math.cos(lug_ang), p["lug_r"] * math.sin(lug_ang)

    parts = [
        _rsq(p["plate_side"], p["plate_fillet"], plate_t, 0.0),
        _rsq(wall_inner + 2.0 * wall_th, 5.0, wall_h, plate_t),
        _lug(lx, ly, plate_t, p),
        *_mag_bosses(p),
        *_grip_pins(0.0, p),
    ]
    body = Part() + parts

    # Cuts
    cuts: list[Part] = [
        Location((0, 0, -1.0)) * Cylinder(p["bore_d"] / 2.0, plate_t + wall_h + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)),
        Location((0, 0, plate_t)) * Box(wall_inner, wall_inner, wall_h + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN)),
        Location((35.0, -4.0, plate_t)) * Box(38.0, 8.0, wall_h + 2.0, align=(Align.MIN, Align.MIN, Align.MIN)),
        Location((lx, ly, -p["lug_boss"] - 0.5)) * Cylinder(
            p["lug_hole"] / 2.0, plate_t + p["lug_boss"] + p["lug_boss_out"] + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
        ),
        *_mag_pockets(p),
    ]
    hp = p["fan_pitch"] / 2.0
    for fx in (-hp, hp):
        for fy in (-hp, hp):
            cuts.append(
                Location((fx, fy, p["nut_free"]))
                * Cylinder(p["pilot_d"] / 2.0, plate_t - p["nut_free"] + 0.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )

    body = body - Compound(children=cuts)
    body.label = "indoor"
    return body


def _build_outdoor(p: dict[str, Any]) -> Part:
    plate_t = p["plate_t"]
    lug_ang = math.radians(p["lug_ang_out"])
    lx, ly = p["lug_r"] * math.cos(lug_ang), p["lug_r"] * math.sin(lug_ang)

    if p["out_shape"] == "round":
        base_plate = Cylinder(p["plate_side"] / 2.0, plate_t, align=(Align.CENTER, Align.CENTER, Align.MIN))
    else:
        base_plate = _rsq(p["plate_side"], p["plate_fillet"], plate_t, 0.0)

    kind = p["outdoor_kind"]
    duct = _elbow_duct(p) if kind == "flat_elbow" else Location((0, 0, plate_t)) * _hose_cone(p)

    parts = [
        base_plate,
        _lug(lx, ly, plate_t, p),
        *_mag_bosses(p),
        *_grip_pins(p["grip_pitch"] / 2.0, p),
        duct,
    ]
    body = Part() + parts

    cuts: list[Part] = [
        Location((0, 0, -1.0)) * Cylinder(p["out_bore"] / 2.0, plate_t + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)),
        Location((lx, ly, -p["lug_boss"] - 0.5)) * Cylinder(
            p["lug_hole"] / 2.0, plate_t + p["lug_boss"] + p["lug_boss_out"] + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
        ),
        *_mag_pockets(p),
    ]
    if kind != "flat_elbow":
        cuts.append(
            Location((0, 0, plate_t - 0.01))
            * Cylinder(p["out_bore"] / 2.0, p["hose_len"] + 4.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        )
    if kind == "spigot":
        cuts.append(
            Location((0, 0, plate_t + p["hose_len"] - 1.5))
            * Cone((p["hose_od"] - 2.6) / 2.0, (p["hose_od"] + 0.4) / 2.0, 1.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
        )

    body = body - Compound(children=cuts)
    body.label = f"outdoor_{kind}"
    return body


def _build_cover(p: dict[str, Any]) -> Part:
    cover_t = p["cover_t"]
    body = _rsq(100.0, p["cover_fillet"], cover_t, 0.0)
    if p["cover_hose"]:
        body = body + (Location((0, 0, cover_t)) * _hose_cone(p))

    bore = 70.0 if p["cover_hose"] else p["bore_d"]
    cuts: list[Part] = [
        Location((0, 0, -1.0)) * Cylinder(bore / 2.0, cover_t + p["hose_len"] + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)),
        # Foam gasket groove around fan perimeter (OD 80 / ID 76)
        (
            Location((0, 0, -0.1)) * Cylinder(40.0, 1.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
            - Location((0, 0, -0.1)) * Cylinder(38.0, 1.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
        ),
        # Cable slot aligned with indoor +X slot
        Location((38.0, -4.5, -1.0)) * Box(36.0, 9.0, cover_t + p["hose_stop_h"] + 2.0, align=(Align.MIN, Align.MIN, Align.MIN)),
    ]
    hp = p["fan_pitch"] / 2.0
    for fx in (-hp, hp):
        for fy in (-hp, hp):
            cuts.append(
                Location((fx, fy, -1.0)) * Cylinder(p["fan_screw_d"] / 2.0, cover_t + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )
            cuts.append(
                Location((fx, fy, cover_t - 2.6)) * Cylinder(9.4 / 2.0, 2.7, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )

    body = body - Compound(children=cuts)
    body.label = "cover"
    return body


def build(part: str = "assembly", **overrides: Any) -> Part | Compound:
    p = {**PARAMS, **overrides}
    if part == "indoor":
        return _build_indoor(p)
    if part == "outdoor":
        return _build_outdoor(p)
    if part == "cover":
        return _build_cover(p)
    if part == "assembly":
        ind = Location((0, 0, p["gap_half"])) * _build_indoor(p)
        ind.color = Color(0.27, 0.51, 0.71, 1.0)
        out = Location((0, 0, -p["gap_half"])) * Rotation(180, 0, 0) * _build_outdoor(p)
        out.color = Color(0.95, 0.60, 0.15, 1.0)
        cov = Location((0, 0, p["gap_half"] + p["plate_t"] + p["wall_h"])) * _build_cover(p)
        cov.color = Color(0.75, 0.75, 0.75, 1.0)
        return Compound(label="assembly", children=[ind, out, cov])
    raise ValueError(f"Unknown part: {part}")
