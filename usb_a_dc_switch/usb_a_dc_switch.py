"""USB-A Pass-Through DC Switch Enclosure (USB-A Male -> USB-A Female, PETG)."""

from __future__ import annotations

from typing import Any

from build123d import (
    Align,
    Box,
    Color,
    Compound,
    Face,
    Location,
    Part,
    Plane,
    Polygon,
    RectangleRounded,
    Sphere,
    extrude,
    loft,
)

# ============================================================================
# Default Parameters (units: mm)
# ============================================================================
PARAMS: dict[str, Any] = {
    # Outer enclosure
    "L": 37.0,
    "W": 17.8,
    "H": 20.5,
    "r_plan": 3.0,
    "wall": 1.8,
    "tw": 3.4,
    "lid_t": 2.4,
    "front_wall": 1.8,
    "back_wall": 1.8,
    "top_ch": 0.6,
    "top_inset": 0.5,
    "bot_inset": 0.4,
    # USB-A 90-deg male plug
    "m_shell_l": 12.05,
    "m_shell_w": 12.05,
    "m_shell_h": 4.5,
    "m_body_l": 6.75,
    "m_body_w": 12.8,
    "m_body_h": 4.55,
    "m_pin_drop": 5.1,
    "m_pin_pitch": 2.0,
    "m_pin_w": 0.8,
    "m_elbow": 1.9,
    # USB-A 90-deg female socket
    "f_shell_l": 14.1,
    "f_shell_w": 13.2,
    "f_shell_h": 6.8,
    "f_pin_drop": 3.8,
    "f_post_drop": 3.25,
    # Rocker switch (KCD11, transverse along Y)
    "sw_bz_x": 10.5,
    "sw_bz_y": 15.0,
    "sw_bz_t": 2.5,
    "sw_body_x": 8.5,
    "sw_body_y": 13.0,
    "sw_body_t": 11.0,
    "sw_pin_len": 5.0,
    "sw_tab_w": 3.6,
    "sw_tab_t": 0.5,
    "sw_hole_x": 9.1,
    "sw_hole_y": 14.1,
    "sw_rec_x": 11.1,
    "sw_rec_y": 15.6,
    "z_usb": 10.4,
}


def _derived(p: dict[str, Any]) -> dict[str, float]:
    L, W, H = p["L"], p["W"], p["H"]
    wall, tw, lid_t = p["wall"], p["tw"], p["lid_t"]
    front_wall, back_wall = p["front_wall"], p["back_wall"]

    z_floor = lid_t
    z_ceil = H - tw
    front_face = -L / 2.0
    back_face = L / 2.0
    front_inner = front_face + front_wall
    back_inner = back_face - back_wall
    cav_d = L - front_wall - back_wall
    cav_w = W - 2.0 * wall

    m_shoulder = front_inner
    f_shoulder = back_inner
    m_shell_tip = m_shoulder - p["m_shell_l"]
    m_body_rear = m_shoulder + p["m_body_l"]
    m_pin_rear = m_body_rear + p["m_elbow"]

    sw_body_front = m_pin_rear + 1.0
    sw_body_rear = sw_body_front + p["sw_body_x"]
    sw_cx = (sw_body_front + sw_body_rear) / 2.0
    f_rear = f_shoulder - p["f_shell_l"]

    sw_seat = H - p["sw_bz_t"]
    ledge_t = sw_seat - z_ceil

    return {
        "z_floor": z_floor,
        "z_ceil": z_ceil,
        "front_face": front_face,
        "back_face": back_face,
        "front_inner": front_inner,
        "back_inner": back_inner,
        "cav_d": cav_d,
        "cav_w": cav_w,
        "m_shoulder": m_shoulder,
        "f_shoulder": f_shoulder,
        "m_shell_tip": m_shell_tip,
        "m_body_rear": m_body_rear,
        "m_pin_rear": m_pin_rear,
        "sw_body_front": sw_body_front,
        "sw_body_rear": sw_body_rear,
        "sw_cx": sw_cx,
        "f_rear": f_rear,
        "sw_seat": sw_seat,
        "ledge_t": ledge_t,
    }


def _run_checks(p: dict[str, Any], d: dict[str, float]) -> None:
    assert d["m_shell_tip"] < d["front_face"], "Male plug does not protrude from enclosure"
    assert p["z_usb"] - p["m_body_h"] / 2.0 - p["m_pin_drop"] > d["z_floor"] + 0.4, "Male pins hit lid"
    assert p["z_usb"] - p["f_shell_h"] / 2.0 - p["f_pin_drop"] > d["z_floor"] + 0.4, "Female pins hit lid"
    assert d["sw_seat"] - p["sw_body_t"] - p["sw_pin_len"] > d["z_floor"] - 1.0, "Switch pins exceed lid pocket"
    assert d["ledge_t"] >= 0.6, "Switch ledge too thin"
    assert d["cav_w"] > p["sw_body_y"] + 0.3, "Switch body does not fit cavity"
    assert d["sw_body_rear"] + 0.8 <= d["f_rear"], "Switch interferes with female socket"
    assert d["sw_body_front"] > d["m_pin_rear"] + 0.6, "Switch interferes with male pins"
    assert d["f_shoulder"] < d["back_face"], "Female shoulder exceeds back wall"
    assert 12.3 > p["m_shell_w"] + 0.15, "Male cutout too small"
    assert 12.3 < p["m_body_w"], "Male cutout larger than body"
    assert 12.6 < p["f_shell_w"], "Female cutout larger than socket"
    assert 12.6 > 12.05 + 0.4, "Female cutout smaller than plug"
    assert p["sw_hole_x"] > p["sw_body_x"] + 0.3, "Switch hole X clearance insufficient"
    assert p["sw_hole_y"] > p["sw_body_y"] + 0.3, "Switch hole Y clearance insufficient"
    assert p["sw_hole_y"] < p["sw_bz_y"], "Switch hole larger than bezel"
    assert p["sw_rec_y"] < p["W"] - 2.0 * p["top_inset"] - 0.8, "Switch recess too close to top edge"
    assert d["sw_cx"] - p["sw_rec_x"] / 2.0 > d["front_face"] + 1.0, "Switch recess exceeds front wall"
    assert d["sw_cx"] + p["sw_rec_x"] / 2.0 < d["back_face"] - 1.0, "Switch recess exceeds back wall"


def _rrect_face(w: float, h: float, r: float) -> Face:
    return RectangleRounded(w, h, r).face()


def _rr_prism_z(w: float, h: float, r: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0) -> Part:
    face = Location((cx, cy, z0)) * _rrect_face(w, h, r)
    return extrude(face, amount=z1 - z0)


def _rr_prism_x(x0: float, x1: float, y: float, z: float, w: float, h: float, r: float) -> Part:
    plane = Plane.YZ.offset(x0)
    face = plane * Location((y, z)) * _rrect_face(w, h, r)
    return extrude(face, amount=x1 - x0)


def _prism_x(x0: float, length: float, poly: list[tuple[float, float]]) -> Part:
    plane = Plane.YZ.offset(x0)
    face = plane * Polygon(*poly, align=None)
    return extrude(face, amount=length, dir=(1, 0, 0))


def _build_body(p: dict[str, Any], d: dict[str, float]) -> Part:
    L, W, H = p["L"], p["W"], p["H"]
    r_plan = p["r_plan"]
    bot_inset, top_inset, top_ch = p["bot_inset"], p["top_inset"], p["top_ch"]

    f_bot = Location((0, 0, 1.00)) * _rrect_face(L - 2 * bot_inset, W - 2 * bot_inset, r_plan - bot_inset)
    f_bmid = Location((0, 0, 1.40)) * _rrect_face(L, W, r_plan)
    f_tmid = Location((0, 0, H - top_ch)) * _rrect_face(L, W, r_plan)
    f_top = Location((0, 0, H)) * _rrect_face(L - 2 * top_inset, W - 2 * top_inset, r_plan - top_inset)

    outer = (
        loft([f_bot, f_bmid], ruled=True)
        + extrude(f_bmid, amount=(H - top_ch) - 1.40)
        + loft([f_tmid, f_top], ruled=True)
    )

    cavity = _rr_prism_z(d["cav_d"], d["cav_w"], r_plan - p["wall"], d["z_floor"] - 1.5, d["z_ceil"])
    male_cut = _rr_prism_x(d["front_face"] - 0.1, d["m_shoulder"] + 0.1, 0.0, p["z_usb"], 12.3, 4.7, 1.0)
    female_cut = _rr_prism_x(d["f_shoulder"] - 0.1, d["back_face"] + 0.1, 0.0, p["z_usb"], 12.6, 5.2, 1.1)

    sw_cut1 = _rr_prism_z(p["sw_hole_x"], p["sw_hole_y"], 1.5, d["z_ceil"], d["z_ceil"] + d["ledge_t"] + 0.1, cx=d["sw_cx"])
    sw_cut2 = _rr_prism_z(p["sw_rec_x"], p["sw_rec_y"], 1.6, d["sw_seat"], H + 0.1, cx=d["sw_cx"])

    body = outer - cavity - male_cut - female_cut - sw_cut1 - sw_cut2

    win_y = (d["cav_w"] + W) / 4.0
    for x in (-11.0, 9.0):
        for s in (-1.0, 1.0):
            win = Location((x, s * win_y, 5.3)) * Box(6.6, 2.0, 1.8)
            body = body - win

    body.label = "body"
    return body


def _build_lid(p: dict[str, Any], d: dict[str, float]) -> Part:
    L, W, r_plan, wall, lid_t = p["L"], p["W"], p["r_plan"], p["wall"], p["lid_t"]
    lid_fl_l = L - 0.2
    lid_fl_w = W - 0.2
    lid_in_l = d["cav_d"] - 0.3
    lid_in_w = d["cav_w"] - 0.3

    f0 = Location((0, 0, 0.0)) * _rrect_face(lid_fl_l - 1.0, lid_fl_w - 1.0, r_plan - 0.6)
    f1 = Location((0, 0, 0.50)) * _rrect_face(lid_fl_l, lid_fl_w, r_plan - 0.1)
    flange = loft([f0, f1], ruled=True) + extrude(f1, amount=0.50)
    inner = _rr_prism_z(lid_in_l, lid_in_w, r_plan - wall - 0.3, 1.0, lid_t)
    base = flange + inner

    # Hook relief pockets
    for x in (-11.0, 9.0):
        for s in (-1.0, 1.0):
            pocket = Location((x, s * 6.14, 1.715)) * Box(7.2, 1.68, 1.47)
            base = base - pocket

    # Switch pin pocket
    base = base - _rr_prism_z(11.0, 9.0, 1.0, 1.4, 2.5, cx=d["sw_cx"])

    # Snap hooks (4x)
    for x in (-11.0, 9.0):
        for s in (-1.0, 1.0):
            arm = Location((x, s * 6.40, 3.55)) * Box(6.0, 1.0, 5.3)
            barb_pts = [(s * 6.90, 4.160), (s * 7.30, 4.637), (s * 6.90, 5.114)]
            barb = _prism_x(x - 2.9, 5.8, barb_pts)
            base = base + arm + barb

    base.label = "lid"
    return base


def _build_male_conn(p: dict[str, Any], d: dict[str, float]) -> Part:
    c = _rr_prism_x(d["m_shell_tip"], d["m_shoulder"], 0.0, p["z_usb"], p["m_shell_w"], p["m_shell_h"], 1.0)
    c = c + _rr_prism_x(d["m_shoulder"], d["m_body_rear"], 0.0, p["z_usb"], p["m_body_w"], p["m_body_h"], 1.5)
    for i in range(4):
        pin = Location(
            (d["m_body_rear"] + p["m_elbow"] / 2.0, (i - 1.5) * p["m_pin_pitch"], p["z_usb"] - p["m_body_h"] / 2.0 - p["m_pin_drop"] / 2.0)
        ) * Box(p["m_elbow"], p["m_pin_w"], p["m_pin_drop"])
        c = c + pin
    c.label = "male_conn"
    c.color = Color(0.90, 0.25, 0.25, 0.45)
    return c


def _build_female_conn(p: dict[str, Any], d: dict[str, float]) -> Part:
    c = _rr_prism_x(d["f_rear"], d["f_shoulder"], 0.0, p["z_usb"], p["f_shell_w"], p["f_shell_h"], 1.5)
    for i in range(4):
        pin = Location(
            (d["f_rear"] + 1.4, (i - 1.5) * p["m_pin_pitch"], p["z_usb"] - p["f_shell_h"] / 2.0 - p["f_pin_drop"] / 2.0)
        ) * Box(2.4, p["m_pin_w"], p["f_pin_drop"])
        c = c + pin
    for y in (-3.5, 3.5):
        post = Location((d["f_rear"] + 1.4, y, p["z_usb"] - p["f_shell_h"] / 2.0 - p["f_post_drop"] / 2.0)) * Sphere(1.25)
        c = c + post
    c.label = "female_conn"
    c.color = Color(0.25, 0.60, 0.90, 0.45)
    return c


def _build_switch_conn(p: dict[str, Any], d: dict[str, float]) -> Part:
    c = _rr_prism_z(p["sw_body_x"], p["sw_body_y"], 1.5, d["sw_seat"] - p["sw_body_t"], d["sw_seat"], cx=d["sw_cx"])
    c = c + _rr_prism_z(p["sw_bz_x"], p["sw_bz_y"], 2.0, d["sw_seat"], p["H"], cx=d["sw_cx"])
    for y in (-2.5, 2.5):
        tab = Location(
            (d["sw_cx"] - p["sw_tab_t"] / 2.0, y - p["sw_tab_w"] / 2.0, d["sw_seat"] - p["sw_body_t"] - p["sw_pin_len"])
        ) * Box(p["sw_tab_t"], p["sw_tab_w"], p["sw_pin_len"], align=(Align.MIN, Align.MIN, Align.MIN))
        c = c + tab
    c.label = "switch_conn"
    c.color = Color(0.25, 0.85, 0.55, 0.45)
    return c


def _build_assembly(p: dict[str, Any], d: dict[str, float]) -> Compound:
    body = _build_body(p, d)
    body.color = Color(0.78, 0.80, 0.85, 1.0)
    lid = _build_lid(p, d)
    lid.color = Color(0.70, 0.72, 0.78, 1.0)
    return Compound(
        label="assembly",
        children=[
            body,
            lid,
            _build_male_conn(p, d),
            _build_female_conn(p, d),
            _build_switch_conn(p, d),
        ],
    )


def build(part: str = "body", **overrides: Any) -> Part | Compound:
    p = {**PARAMS, **overrides}
    d = _derived(p)
    _run_checks(p, d)

    if part == "body":
        return _build_body(p, d)
    if part == "lid":
        return _build_lid(p, d)
    if part == "assembly":
        return _build_assembly(p, d)
    if part == "section":
        cut = Location((-100.0, 0.0, -100.0)) * Box(200.0, 100.0, 200.0, align=(Align.MIN, Align.MIN, Align.MIN))
        asm = _build_assembly(p, d)
        sliced = []
        for child in asm.children:
            c_cut = child - cut
            c_cut.color = child.color
            c_cut.label = child.label
            sliced.append(c_cut)
        return Compound(label="section", children=sliced)
    raise ValueError(f"Unknown part: {part}")
