"""Huawei 3.7" Color E-Ink Desktop Frame & iPod-Style Dock (V1)."""

from __future__ import annotations

from typing import Any

from build123d import (
    Align,
    Box,
    Color,
    Compound,
    Cylinder,
    Face,
    Location,
    Part,
    Plane,
    RectangleRounded,
    Rotation,
    Wire,
    extrude,
    loft,
    mirror,
)

# ============================================================================
# Default Parameters (units: mm)
# ============================================================================
PARAMS: dict[str, Any] = {
    # User toggles
    "enable_lanyard_hole": True,
    "enable_acrylic": False,
    # E-Ink panel & PCB
    "screen_w": 63.6,
    "screen_h": 91.0,
    "screen_t": 1.2,
    "screen_r": 4.0,
    "screen_clear": 0.25,
    "pcb_protrude": 1.5,
    "pcb_zone_h": 34.0,
    "pcb_clear": 0.35,
    "pcb_local_side": -1,
    "fpc_relief_w": 22.0,
    "fpc_relief_d": 1.4,
    # Front viewing window
    "win_w": 57.8,
    "win_h": 81.6,
    "win_r": 3.5,
    "win_y_offset": -3.1,
    # Badge lanyard slot
    "lanyard_slot_w": 15.2,
    "lanyard_slot_h": 3.2,
    "lanyard_top_bar": 3.0,
    # 2x 4-pin 2.54mm headers
    "hdr_f_len": 10.7,
    "hdr_f_w": 2.4,
    "hdr_f_depth": 8.4,
    "hdr_fit_clear": 0.25,
    "hdr_x1": -17.0,
    "hdr_x2": 11.0,
    "hdr_m_slot_len": 10.6,
    "hdr_m_slot_w": 2.85,
    # E-Ink shell
    "case_w": 70.6,
    "case_h_base": 97.6,
    "case_r": 5.5,
    "case_chamfer": 0.6,
    "front_face_t": 0.8,
    "behind_screen_t": 3.2,
    "back_plate_t": 1.2,
    "rim_wall": 1.3,
    "back_clear": 0.15,
    # Shell snap-fits
    "snap_w": 7.0,
    "snap_t": 1.15,
    "snap_h": 3.4,
    "snap_barb": 0.55,
    "snap_inset": 0.42,
    # Dock
    "dock_w_bot": 86.0,
    "dock_d_bot": 62.0,
    "dock_w_top": 84.0,
    "dock_d_top": 60.0,
    "dock_h": 17.2,
    "dock_r_bot": 11.0,
    "dock_r_top": 10.5,
    "dock_tilt": 15.0,
    "well_clear_xy": 0.35,
    "well_depth": 5.0,
    "well_floor_z": 12.2,
    "well_y_center": -14.0,
    "well_floor_t": 2.6,
    # ESP32-C3 Mini Pro
    "esp_len": 25.5,
    "esp_w": 18.0,
    "esp_clear": 0.30,
    "esp_rail_h": 2.6,
    "esp_rail_t": 1.6,
    # Rear USB-C port window
    "usbc_w": 11.4,
    "usbc_h": 5.0,
    "usbc_z_center": 5.2,
    # Dock bottom cover
    "dock_bot_t": 2.0,
    "dock_bot_inset": 3.2,
    "dock_bot_clear": 0.16,
}

SNAP_SIDE_YS = (-26.0, 4.0)
SNAP_TOP_XS = (-20.0, 20.0)
DOCK_SNAP_YS = (-12.0, 10.0)


def _derived(p: dict[str, Any]) -> dict[str, float]:
    acrylic_t = 0.35 if p["enable_acrylic"] else 0.0
    lanyard_ext = 5.8 if p["enable_lanyard_hole"] else 0.0
    hdr_slot_len = p["hdr_f_len"] + p["hdr_fit_clear"]
    hdr_slot_w = p["hdr_f_w"] + p["hdr_fit_clear"]
    hdr_pocket_d = p["hdr_f_depth"] + 0.3
    case_h_total = p["case_h_base"] + lanyard_ext
    cavity_depth = p["screen_t"] + acrylic_t + p["behind_screen_t"]
    case_t = p["front_face_t"] + cavity_depth + p["back_plate_t"]
    back_w = p["case_w"] - 2.0 * p["rim_wall"] - 2.0 * p["back_clear"]
    back_h = p["case_h_base"] - 2.0 * p["rim_wall"] - 2.0 * p["back_clear"]
    back_r = max(1.5, p["case_r"] - p["rim_wall"] - p["back_clear"])
    hdr_z_center = p["front_face_t"] + cavity_depth - hdr_slot_w / 2.0
    well_w = p["case_w"] + 2.0 * p["well_clear_xy"]
    well_t = case_t + 2.0 * p["well_clear_xy"]
    return {
        "acrylic_t": acrylic_t,
        "lanyard_ext": lanyard_ext,
        "hdr_slot_len": hdr_slot_len,
        "hdr_slot_w": hdr_slot_w,
        "hdr_pocket_d": hdr_pocket_d,
        "case_h_total": case_h_total,
        "cavity_depth": cavity_depth,
        "case_t": case_t,
        "back_w": back_w,
        "back_h": back_h,
        "back_r": back_r,
        "hdr_z_center": hdr_z_center,
        "well_w": well_w,
        "well_t": well_t,
    }


def _rrect_face(w: float, h: float, r: float) -> Face:
    r_clamped = min(r, min(w, h) / 2.0 - 0.01)
    return RectangleRounded(w, h, r_clamped).face()


def _stadium_face(w: float, h: float) -> Face:
    r = min(w, h) / 2.0 - 0.005
    return RectangleRounded(w, h, r).face()


def _rbox(w: float, h: float, t: float, r: float, ch_bot: float = 0.0, ch_top: float = 0.0) -> Part:
    if ch_bot <= 0 and ch_top <= 0:
        return extrude(_rrect_face(w, h, r), amount=t)

    parts: list[Part] = []
    z_cur = 0.0
    if ch_bot > 0:
        f0 = _rrect_face(w - 2.0 * ch_bot, h - 2.0 * ch_bot, max(0.5, r - ch_bot))
        f1 = Location((0, 0, ch_bot)) * _rrect_face(w, h, r)
        parts.append(loft([f0, f1], ruled=True))
        z_cur = ch_bot

    z_mid_end = t - ch_top if ch_top > 0 else t
    if z_mid_end > z_cur + 1e-6:
        parts.append(Location((0, 0, z_cur)) * extrude(_rrect_face(w, h, r), amount=z_mid_end - z_cur))

    if ch_top > 0:
        f2 = Location((0, 0, t - ch_top)) * _rrect_face(w, h, r)
        f3 = Location((0, 0, t)) * _rrect_face(w - 2.0 * ch_top, h - 2.0 * ch_top, max(0.5, r - ch_top))
        parts.append(loft([f2, f3], ruled=True))

    return Part() + parts


def _dock_outer_solid(
    p: dict[str, Any],
    inset: float = 0.0,
    z0: float = 0.0,
    z1: float | None = None,
    top_bevel: float = 2.0,
    bot_chamfer: float = 0.8,
) -> Part:
    if z1 is None:
        z1 = p["dock_h"]
    w0 = p["dock_w_bot"] - 2.0 * inset
    d0 = p["dock_d_bot"] - 2.0 * inset
    r0 = max(1.0, p["dock_r_bot"] - inset)
    w1 = p["dock_w_top"] - 2.0 * inset
    d1 = p["dock_d_top"] - 2.0 * inset
    r1 = max(1.0, p["dock_r_top"] - inset)

    sections: list[Face] = []
    if bot_chamfer > 0:
        sections.append(
            Location((0, 0, z0)) * _rrect_face(w0 - 2.0 * bot_chamfer, d0 - 2.0 * bot_chamfer, max(0.5, r0 - bot_chamfer))
        )
        sections.append(Location((0, 0, z0 + bot_chamfer)) * _rrect_face(w0, d0, r0))
    else:
        sections.append(Location((0, 0, z0)) * _rrect_face(w0, d0, r0))

    if top_bevel > 0:
        sections.append(Location((0, 0, z1 - top_bevel)) * _rrect_face(w1, d1, r1))
        sections.append(
            Location((0, 0, z1)) * _rrect_face(w1 - 2.0 * top_bevel, d1 - 2.0 * top_bevel, max(0.5, r1 - top_bevel))
        )
    else:
        sections.append(Location((0, 0, z1)) * _rrect_face(w1, d1, r1))

    # Pairwise ruled lofts match OpenSCAD hull() of thin slices exactly
    segs = [loft([sections[i], sections[i + 1]], ruled=True) for i in range(len(sections) - 1)]
    return Part() + segs


def _extrude_xz_poly(pts_xz: list[tuple[float, float]], width_y: float) -> Part:
    """Extrude a 2D polygon in the XZ plane symmetrically along Y in [-width_y/2, +width_y/2]."""
    pts_3d = [(x, -width_y / 2.0, z) for x, z in pts_xz]
    face = Face(Wire.make_polygon(pts_3d))
    return extrude(face, amount=width_y, dir=(0, 1, 0))


def _snap_clip_x(w: float, t: float, h: float, barb: float) -> Part:
    pts = [
        (0.0, 0.0),
        (t, 0.0),
        (t, h - 2.0 * barb - 0.3),
        (t + barb, h - barb - 0.3),
        (t + barb, h - barb),
        (t, h),
        (0.0, h),
    ]
    return _extrude_xz_poly(pts, w)


def _snap_pocket_x(w: float, depth: float, h_arm: float, barb: float, clear: float = 0.25) -> Part:
    z_barb_mid = -(h_arm - barb - 0.15)
    pz_half = barb + 0.35
    d = depth + clear
    pts = [
        (-0.8, z_barb_mid - pz_half),
        (d, z_barb_mid - pz_half + d * 0.45),
        (d, z_barb_mid + pz_half - d * 0.45),
        (-0.8, z_barb_mid + pz_half),
    ]
    return _extrude_xz_poly(pts, w + 2.0 * clear)


def _mirror_x(shape: Part, sx: float) -> Part:
    return mirror(shape, Plane.YZ) if sx < 0 else shape


# ============================================================================
# PART 1: case_front
# ============================================================================
def _build_case_front(p: dict[str, Any], d: dict[str, float]) -> Part:
    pkt_w = p["screen_w"] + 2.0 * p["screen_clear"]
    pkt_h = p["screen_h"] + 2.0 * p["screen_clear"]
    rabbet_w = p["case_w"] - 2.0 * p["rim_wall"]
    rabbet_h = p["case_h_base"] - 2.0 * p["rim_wall"]
    rabbet_r = max(1.5, p["case_r"] - p["rim_wall"])
    outer_y_shift = d["lanyard_ext"] / 2.0
    rabbet_z = p["front_face_t"] + d["cavity_depth"]

    outer = Location((0, outer_y_shift, 0)) * _rbox(
        p["case_w"], d["case_h_total"], d["case_t"], p["case_r"], ch_bot=p["case_chamfer"], ch_top=p["case_chamfer"]
    )

    cuts: list[Part] = []

    # 1. Front viewing window + subtle inner chamfer
    cuts.append(
        Location((0, p["win_y_offset"], -0.5)) * extrude(_rrect_face(p["win_w"], p["win_h"], p["win_r"]), amount=p["front_face_t"] + 1.0)
    )
    f_w0 = Location((0, p["win_y_offset"], -0.01)) * _rrect_face(p["win_w"] + 0.6, p["win_h"] + 0.6, p["win_r"] + 0.3)
    f_w1 = Location((0, p["win_y_offset"], 0.35)) * _rrect_face(p["win_w"], p["win_h"], p["win_r"])
    cuts.append(loft([f_w0, f_w1], ruled=True))

    # 2. Main screen & wiring cavity
    cuts.append(
        Location((0, 0, p["front_face_t"]))
        * extrude(_rrect_face(pkt_w, pkt_h, p["screen_r"] + p["screen_clear"]), amount=d["cavity_depth"] + p["back_plate_t"] + 1.0)
    )

    # 3. Local PCB protrusion relief
    pcb_rel_w = p["pcb_protrude"] + p["pcb_clear"] + 2.0
    pcb_rel_x = (pkt_w / 2.0 - 2.0) if p["pcb_local_side"] > 0 else (-pkt_w / 2.0 - p["pcb_protrude"] - p["pcb_clear"])
    cuts.append(
        Location((pcb_rel_x, pkt_h / 2.0 - p["pcb_zone_h"], p["front_face_t"] + p["screen_t"] + d["acrylic_t"] - 0.1))
        * Box(pcb_rel_w, p["pcb_zone_h"] - 1.5, d["cavity_depth"] + p["back_plate_t"] + 1.0, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 3b. Top FPC ribbon fold relief
    cuts.append(
        Location((-p["fpc_relief_w"] / 2.0, pkt_h / 2.0 - 1.0, p["front_face_t"] + 0.5))
        * Box(p["fpc_relief_w"], p["fpc_relief_d"] + 1.0, d["cavity_depth"] + p["back_plate_t"] + 1.0, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 4. Perimeter rabbet for case_back
    cuts.append(
        Location((0, 0, rabbet_z)) * extrude(_rrect_face(rabbet_w, rabbet_h, rabbet_r), amount=p["back_plate_t"] + 1.0)
    )

    # 4b. Hidden snap-fit clearance channels & catch pockets
    snap_pkt = _snap_pocket_x(p["snap_w"], p["snap_barb"], p["snap_h"], p["snap_barb"], clear=0.12)
    for sx in (-1.0, 1.0):
        for sy in SNAP_SIDE_YS:
            cuts.append(
                Location((sx * (d["back_w"] / 2.0 - p["snap_inset"] - p["snap_t"] / 2.0), sy, rabbet_z - p["snap_h"] / 2.0 - 0.2))
                * Box(p["snap_t"] + 0.40, p["snap_w"] + 0.5, p["snap_h"] + 0.5)
            )
            cuts.append(Location((sx * (d["back_w"] / 2.0 - p["snap_inset"]), sy, rabbet_z)) * _mirror_x(snap_pkt, sx))

    for tx in SNAP_TOP_XS:
        cuts.append(
            Location((tx, d["back_h"] / 2.0 - p["snap_inset"] - p["snap_t"] / 2.0, rabbet_z - p["snap_h"] / 2.0 - 0.2))
            * Box(p["snap_w"] + 0.5, p["snap_t"] + 0.40, p["snap_h"] + 0.5)
        )
        cuts.append(Location((tx, d["back_h"] / 2.0 - p["snap_inset"], rabbet_z)) * Rotation(0, 0, 90) * snap_pkt)

    # 5. Asymmetric 2x 4-pin female header slots on -Y bottom wall
    z_hdr_bot = d["hdr_z_center"] - d["hdr_slot_w"] / 2.0
    for hx in (-p["hdr_x1"], -p["hdr_x2"]):
        cuts.append(
            Location((hx - d["hdr_slot_len"] / 2.0, -p["case_h_base"] / 2.0 - 1.0, z_hdr_bot))
            * Box(
                d["hdr_slot_len"],
                (p["case_h_base"] - pkt_h) / 2.0 + 2.0,
                d["case_t"] - z_hdr_bot + 1.0,
                align=(Align.MIN, Align.MIN, Align.MIN),
            )
        )

    # 6. Optional badge lanyard slot
    if p["enable_lanyard_hole"]:
        lanyard_y = p["case_h_base"] / 2.0 + d["lanyard_ext"] - p["lanyard_top_bar"] - p["lanyard_slot_h"] / 2.0
        cuts.append(
            Location((0, lanyard_y, -0.5)) * extrude(_stadium_face(p["lanyard_slot_w"], p["lanyard_slot_h"]), amount=d["case_t"] + 1.0)
        )

    res = outer - Compound(children=cuts)
    res.label = "case_front"
    return res


# ============================================================================
# PART 2: case_back
# ============================================================================
def _build_case_back(p: dict[str, Any], d: dict[str, float]) -> Part:
    cradle_wall = 1.0
    cradle_h = d["hdr_slot_w"]
    pkt_h_half = (p["screen_h"] + 2.0 * p["screen_clear"]) / 2.0
    cradle_y_top = pkt_h_half - 0.35
    cradle_y_bot = p["case_h_base"] / 2.0 - d["hdr_pocket_d"]
    cradle_y_len = cradle_y_top - cradle_y_bot

    plate = _rbox(d["back_w"], d["back_h"], p["back_plate_t"], d["back_r"], ch_bot=0.4, ch_top=0.0)
    pry_notch = Location((0, -d["back_h"] / 2.0 - 0.5, -0.1)) * extrude(_rrect_face(10.0, 2.4, 1.0), amount=0.7)
    plate = plate - pry_notch

    adds: list[Part] = []
    clip = _snap_clip_x(p["snap_w"], p["snap_t"], p["snap_h"], p["snap_barb"])
    for sx in (-1.0, 1.0):
        for sy in SNAP_SIDE_YS:
            adds.append(
                Location((sx * (d["back_w"] / 2.0 - p["snap_inset"] - p["snap_t"]), -sy, p["back_plate_t"] - 0.01))
                * _mirror_x(clip, sx)
            )
    for tx in SNAP_TOP_XS:
        adds.append(
            Location((tx, -d["back_h"] / 2.0 + p["snap_inset"] + p["snap_t"], p["back_plate_t"] - 0.01))
            * Rotation(0, 0, -90)
            * clip
        )

    for hx in (-p["hdr_x1"], -p["hdr_x2"]):
        adds.append(
            Location((hx - d["hdr_slot_len"] / 2.0 - cradle_wall, cradle_y_bot, p["back_plate_t"] - 0.01))
            * Box(cradle_wall, cradle_y_len, cradle_h, align=(Align.MIN, Align.MIN, Align.MIN))
        )
        adds.append(
            Location((hx + d["hdr_slot_len"] / 2.0, cradle_y_bot, p["back_plate_t"] - 0.01))
            * Box(cradle_wall, cradle_y_len, cradle_h, align=(Align.MIN, Align.MIN, Align.MIN))
        )

    rib_h = p["behind_screen_t"] - 0.35
    for sx in (-1.0, 1.0):
        adds.append(
            Location((sx * (p["screen_w"] / 2.0 - 1.1) - 0.55, -4.0, p["back_plate_t"] - 0.01))
            * Box(1.1, 24.0, rib_h, align=(Align.MIN, Align.MIN, Align.MIN))
        )

    res = plate.fuse(*adds)
    res.label = "case_back"
    return res


# ============================================================================
# PART 3: dock_body
# ============================================================================
def _dock_slab_loc(p: dict[str, Any]) -> Location:
    return Location((0.0, p["well_y_center"], p["well_floor_z"])) * Rotation(-p["dock_tilt"], 0.0, 0.0)


def _build_dock_body_upright(p: dict[str, Any], d: dict[str, float]) -> Part:
    bot_lip_w = p["dock_w_bot"] - 2.0 * p["dock_bot_inset"]
    bot_lip_d = p["dock_d_bot"] - 2.0 * p["dock_bot_inset"]
    bot_lip_r = max(2.0, p["dock_r_bot"] - p["dock_bot_inset"])
    hdr_y_in_slab = -d["case_t"] / 2.0 + d["hdr_z_center"]

    dock_wall_t = 3.8
    dock_top_t = 2.2
    well_boss_w = d["well_w"] + 4.8
    well_boss_t = d["well_t"] + 4.8
    slab_loc = _dock_slab_loc(p)

    # 1. Hollow thin-walled outer shell
    outer_shell = _dock_outer_solid(p, inset=0.0, z0=0.0, z1=p["dock_h"], top_bevel=0.8, bot_chamfer=0.6)
    inner_void = _dock_outer_solid(
        p, inset=dock_wall_t, z0=p["dock_bot_t"] - 0.1, z1=p["dock_h"] - dock_top_t, top_bevel=0.6, bot_chamfer=0.0
    )
    shell = outer_shell - inner_void

    # 2. Internal reinforced cradle well boss
    outer_clip = _dock_outer_solid(p, inset=0.01, z0=0.0, z1=p["dock_h"], top_bevel=0.8, bot_chamfer=0.6)
    well_boss_raw = slab_loc * Location((0, 0, -p["well_floor_t"])) * extrude(_rrect_face(well_boss_w, well_boss_t, 2.4), amount=25.0)
    well_boss = outer_clip & well_boss_raw
    body = shell + well_boss

    cuts: list[Part] = []

    # 3. Recessed bottom lip
    cuts.append(
        Location((0, 0, -0.1)) * extrude(_rrect_face(bot_lip_w, bot_lip_d, bot_lip_r), amount=p["dock_bot_t"] + 0.1)
    )

    # 4. Tilted cradle well + lead-in flare + male header slots
    cuts.append(slab_loc * extrude(_rrect_face(d["well_w"], d["well_t"], 0.8), amount=40.0))
    f_fl0 = Location((0, 0, p["well_depth"] - 1.2)) * _rrect_face(d["well_w"], d["well_t"], 0.8)
    f_fl1 = Location((0, 0, p["well_depth"] + 1.0)) * _rrect_face(d["well_w"] + 2.2, d["well_t"] + 2.2, 1.8)
    flare = loft([f_fl0, f_fl1], ruled=True) + extrude(f_fl1, amount=0.1)
    cuts.append(slab_loc * flare)

    for hx in (p["hdr_x1"], p["hdr_x2"]):
        cuts.append(
            slab_loc
            * Location((hx - p["hdr_m_slot_len"] / 2.0, hdr_y_in_slab - p["hdr_m_slot_w"] / 2.0, -p["well_floor_t"] - 4.0))
            * Box(p["hdr_m_slot_len"], p["hdr_m_slot_w"], p["well_floor_t"] + 4.5, align=(Align.MIN, Align.MIN, Align.MIN))
        )

    # 5. Rear USB-C port window (+Y face)
    usbc_face = Plane.XZ.offset(-(p["dock_d_bot"] / 2.0 - 5.0)) * Location((0, p["usbc_z_center"])) * _rrect_face(p["usbc_w"], p["usbc_h"], 1.5)
    cuts.append(extrude(usbc_face, amount=10.0, dir=(0, 1, 0)))

    # 5b. Local rear ESP32-C3 board pocket
    cuts.append(
        Location((-(p["esp_w"] + 1.4) / 2.0, bot_lip_d / 2.0 - 6.0, p["dock_bot_t"] - 0.1))
        * Box(p["esp_w"] + 1.4, 6.4, 5.4, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 6. 4 internal snap-fit clearance channels & catch pockets
    dock_pkt = _extrude_xz_poly([(-0.6, -1.15), (0.92, -0.55), (0.92, 0.55), (-0.6, 1.15)], 8.5)
    for sx in (-1.0, 1.0):
        for sy in DOCK_SNAP_YS:
            cuts.append(
                Location((sx * (bot_lip_w / 2.0 - p["dock_bot_clear"] - 0.65), sy, p["dock_bot_t"] + 2.3))
                * Box(1.65, 8.5, 4.8)
            )
            cuts.append(
                Location((sx * (bot_lip_w / 2.0 - p["dock_bot_clear"]), sy, p["dock_bot_t"] + 3.3)) * _mirror_x(dock_pkt, sx)
            )

    res = body - Compound(children=cuts)
    res.label = "dock_body_upright"
    return res


def _build_dock_body(p: dict[str, Any], d: dict[str, float]) -> Part:
    upright = _build_dock_body_upright(p, d)
    res = Location((0, 0, p["dock_h"])) * Rotation(180, 0, 0) * upright
    res.label = "dock_body"
    return res


# ============================================================================
# PART 4: dock_bottom
# ============================================================================
def _build_dock_bottom(p: dict[str, Any]) -> Part:
    plate_w = p["dock_w_bot"] - 2.0 * p["dock_bot_inset"] - 2.0 * p["dock_bot_clear"]
    plate_d = p["dock_d_bot"] - 2.0 * p["dock_bot_inset"] - 2.0 * p["dock_bot_clear"]
    plate_r = max(2.0, p["dock_r_bot"] - p["dock_bot_inset"] - p["dock_bot_clear"])

    esp_pkt_w = p["esp_w"] + 2.0 * p["esp_clear"]
    esp_pkt_len = p["esp_len"] + 2.0 * p["esp_clear"]
    esp_y_rear = plate_d / 2.0 + 0.2
    esp_y_front = esp_y_rear - esp_pkt_len

    plate = _rbox(plate_w, plate_d, p["dock_bot_t"], plate_r, ch_bot=0.4, ch_top=0.0)
    adds: list[Part] = []

    clip = _snap_clip_x(8.0, 1.3, 4.2, 0.75)
    for sx in (-1.0, 1.0):
        for sy in DOCK_SNAP_YS:
            adds.append(
                Location((sx * (plate_w / 2.0 - 1.3), sy, p["dock_bot_t"] - 0.01)) * _mirror_x(clip, sx)
            )

    # ESP32-C3 locating cradle
    esp_rail_y_end = (p["dock_d_bot"] - 2.0 * p["dock_bot_inset"] - 4.0) / 2.0 - 2.6
    esp_rail_len = esp_rail_y_end - esp_y_front
    rail_outer = Location((-esp_pkt_w / 2.0 - p["esp_rail_t"], esp_y_front - p["esp_rail_t"], p["dock_bot_t"] - 0.05)) * Box(
        esp_pkt_w + 2.0 * p["esp_rail_t"],
        esp_rail_len + p["esp_rail_t"],
        p["esp_rail_h"] + 0.05,
        align=(Align.MIN, Align.MIN, Align.MIN),
    )
    rail_inner = Location((-esp_pkt_w / 2.0, esp_y_front, p["dock_bot_t"] - 0.1)) * Box(
        esp_pkt_w,
        esp_rail_len + 1.0,
        p["esp_rail_h"] + 0.2,
        align=(Align.MIN, Align.MIN, Align.MIN),
    )
    adds.append(rail_outer - rail_inner)

    # Counterweight rings
    for wx in (-23.5, 23.5):
        ring_out = Location((wx, 9.0, p["dock_bot_t"] - 0.01)) * Cylinder(23.0 / 2.0, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        ring_in = Location((wx, 9.0, p["dock_bot_t"] - 0.11)) * Cylinder(20.8 / 2.0, 2.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
        adds.append(ring_out - ring_in)

    res = plate.fuse(*adds)
    res.label = "dock_bottom"
    return res


# ============================================================================
# Assembly & Ghosts
# ============================================================================
def _build_assembly(p: dict[str, Any], d: dict[str, float]) -> Compound:
    dock_up = _build_dock_body_upright(p, d)
    dock_up.color = Color(0.92, 0.93, 0.95, 1.0)
    dock_bot = _build_dock_bottom(p)
    dock_bot.color = Color(0.78, 0.80, 0.84, 1.0)

    slab_loc = _dock_slab_loc(p)
    # OpenSCAD: translate([0, -case_t/2, case_h_base/2]) rotate([90, 0, 180])
    # Note: OpenSCAD rotate([rx, ry, rz]) applies Rz * Ry * Rx
    case_pose = slab_loc * Location((0, -d["case_t"] / 2.0, p["case_h_base"] / 2.0)) * Rotation(0, 0, 180) * Rotation(90, 0, 0)
    cf = case_pose * _build_case_front(p, d)
    cf.color = Color(0.22, 0.24, 0.28, 1.0)
    cb = case_pose * Location((0, 0, d["case_t"])) * Rotation(180, 0, 0) * _build_case_back(p, d)
    cb.color = Color(0.32, 0.35, 0.40, 1.0)

    # Ghosts: headers + ESP32-C3
    hdr_y_in_slab = -d["case_t"] / 2.0 + d["hdr_z_center"]
    hdr_f_list = []
    hdr_m_list = []
    for hx in (p["hdr_x1"], p["hdr_x2"]):
        hdr_f_list.append(
            slab_loc
            * Location((hx - p["hdr_f_len"] / 2.0, hdr_y_in_slab - p["hdr_f_w"] / 2.0, 0.2))
            * Box(p["hdr_f_len"], p["hdr_f_w"], p["hdr_f_depth"], align=(Align.MIN, Align.MIN, Align.MIN))
        )
        for pin_idx in (-1.5, -0.5, 0.5, 1.5):
            hdr_m_list.append(
                slab_loc
                * Location((hx + pin_idx * 2.54 - 0.32, hdr_y_in_slab - 0.32, -3.5))
                * Box(0.64, 0.64, 9.5, align=(Align.MIN, Align.MIN, Align.MIN))
            )
    hdr_f = Compound(label="female_headers", children=hdr_f_list)
    hdr_f.color = Color(0.15, 0.15, 0.18, 1.0)
    hdr_m = Compound(label="male_pins", children=hdr_m_list)
    hdr_m.color = Color(0.85, 0.72, 0.25, 1.0)

    plate_d = p["dock_d_bot"] - 2.0 * p["dock_bot_inset"] - 2.0 * p["dock_bot_clear"]
    esp_y_rear = plate_d / 2.0 + 0.2
    esp_pcb = Location((-p["esp_w"] / 2.0, esp_y_rear - p["esp_len"], p["dock_bot_t"] + 0.2)) * Box(
        p["esp_w"], p["esp_len"], 1.6, align=(Align.MIN, Align.MIN, Align.MIN)
    )
    esp_pcb.color = Color(0.12, 0.45, 0.22, 1.0)
    esp_pcb.label = "esp32_pcb"

    esp_usbc = Location((-4.5, esp_y_rear - 5.5, p["dock_bot_t"] + 1.8)) * Box(
        9.0, 7.5, 3.2, align=(Align.MIN, Align.MIN, Align.MIN)
    )
    esp_usbc.color = Color(0.75, 0.75, 0.78, 1.0)
    esp_usbc.label = "esp32_usbc"

    return Compound(label="assembly", children=[dock_up, dock_bot, cf, cb, hdr_f, hdr_m, esp_pcb, esp_usbc])


def build(part: str = "assembly", **overrides: Any) -> Part | Compound:
    p = {**PARAMS, **overrides}
    d = _derived(p)

    if part == "case_front":
        return _build_case_front(p, d)
    if part == "case_back":
        return _build_case_back(p, d)
    if part == "dock_body":
        return _build_dock_body(p, d)
    if part == "dock_bottom":
        return _build_dock_bottom(p)
    if part == "assembly":
        return _build_assembly(p, d)
    if part == "assembly_cutaway":
        cut = Location((-17.0, -60.0, -5.0)) * Box(100.0, 140.0, 140.0, align=(Align.MIN, Align.MIN, Align.MIN))
        asm = _build_assembly(p, d)
        sliced = []
        for child in asm.children:
            c_cut = child - cut
            if c_cut.solids():
                c_cut.color = child.color
                c_cut.label = child.label
                sliced.append(c_cut)
        return Compound(label="assembly_cutaway", children=sliced)
    raise ValueError(f"Unknown part: {part}")
