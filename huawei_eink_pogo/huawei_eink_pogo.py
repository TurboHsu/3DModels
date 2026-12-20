"""Huawei 3.7" Color E-Ink Ultra-Thin Magnetic Pogo-Pin Frame & Compact Dock (V2).

Standalone variant of huawei_eink redesigned for an 8-pin 2.54mm-pitch magnetic
Pogo-Pin connector with mounting ears and pre-soldered wire leads:
- Ultra-thin 7.0 mm shell (70.6 x 99.8 x 7.0 mm) with minimal bottom chin
- Tool-free / screw-free ear-trap retention in both screen shell and dock
- 4x hidden internal D6x2 fridge magnet pockets in case_back
- Compact front-baffle-free 12-deg magnetic dock (50 x 38 mm) for ESP32-C3 Mini Pro
"""

from __future__ import annotations

import math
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
    fillet,
    loft,
    mirror,
)

# ============================================================================
# Default Parameters (units: mm)
# ============================================================================
PARAMS: dict[str, Any] = {
    # User toggles (lanyard OFF by default per request)
    "enable_lanyard_hole": False,
    "enable_acrylic": False,
    # E-Ink panel & PCB (identical to huawei_eink V1)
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
    # Optional badge lanyard slot
    "lanyard_slot_w": 15.2,
    "lanyard_slot_h": 3.2,
    "lanyard_top_bar": 3.0,
    # 8-pin 2.54mm magnetic Pogo-Pin connector with ears (caliper measured)
    "pogo_pitch": 2.54,
    "pogo_body_l": 28.7,      # Main black PA9T body length (excl. ears)
    "pogo_total_l": 35.2,     # Total length incl. both ears
    "pogo_body_w": 4.5,       # Front-to-back body thickness
    "pogo_body_h": 3.9,       # Mating face to rear of center body
    "pogo_ear_step": 2.0,     # Exact measured distance: mating face to front of ears
    "pogo_ear_t": 1.0,        # Exact measured ear flange thickness
    "pogo_fit_clear_xy": 0.35,
    "pogo_ear_clear_l": 0.50,
    "pogo_fit_clear_z": 0.25,
    "pogo_depth_clear": 0.25,
    "pogo_wire_ch_w": 24.0,   # Open wire pass-through width behind glass
    "glass_stop_wall": 1.10,  # Bottom glass stop ledge separating pogo & glass
    # E-Ink shell (minimal envelope: 70.6 x 99.8 x 7.0 mm)
    "case_w": 70.6,
    "case_y_top_base": 48.8,  # Same tight top edge as V1 (1.65 mm at FPC relief)
    "case_r": 5.5,
    "case_chamfer": 0.6,
    "front_face_t": 0.8,
    "behind_screen_t": 3.8,   # Accommodates 4.5 mm pogo + wires + D6x2 magnets
    "back_plate_t": 1.2,
    "rim_wall": 1.3,
    "back_clear": 0.15,
    # 4x D6x2 fridge magnet pockets inside case_back
    "enable_fridge_magnets": True,
    "mag_d": 6.0,
    "mag_h": 2.0,
    "mag_clear_xy": 0.30,
    "mag_clear_z": 0.15,
    "mag_skin": 0.60,         # Smooth outer back skin (3 layers @ 0.20 mm)
    "mag_wall": 1.20,
    # Shell snap-fits (PETG 45-deg hidden clips)
    "snap_w": 7.0,
    "snap_t": 1.15,
    "snap_h": 3.4,
    "snap_barb": 0.55,
    "snap_inset": 0.42,
    # Compact front-baffle-free magnetic dock
    "dock_w": 50.0,
    "dock_d": 38.0,
    "dock_r": 7.0,
    "dock_tilt": 12.0,
    "dock_pad_y": -13.8,      # Center Y of tilted screen bottom face
    "dock_pad_z": 14.0,       # Center Z of tilted screen bottom face
    "dock_backrest_h": 14.5,  # Sculpted backrest rise along tilted screen back
    "dock_backrest_clear": 0.25,
    "dock_rear_h": 12.5,      # Vertical rear face height (houses USB-C port)
    "dock_wall_t": 3.0,
    "dock_pogo_protrude": 0.15,  # +0.15 mm proud seating (absorbs underside support roughness -> flush/proud)
    # ESP32-C3 Mini Pro
    "esp_len": 25.5,
    "esp_w": 18.0,
    "esp_clear": 0.30,
    "esp_rail_h": 2.6,
    "esp_rail_t": 1.6,
    # Rear USB-C port window (thin 1.2 mm local rear wall + generous boot-relief bevel)
    "usbc_wall_t": 1.2,
    "usbc_w": 12.8,
    "usbc_h": 6.2,
    "usbc_bevel_w": 14.6,
    "usbc_bevel_h": 8.0,
    "usbc_bevel_d": 0.6,
    "usbc_z_center": 5.5,
    # Dock bottom cover (long tapered low-strain PETG snap-fits, ~1.4% peak strain)
    "dock_bot_t": 2.0,
    "dock_bot_inset": 2.8,
    "dock_bot_clear": 0.16,
    "dock_snap_w": 6.5,
    "dock_snap_t_root": 1.35,
    "dock_snap_t_tip": 0.85,
    "dock_snap_h": 8.4,
    "dock_snap_barb": 0.48,
}

SNAP_SIDE_YS = (-36.0, 4.0)
SNAP_TOP_XS = (-20.0, 20.0)
MAG_XS = (-23.0, 23.0)
MAG_YS_FRONT = (-34.0, 7.0)
DOCK_SNAP_YS = (-5.5, 8.5)


def _derived(p: dict[str, Any]) -> dict[str, float]:
    acrylic_t = 0.35 if p["enable_acrylic"] else 0.0
    lanyard_ext = 5.8 if p["enable_lanyard_hole"] else 0.0

    pkt_w = p["screen_w"] + 2.0 * p["screen_clear"]
    pkt_h = p["screen_h"] + 2.0 * p["screen_clear"]

    pogo_slot_l = p["pogo_body_l"] + p["pogo_fit_clear_xy"]
    pogo_ear_slot_l = p["pogo_total_l"] + p["pogo_ear_clear_l"]
    pogo_slot_w = p["pogo_body_w"] + p["pogo_fit_clear_z"]
    pogo_pocket_d = p["pogo_body_h"] + p["pogo_depth_clear"]

    # Minimal chin: screen pocket bottom - glass stop wall - pogo pocket depth
    case_y_bot = -(pkt_h / 2.0) - p["glass_stop_wall"] - pogo_pocket_d
    case_y_top_base = p["case_y_top_base"]
    case_h_base = case_y_top_base - case_y_bot
    case_y_mid_base = (case_y_top_base + case_y_bot) / 2.0
    case_h_total = case_h_base + lanyard_ext
    outer_y_shift = case_y_mid_base + lanyard_ext / 2.0

    cavity_depth = p["screen_t"] + acrylic_t + p["behind_screen_t"]
    rabbet_z = p["front_face_t"] + cavity_depth
    case_t = rabbet_z + p["back_plate_t"]

    # Pogo connector sits flush against rabbet_z so case_back clamps it directly
    pogo_z_top = rabbet_z
    pogo_z_bot = rabbet_z - pogo_slot_w
    pogo_z_center = (pogo_z_top + pogo_z_bot) / 2.0

    back_w = p["case_w"] - 2.0 * p["rim_wall"] - 2.0 * p["back_clear"]
    back_h = case_h_base - 2.0 * p["rim_wall"] - 2.0 * p["back_clear"]
    back_r = max(1.5, p["case_r"] - p["rim_wall"] - p["back_clear"])

    # Compile-time safety assertions
    assert pogo_z_bot >= p["front_face_t"] + 0.20, f"Front wall at pogo too thin: {pogo_z_bot}"
    assert p["case_w"] / 2.0 - (pkt_w / 2.0 + p["pcb_protrude"] + p["pcb_clear"]) >= 1.35, "PCB side wall too thin"
    assert case_y_top_base - (pkt_h / 2.0 + p["fpc_relief_d"]) >= 1.50, "Top FPC wall too thin"
    assert p["mag_skin"] + p["mag_h"] + p["mag_clear_z"] - p["back_plate_t"] <= p["behind_screen_t"] - 1.8, (
        "Magnet bosses encroach on behind-screen cavity"
    )
    assert p["dock_w"] - 2.0 * p["dock_wall_t"] >= pogo_ear_slot_l + 4.0, "Dock too narrow for pogo ears"

    return {
        "acrylic_t": acrylic_t,
        "lanyard_ext": lanyard_ext,
        "pkt_w": pkt_w,
        "pkt_h": pkt_h,
        "pogo_slot_l": pogo_slot_l,
        "pogo_ear_slot_l": pogo_ear_slot_l,
        "pogo_slot_w": pogo_slot_w,
        "pogo_pocket_d": pogo_pocket_d,
        "case_y_bot": case_y_bot,
        "case_y_top_base": case_y_top_base,
        "case_h_base": case_h_base,
        "case_y_mid_base": case_y_mid_base,
        "case_h_total": case_h_total,
        "outer_y_shift": outer_y_shift,
        "cavity_depth": cavity_depth,
        "rabbet_z": rabbet_z,
        "case_t": case_t,
        "pogo_z_top": pogo_z_top,
        "pogo_z_bot": pogo_z_bot,
        "pogo_z_center": pogo_z_center,
        "back_w": back_w,
        "back_h": back_h,
        "back_r": back_r,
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


def _extrude_xz_poly(pts_xz: list[tuple[float, float]], width_y: float) -> Part:
    pts_3d = [(x, -width_y / 2.0, z) for x, z in pts_xz]
    face = Face(Wire.make_polygon(pts_3d))
    return extrude(face, amount=width_y, dir=(0, 1, 0))


def _extrude_yz_poly(pts_yz: list[tuple[float, float]], width_x: float) -> Part:
    pts_3d = [(-width_x / 2.0, y, z) for y, z in pts_yz]
    face = Face(Wire.make_polygon(pts_3d))
    return extrude(face, amount=width_x, dir=(1, 0, 0))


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


def _dock_snap_clip_x(w: float, t_root: float, t_tip: float, h: float, barb: float) -> Part:
    """Long tapered PETG snap-fit (~1.4% max strain) with 29-deg lead-in and 45-deg releasable catch."""
    z_ramp_h = barb * 1.80
    z_flat_h = 0.35
    z_flat1 = h - z_ramp_h
    z_flat0 = z_flat1 - z_flat_h
    z_barb_bot = z_flat0 - barb
    pts = [
        (-0.45, 0.0),
        (t_root, 0.0),
        (t_root, z_barb_bot),
        (t_root + barb, z_flat0),
        (t_root + barb, z_flat1),
        (t_root, h),
        (t_root - t_tip, h),
        (0.0, 0.90),
    ]
    return _extrude_xz_poly(pts, w)


def _dock_snap_pocket_x(w: float, barb: float, clear: float = 0.16) -> Part:
    """Matching asymmetric catch pocket in dock_body inner wall for the long tapered snap-fit."""
    d = barb + clear
    z_bot = -(barb + 0.35)
    z_top = barb * 1.80 + 0.35
    pts = [
        (-0.8, z_bot),
        (0.0, z_bot),
        (d, -0.35),
        (d, 0.38),
        (0.0, z_top),
        (-0.8, z_top),
    ]
    return _extrude_xz_poly(pts, w + 0.8)


def _mirror_x(shape: Part, sx: float) -> Part:
    return mirror(shape, Plane.YZ) if sx < 0 else shape


# ============================================================================
# PART 1: case_front (printed face-down at Z = 0, zero supports)
# ============================================================================
def _build_case_front(p: dict[str, Any], d: dict[str, float]) -> Part:
    pkt_w = d["pkt_w"]
    pkt_h = d["pkt_h"]
    rabbet_w = p["case_w"] - 2.0 * p["rim_wall"]
    rabbet_h = d["case_h_base"] - 2.0 * p["rim_wall"]
    rabbet_r = max(1.5, p["case_r"] - p["rim_wall"])
    rabbet_z = d["rabbet_z"]

    outer = Location((0, d["outer_y_shift"], 0)) * _rbox(
        p["case_w"],
        d["case_h_total"],
        d["case_t"],
        p["case_r"],
        ch_bot=p["case_chamfer"],
        ch_top=p["case_chamfer"],
    )

    cuts: list[Part] = []

    # 1. Front viewing window + subtle front bevel
    cuts.append(
        Location((0, p["win_y_offset"], -0.5))
        * extrude(_rrect_face(p["win_w"], p["win_h"], p["win_r"]), amount=p["front_face_t"] + 1.0)
    )
    f_w0 = Location((0, p["win_y_offset"], -0.01)) * _rrect_face(p["win_w"] + 0.6, p["win_h"] + 0.6, p["win_r"] + 0.3)
    f_w1 = Location((0, p["win_y_offset"], 0.35)) * _rrect_face(p["win_w"], p["win_h"], p["win_r"])
    cuts.append(loft([f_w0, f_w1], ruled=True))

    # 2. Main screen & behind-screen wiring cavity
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

    # 4. Perimeter rabbet for case_back (centered at case_y_mid_base)
    cuts.append(
        Location((0, d["case_y_mid_base"], rabbet_z))
        * extrude(_rrect_face(rabbet_w, rabbet_h, rabbet_r), amount=p["back_plate_t"] + 1.0)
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

    top_back_y = d["case_y_mid_base"] + d["back_h"] / 2.0
    for tx in SNAP_TOP_XS:
        cuts.append(
            Location((tx, top_back_y - p["snap_inset"] - p["snap_t"] / 2.0, rabbet_z - p["snap_h"] / 2.0 - 0.2))
            * Box(p["snap_w"] + 0.5, p["snap_t"] + 0.40, p["snap_h"] + 0.5)
        )
        cuts.append(Location((tx, top_back_y - p["snap_inset"], rabbet_z)) * Rotation(0, 0, 90) * snap_pkt)

    # 5. Bottom chin: centered 8-pin magnetic Pogo-Pin female pocket + ear trap + wire channel
    y_bot = d["case_y_bot"]
    y_ear_front = y_bot + p["pogo_ear_step"] - 0.05  # 1.95 mm solid pull-out shoulder (mating face +0.05 flush)
    y_ear_back = y_bot + p["pogo_ear_step"] + p["pogo_ear_t"] + 0.15  # 3.15 mm positive backstop behind 1.0 mm ears
    y_body_back = y_bot + d["pogo_pocket_d"]  # 4.15 mm pocket for center rear body
    z_pogo_bot = d["pogo_z_bot"]
    z_cut_h = d["case_t"] - z_pogo_bot + 1.0

    # 5a. Bottom mating aperture & center body cavity (open to +Z for zero overhang; rear closed flush by case_back tab)
    cuts.append(
        Location((-d["pogo_slot_l"] / 2.0, y_bot - 1.0, z_pogo_bot))
        * Box(d["pogo_slot_l"], d["pogo_pocket_d"] + 1.0, z_cut_h, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 5b. Internal ear slot tightly capturing the 1.0 mm ears between y_ear_front (1.95) and y_ear_back (3.15)
    cuts.append(
        Location((-d["pogo_ear_slot_l"] / 2.0, y_ear_front, z_pogo_bot))
        * Box(d["pogo_ear_slot_l"], y_ear_back - y_ear_front, z_cut_h, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 5c. Wire pass-through channel behind the screen glass (keeps 1.1 mm glass stop ledge at Z < 2.15)
    z_wire_ch = p["front_face_t"] + p["screen_t"] + d["acrylic_t"] + 0.15
    cuts.append(
        Location((-p["pogo_wire_ch_w"] / 2.0, y_body_back - 0.2, z_wire_ch))
        * Box(p["pogo_wire_ch_w"], p["glass_stop_wall"] + 1.0, d["case_t"] - z_wire_ch + 1.0, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 6. Optional badge lanyard slot
    if p["enable_lanyard_hole"]:
        lanyard_y = d["case_y_top_base"] + d["lanyard_ext"] - p["lanyard_top_bar"] - p["lanyard_slot_h"] / 2.0
        cuts.append(
            Location((0, lanyard_y, -0.5))
            * extrude(_stadium_face(p["lanyard_slot_w"], p["lanyard_slot_h"]), amount=d["case_t"] + 1.0)
        )

    res = outer - Compound(children=cuts)
    res.label = "case_front"
    return res


# ============================================================================
# PART 2: case_back (printed exterior-down at Z = 0, zero supports)
# ============================================================================
def _build_case_back(p: dict[str, Any], d: dict[str, float]) -> Part:
    plate = _rbox(d["back_w"], d["back_h"], p["back_plate_t"], d["back_r"], ch_bot=0.4, ch_top=0.0)

    # Subtle pry notch on top edge (case_back -Y maps to case_front +Y top)
    pry_notch = Location((0, -d["back_h"] / 2.0 - 0.5, -0.1)) * extrude(_rrect_face(10.0, 2.4, 1.0), amount=0.7)
    plate = plate - pry_notch

    adds: list[Part] = []

    # 1. Flush bottom rear closure tab covering the case_front pogo cutout
    tab_w = d["pogo_slot_l"] - 0.30
    tab_y_end = d["case_y_mid_base"] - d["case_y_bot"]  # maps to yf = case_y_bot
    tab_y_start = d["back_h"] / 2.0 - 0.8
    tab_len = tab_y_end - tab_y_start
    tab = Location((-tab_w / 2.0, tab_y_start, 0.0)) * Box(
        tab_w, tab_len, p["back_plate_t"], align=(Align.MIN, Align.MIN, Align.MIN)
    )
    # Match exterior bottom edge chamfer along the tab's outer edge (Y = tab_y_end, Z = 0)
    tab_ch_cut = Location((0, tab_y_end, 0)) * _extrude_yz_poly([(-0.45, -0.1), (0.2, -0.1), (0.2, 0.55)], tab_w + 1.0)
    adds.append(tab - tab_ch_cut)

    # 2. Gentle ear clamping pads (hold 4.5 mm pogo snug with ~0.10 mm clearance over the 1.0 mm ears)
    ear_pad_y0 = d["case_y_mid_base"] - (d["case_y_bot"] + p["pogo_ear_step"] + p["pogo_ear_t"] + 0.05)
    ear_pad_y1 = d["case_y_mid_base"] - (d["case_y_bot"] + p["pogo_ear_step"])
    for sx in (-1.0, 1.0):
        adds.append(
            Location((sx * 16.0 - 1.3, ear_pad_y0, p["back_plate_t"] - 0.01))
            * Box(2.6, ear_pad_y1 - ear_pad_y0, 0.16, align=(Align.MIN, Align.MIN, Align.MIN))
        )

    # 3. 6x hidden PETG snap-fit clips
    clip = _snap_clip_x(p["snap_w"], p["snap_t"], p["snap_h"], p["snap_barb"])
    for sx in (-1.0, 1.0):
        for sy in SNAP_SIDE_YS:
            yb = d["case_y_mid_base"] - sy
            adds.append(
                Location((sx * (d["back_w"] / 2.0 - p["snap_inset"] - p["snap_t"]), yb, p["back_plate_t"] - 0.01))
                * _mirror_x(clip, sx)
            )
    for tx in SNAP_TOP_XS:
        adds.append(
            Location((tx, -d["back_h"] / 2.0 + p["snap_inset"] + p["snap_t"], p["back_plate_t"] - 0.01))
            * Rotation(0, 0, -90)
            * clip
        )

    # 4. Screen gentle hold-down ribs along left/right glass edges (centered between side snaps)
    rib_h = p["behind_screen_t"] - 0.45
    rib_y_center = d["case_y_mid_base"] - (-16.0)
    for sx in (-1.0, 1.0):
        adds.append(
            Location((sx * (p["screen_w"] / 2.0 - 1.1) - 0.55, rib_y_center - 10.0, p["back_plate_t"] - 0.01))
            * Box(1.1, 20.0, rib_h, align=(Align.MIN, Align.MIN, Align.MIN))
        )

    # 5. 4x hidden D6x2 fridge magnet bosses (blind pockets open on inside, 0.6 mm outer skin)
    mag_cuts: list[Part] = []
    if p["enable_fridge_magnets"]:
        mag_bore_r = (p["mag_d"] + p["mag_clear_xy"]) / 2.0
        mag_boss_r = mag_bore_r + p["mag_wall"]
        mag_boss_h = p["mag_skin"] + p["mag_h"] + p["mag_clear_z"]
        for mx in MAG_XS:
            for my_f in MAG_YS_FRONT:
                my_b = d["case_y_mid_base"] - my_f
                adds.append(
                    Location((mx, my_b, p["back_plate_t"] - 0.05))
                    * Cylinder(mag_boss_r, mag_boss_h - p["back_plate_t"] + 0.05, align=(Align.CENTER, Align.CENTER, Align.MIN))
                )
                mag_cuts.append(
                    Location((mx, my_b, p["mag_skin"]))
                    * Cylinder(mag_bore_r, mag_boss_h - p["mag_skin"] + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
                )

    res = plate.fuse(*adds)
    if mag_cuts:
        res = res - Compound(children=mag_cuts)
    res.label = "case_back"
    return res


# ============================================================================
# PART 3: dock_body (ultra-compact front-baffle-free 12-deg magnetic dock)
# ============================================================================
def _dock_slab_loc(p: dict[str, Any]) -> Location:
    return Location((0.0, p["dock_pad_y"], p["dock_pad_z"])) * Rotation(-p["dock_tilt"], 0.0, 0.0)


def _dock_profile_pts(p: dict[str, Any], d: dict[str, float], inset: float = 0.0) -> list[tuple[float, float]]:
    """Build the sculpted YZ cross-section of the compact magnetic dock."""
    tilt = math.radians(p["dock_tilt"])
    st, ct = math.sin(tilt), math.cos(tilt)
    y_front = -p["dock_d"] / 2.0 + inset
    y_rear = p["dock_d"] / 2.0 - inset

    # Screen bottom face runs along y_slab at z_slab = 0
    # Backrest front face is at y_slab = case_t/2 + dock_backrest_clear
    y_slab_heel = d["case_t"] / 2.0 + p["dock_backrest_clear"]
    y_heel = p["dock_pad_y"] + y_slab_heel * ct
    z_heel = p["dock_pad_z"] - y_slab_heel * st

    # Landing pad plane: z(y) = z_heel - (y - y_heel) * tan(tilt)
    # Offset downward by inset/cos(tilt) when creating inner hollow shell
    pad_z_offset = inset / ct
    z_front_pad = z_heel - (y_front - y_heel) * math.tan(tilt) - pad_z_offset

    # Heel point shifted inward along both pad normal and backrest normal when inset > 0
    # Backrest normal points toward (-ct, +st); pad normal points toward (+st, +ct)
    y_heel_in = y_heel + inset * (ct - st)
    z_heel_in = z_heel - inset * (st + ct)

    # Top of backrest along the 12-deg tilted back surface
    bh = max(4.0, p["dock_backrest_h"] - inset * 1.4)
    y_crest_f = y_heel_in + bh * st
    z_crest_f = z_heel_in + bh * ct

    # Sculpted crest top width (~4.2 mm on outer shell)
    crest_thick = max(1.8, 4.4 - 1.3 * inset)
    y_crest_b = y_crest_f + crest_thick
    z_crest_b = z_crest_f - 0.5

    # Rear vertical wall top (clean flat face for USB-C port)
    z_rear_top = max(p["dock_bot_t"] + 5.8, p["dock_rear_h"] - inset * 0.8)

    z_bot = p["dock_bot_t"] - 0.1 if inset > 0 else 0.0

    return [
        (y_front, z_bot),
        (y_rear, z_bot),
        (y_rear, z_rear_top),
        (y_crest_b, z_crest_b),
        (y_crest_f, z_crest_f),
        (y_heel_in, z_heel_in),
        (y_front, z_front_pad),
    ]


def _dock_outer_solid(p: dict[str, Any], d: dict[str, float], inset: float = 0.0, apply_fillet: bool = True) -> Part:
    pts = _dock_profile_pts(p, d, inset=inset)
    w = p["dock_w"] - 2.0 * inset
    dd = p["dock_d"] - 2.0 * inset
    r = max(1.5, p["dock_r"] - inset)

    prof = _extrude_yz_poly(pts, w + 4.0)
    plan = Location((0, 0, -1.0)) * extrude(_rrect_face(w, dd, r), amount=45.0)
    solid = prof & plan

    if apply_fillet and inset == 0.0:
        # Gently round the exposed top crest edges & rear slope ridge (keep bottom flat at Z=0
        # and keep the landing pad + backrest seating corner crisp!)
        tilt = math.radians(p["dock_tilt"])
        y_slab_heel = d["case_t"] / 2.0 + p["dock_backrest_clear"]
        z_heel = p["dock_pad_z"] - y_slab_heel * math.sin(tilt)
        crest_edges = [
            e
            for e in solid.edges()
            if e.center().Z > z_heel + 1.5
            and e.center().Y > p["dock_pad_y"] + 4.0
        ]
        if crest_edges:
            try:
                solid = fillet(crest_edges, radius=1.6)
            except Exception:
                pass
        # Subtle soft fillet along the front top edge of the landing pad
        front_top_edges = [
            e
            for e in solid.edges()
            if e.center().Z > z_heel + 0.5
            and e.center().Y < p["dock_pad_y"] - 3.5
        ]
        if front_top_edges:
            try:
                solid = fillet(front_top_edges, radius=0.8)
            except Exception:
                pass
    return solid


def _build_dock_body(p: dict[str, Any], d: dict[str, float]) -> Part:
    bot_lip_w = p["dock_w"] - 2.0 * p["dock_bot_inset"]
    bot_lip_d = p["dock_d"] - 2.0 * p["dock_bot_inset"]
    bot_lip_r = max(2.0, p["dock_r"] - p["dock_bot_inset"])
    slab_loc = _dock_slab_loc(p)

    # Pogo center Y inside the tilted slab frame (matches case_front pogo_z_center exactly)
    pogo_y_in_slab = -d["case_t"] / 2.0 + d["pogo_z_center"]

    # 1. Outer sculpted shell minus thin-walled inner cavity
    outer_shell = _dock_outer_solid(p, d, inset=0.0, apply_fillet=True)
    inner_void = _dock_outer_solid(p, d, inset=p["dock_wall_t"], apply_fillet=False)
    shell = outer_shell - inner_void

    # 2. Internal reinforced Pogo-Pin mounting boss directly under the 12-deg landing pad
    outer_clip = _dock_outer_solid(p, d, inset=0.02, apply_fillet=True)
    boss_w = d["pogo_ear_slot_l"] + 4.4
    boss_t = d["pogo_slot_w"] + 3.6
    boss_depth = d["pogo_pocket_d"] + 0.6
    pogo_boss_raw = (
        slab_loc
        * Location((0.0, pogo_y_in_slab, -boss_depth))
        * extrude(_rrect_face(boss_w, boss_t, 1.8), amount=boss_depth + 4.0)
    )
    body = shell + (outer_clip & pogo_boss_raw)

    cuts: list[Part] = []

    # 3. Recessed bottom lip for dock_bottom
    cuts.append(
        Location((0, 0, -0.1)) * extrude(_rrect_face(bot_lip_w, bot_lip_d, bot_lip_r), amount=p["dock_bot_t"] + 0.1)
    )

    # 3b. Open the lower cavity generously under the backrest & rear for ESP32-C3 + wires,
    # reaching all the way to (dock_d/2 - usbc_wall_t) so the USB-C port sits nearly flush!
    esp_clear_w = p["esp_w"] + 2.0 * p["esp_clear"] + 1.0
    esp_pocket_y_end = p["dock_d"] / 2.0 - p["usbc_wall_t"]
    esp_pocket_y_start = -p["dock_d"] / 2.0 + 4.0
    cuts.append(
        Location((-esp_clear_w / 2.0, esp_pocket_y_start, p["dock_bot_t"] - 0.1))
        * Box(esp_clear_w, esp_pocket_y_end - esp_pocket_y_start, 6.6, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 4. Male Pogo-Pin aperture + internal ear pocket in the 12-deg landing pad
    # Mating face sits at z_slab = +dock_pogo_protrude; ears start exact 2.0 mm below mating face
    z_ear_step = p["dock_pogo_protrude"] - p["pogo_ear_step"]

    # 4a. Top aperture for main black body (29.05 x 4.75 mm)
    cuts.append(
        slab_loc
        * Location((-d["pogo_slot_l"] / 2.0, pogo_y_in_slab - d["pogo_slot_w"] / 2.0, z_ear_step - 0.1))
        * Box(d["pogo_slot_l"], d["pogo_slot_w"], p["pogo_ear_step"] + 3.0, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 4b. Underside internal ear pocket (35.70 x 4.75 mm, open downward into cavity)
    cuts.append(
        slab_loc
        * Location((-d["pogo_ear_slot_l"] / 2.0, pogo_y_in_slab - d["pogo_slot_w"] / 2.0, -11.0))
        * Box(d["pogo_ear_slot_l"], d["pogo_slot_w"], 11.0 + z_ear_step, align=(Align.MIN, Align.MIN, Align.MIN))
    )

    # 5. Rear USB-C port window (+Y vertical face): through opening + exterior cable-boot bevel
    usbc_face = (
        Plane.XZ.offset(-(p["dock_d"] / 2.0 - 4.5))
        * Location((0, p["usbc_z_center"]))
        * _rrect_face(p["usbc_w"], p["usbc_h"], 2.2)
    )
    cuts.append(extrude(usbc_face, amount=8.0, dir=(0, 1, 0)))

    usbc_bev0 = (
        Plane.XZ.offset(-(p["dock_d"] / 2.0 - p["usbc_bevel_d"]))
        * Location((0, p["usbc_z_center"]))
        * _rrect_face(p["usbc_w"], p["usbc_h"], 2.2)
    )
    usbc_bev1 = (
        Plane.XZ.offset(-(p["dock_d"] / 2.0 + 0.05))
        * Location((0, p["usbc_z_center"]))
        * _rrect_face(p["usbc_bevel_w"], p["usbc_bevel_h"], 2.8)
    )
    cuts.append(loft([usbc_bev0, usbc_bev1], ruled=True))

    # 6. 4x internal snap-fit clearance channels, entrance lead-in chamfers & catch pockets
    snap_w = p["dock_snap_w"]
    snap_h = p["dock_snap_h"]
    snap_barb = p["dock_snap_barb"]
    snap_x_wall = bot_lip_w / 2.0 - p["dock_bot_clear"] - 0.14
    z_barb_mid = p["dock_bot_t"] + snap_h - snap_barb * 1.80 - 0.175
    dock_pkt = _dock_snap_pocket_x(snap_w, snap_barb, clear=0.16)
    lead_in = _extrude_xz_poly([(-0.8, -0.2), (0.65, -0.2), (-0.8, 1.4)], snap_w + 0.8)
    for sx in (-1.0, 1.0):
        for sy in DOCK_SNAP_YS:
            # Vertical sliding relief channel so the long arm flexes inward cleanly
            cuts.append(
                Location((sx * (snap_x_wall - p["dock_snap_t_root"] / 2.0 - 0.15), sy, p["dock_bot_t"] + snap_h / 2.0 + 0.2))
                * Box(p["dock_snap_t_root"] + 0.70, snap_w + 0.8, snap_h + 0.8)
            )
            # Gentle entrance ramp at bottom of wall so clip glides inward smoothly
            cuts.append(
                Location((sx * snap_x_wall, sy, p["dock_bot_t"])) * _mirror_x(lead_in, sx)
            )
            # Catch pocket for the 0.48 mm barb
            cuts.append(
                Location((sx * snap_x_wall, sy, z_barb_mid)) * _mirror_x(dock_pkt, sx)
            )

    # 7. Crisp 0.5 mm bottom outer edge chamfer (prevents elephant's foot)
    res = body - Compound(children=cuts)
    res.label = "dock_body"
    return res


# ============================================================================
# PART 4: dock_bottom (printed flat at Z = 0, zero supports)
# ============================================================================
def _build_dock_bottom(p: dict[str, Any], d: dict[str, float]) -> Part:
    plate_w = p["dock_w"] - 2.0 * p["dock_bot_inset"] - 2.0 * p["dock_bot_clear"]
    plate_d = p["dock_d"] - 2.0 * p["dock_bot_inset"] - 2.0 * p["dock_bot_clear"]
    plate_r = max(2.0, p["dock_r"] - p["dock_bot_inset"] - p["dock_bot_clear"])

    esp_pkt_w = p["esp_w"] + 2.0 * p["esp_clear"]
    esp_pkt_len = p["esp_len"] + 2.0 * p["esp_clear"]
    # Seat ESP32-C3 right against the thin 1.2 mm rear USB-C wall for effortless cable plug-in
    esp_y_rear = p["dock_d"] / 2.0 - p["usbc_wall_t"] - 0.15
    esp_y_front = esp_y_rear - esp_pkt_len

    plate = _rbox(plate_w, plate_d, p["dock_bot_t"], plate_r, ch_bot=0.4, ch_top=0.0)
    # Subtle rear underside pry notch for non-destructive reopening
    pry_notch = Location((0, plate_d / 2.0 + 0.5, -0.1)) * extrude(_rrect_face(8.0, 2.2, 0.9), amount=0.8)
    plate = plate - pry_notch

    adds: list[Part] = []

    # 1. 4x long tapered PETG snap-fit clips (~1.4% max bending strain, unbreakable in PETG)
    clip = _dock_snap_clip_x(
        p["dock_snap_w"],
        p["dock_snap_t_root"],
        p["dock_snap_t_tip"],
        p["dock_snap_h"],
        p["dock_snap_barb"],
    )
    snap_x_outer = plate_w / 2.0 - 0.14
    for sx in (-1.0, 1.0):
        for sy in DOCK_SNAP_YS:
            adds.append(
                Location((sx * (snap_x_outer - p["dock_snap_t_root"]), sy, p["dock_bot_t"] - 0.01)) * _mirror_x(clip, sx)
            )

    # 2. ESP32-C3 Mini Pro locating cradle (open at rear for USB-C port)
    esp_rail_y_end = plate_d / 2.0 - 2.4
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

    # 3. Tool-free Male Pogo-Pin ear-support pillars!
    # Rise vertically from dock_bottom and terminate right against the back of the 1.0 mm ears
    # (ear front = -pogo_ear_step, ear back = -(pogo_ear_step + pogo_ear_t) = -3.0 mm below mating face)
    slab_loc = _dock_slab_loc(p)
    pogo_y_in_slab = -d["case_t"] / 2.0 + d["pogo_z_center"]
    z_ear_back = p["dock_pogo_protrude"] - (p["pogo_ear_step"] + p["pogo_ear_t"]) - 0.10  # 0.10 mm snug clearance

    # Half-space above the ear back face in slab_loc used to trim pillar tops cleanly at 12 deg
    trim_above = slab_loc * Location((0.0, 0.0, z_ear_back)) * Box(60.0, 40.0, 20.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

    # Compute exact world Y of the ear center at z_ear_back, keeping pillar inside dock_bottom & inner wall
    tilt = math.radians(p["dock_tilt"])
    ear_world_y = p["dock_pad_y"] + pogo_y_in_slab * math.cos(tilt) + z_ear_back * math.sin(tilt)
    pillar_w = 2.6
    pillar_y_min = max(-plate_d / 2.0 + 0.35, -p["dock_d"] / 2.0 + p["dock_wall_t"] + 0.25, ear_world_y - 1.5)
    pillar_y_max = ear_world_y + 1.7
    pillar_d = pillar_y_max - pillar_y_min
    for sx in (-1.0, 1.0):
        px = sx * 16.0
        raw_pillar = Location((px - pillar_w / 2.0, pillar_y_min, p["dock_bot_t"] - 0.05)) * Box(
            pillar_w, pillar_d, 14.0, align=(Align.MIN, Align.MIN, Align.MIN)
        )
        adds.append(raw_pillar - trim_above)

    res = plate.fuse(*adds)
    res.label = "dock_bottom"
    return res


# ============================================================================
# Assembly & Ghost Electronics (for clearance & visual inspection)
# ============================================================================
def _make_pogo_ghost(p: dict[str, Any], is_male: bool) -> Compound:
    """Create a realistic ghost model of the 8-pin magnetic Pogo-Pin connector."""
    bl = p["pogo_body_l"]
    tl = p["pogo_total_l"]
    bw = p["pogo_body_w"]
    bh = p["pogo_body_h"]
    et = p["pogo_ear_t"]

    # Main stadium body: mating face at Z = 0, extends downward to Z = -bh
    # Ears sit from Z = -(pogo_ear_step + pogo_ear_t) to Z = -pogo_ear_step (2.0 mm below mating face, 1.0 mm thick)
    body = Location((0, 0, -bh)) * extrude(_stadium_face(bl, bw), amount=bh)
    ears = Location((0, 0, -(p["pogo_ear_step"] + et))) * extrude(_stadium_face(tl, bw - 0.6), amount=et)
    housing = body + ears
    housing.color = Color(0.12, 0.12, 0.14, 1.0)
    housing.label = "pogo_male_body" if is_male else "pogo_female_body"

    children: list[Part] = [housing]

    # End magnets (round silver discs flush at Z = 0)
    mag_x = bl / 2.0 - 2.5
    mags = [
        Location((sx * mag_x, 0, -0.4)) * Cylinder(1.75, 0.42, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for sx in (-1.0, 1.0)
    ]
    mag_comp = Compound(label="pogo_magnets", children=mags)
    mag_comp.color = Color(0.78, 0.80, 0.84, 1.0)
    children.append(mag_comp)

    # 8 gold pins / pads
    pin_h = 0.9 if is_male else 0.15
    pin_z0 = -0.1 if is_male else -0.12
    pins = [
        Location(((i - 3.5) * p["pogo_pitch"], 0, pin_z0)) * Cylinder(0.55, pin_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for i in range(8)
    ]
    pin_comp = Compound(label="pogo_pins", children=pins)
    pin_comp.color = Color(0.88, 0.72, 0.22, 1.0)
    children.append(pin_comp)

    # 8 rear heat-shrink sleeves (~5.5 mm behind body)
    sleeves = [
        Location(((i - 3.5) * p["pogo_pitch"], 0, -bh - 5.5)) * Cylinder(0.85, 5.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for i in range(8)
    ]
    slv_comp = Compound(label="pogo_heatshrink", children=sleeves)
    slv_comp.color = Color(0.20, 0.20, 0.22, 1.0)
    children.append(slv_comp)

    return Compound(label="pogo_male" if is_male else "pogo_female", children=children)


def _build_assembly(p: dict[str, Any], d: dict[str, float]) -> Compound:
    dock_up = _build_dock_body(p, d)
    dock_up.color = Color(0.92, 0.93, 0.95, 1.0)
    dock_bot = _build_dock_bottom(p, d)
    dock_bot.color = Color(0.78, 0.80, 0.84, 1.0)

    slab_loc = _dock_slab_loc(p)
    # Place case_front so its bottom face (yf = case_y_bot) rests on z_slab = +dock_pogo_protrude
    case_pose = (
        slab_loc
        * Location((0.0, -d["case_t"] / 2.0, -d["case_y_bot"] + p["dock_pogo_protrude"]))
        * Rotation(0, 0, 180)
        * Rotation(90, 0, 0)
    )
    cf = case_pose * _build_case_front(p, d)
    cf.color = Color(0.22, 0.24, 0.28, 1.0)

    cb = case_pose * Location((0.0, d["case_y_mid_base"], d["case_t"])) * Rotation(180, 0, 0) * _build_case_back(p, d)
    cb.color = Color(0.32, 0.35, 0.40, 1.0)

    # Ghost: E-Ink glass panel
    screen_glass = case_pose * Location((0, 0, p["front_face_t"] + d["acrylic_t"])) * extrude(
        _rrect_face(p["screen_w"], p["screen_h"], p["screen_r"]), amount=p["screen_t"]
    )
    screen_glass.color = Color(0.86, 0.86, 0.82, 1.0)
    screen_glass.label = "eink_screen"

    # Ghosts: Male & Female 8-pin magnetic Pogo-Pin connectors
    pogo_y_in_slab = -d["case_t"] / 2.0 + d["pogo_z_center"]
    pogo_m = slab_loc * Location((0.0, pogo_y_in_slab, p["dock_pogo_protrude"])) * _make_pogo_ghost(p, is_male=True)
    pogo_f = (
        slab_loc
        * Location((0.0, pogo_y_in_slab, p["dock_pogo_protrude"]))
        * Rotation(180, 0, 0)
        * _make_pogo_ghost(p, is_male=False)
    )

    # Ghosts: 4x D6x2 fridge magnets inside case_back
    mag_ghosts = []
    if p["enable_fridge_magnets"]:
        for mx in MAG_XS:
            for my_f in MAG_YS_FRONT:
                my_b = d["case_y_mid_base"] - my_f
                mg = (
                    case_pose
                    * Location((0.0, d["case_y_mid_base"], d["case_t"]))
                    * Rotation(180, 0, 0)
                    * Location((mx, my_b, p["mag_skin"] + 0.05))
                    * Cylinder(p["mag_d"] / 2.0, p["mag_h"], align=(Align.CENTER, Align.CENTER, Align.MIN))
                )
                mag_ghosts.append(mg)
    fridge_mags = Compound(label="fridge_magnets", children=mag_ghosts)
    fridge_mags.color = Color(0.75, 0.78, 0.82, 1.0)

    # Ghosts: ESP32-C3 Mini Pro (seated flush against the 1.2 mm rear USB-C wall)
    esp_y_rear = p["dock_d"] / 2.0 - p["usbc_wall_t"] - 0.15
    esp_pcb = Location((-p["esp_w"] / 2.0, esp_y_rear - p["esp_len"], p["dock_bot_t"] + 0.2)) * Box(
        p["esp_w"], p["esp_len"], 1.6, align=(Align.MIN, Align.MIN, Align.MIN)
    )
    esp_pcb.color = Color(0.12, 0.45, 0.22, 1.0)
    esp_pcb.label = "esp32_pcb"

    # USB-C metal shell slightly overhangs the PCB rear edge by ~0.8 mm
    esp_usbc = Location((-4.5, esp_y_rear - 6.7, p["dock_bot_t"] + 1.8)) * Box(
        9.0, 7.5, 3.2, align=(Align.MIN, Align.MIN, Align.MIN)
    )
    esp_usbc.color = Color(0.75, 0.75, 0.78, 1.0)
    esp_usbc.label = "esp32_usbc"

    children = [dock_up, dock_bot, cf, cb, screen_glass, pogo_m, pogo_f, esp_pcb, esp_usbc]
    if mag_ghosts:
        children.append(fridge_mags)
    return Compound(label="assembly", children=children)


def _slice_compound(comp: Compound, cut: Part, parent_loc: Location | None = None) -> list[Part | Compound]:
    cur_loc = comp.location if parent_loc is None else parent_loc * comp.location
    out = []
    for child in comp.children:
        if isinstance(child, Compound) and child.children:
            sub = _slice_compound(child, cut, cur_loc)
            if sub:
                c = Compound(label=child.label, children=sub)
                c.color = child.color
                out.append(c)
        else:
            placed = cur_loc * child
            c_cut = placed - cut
            if c_cut.solids():
                c_cut.color = child.color
                c_cut.label = child.label
                out.append(c_cut)
    return out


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
        return _build_dock_bottom(p, d)
    if part == "assembly":
        return _build_assembly(p, d)
    if part == "assembly_cutaway":
        # Center cutaway (X = 0) showing pogo mating, wires behind glass, ESP32-C3, and backrest
        cut = Location((0.0, -50.0, -5.0)) * Box(80.0, 120.0, 140.0, align=(Align.MIN, Align.MIN, Align.MIN))
        asm = _build_assembly(p, d)
        return Compound(label="assembly_cutaway", children=_slice_compound(asm, cut))
    if part == "assembly_cutaway_ear":
        # Ear-plane cutaway (X = +16.0) showing tool-free ear trapping & support pillars
        cut = Location((16.0, -50.0, -5.0)) * Box(80.0, 120.0, 140.0, align=(Align.MIN, Align.MIN, Align.MIN))
        asm = _build_assembly(p, d)
        return Compound(label="assembly_cutaway_ear", children=_slice_compound(asm, cut))
    raise ValueError(f"Unknown part: {part}")
