"""Bose Speaker Elevated Angled Riser (30mm Front Height, 8° Tilt, Bamboo-Jade Edition).

Parametric redesign inspired by bose_raiser.stl:
- Preserves the exact top deck span (140mm outer / 125.2mm flat), 60mm depth,
  8.0° upward acoustic tilt, and 26.565° (1:2) leg splay of the original stand.
- Raises front height to 30.0mm (rear height ~21.8mm) above the desk.
- Soft rounded bamboo-jade aesthetic & FDM optimization:
  1. Full rounded-fillet silhouette throughout: R2.0mm 45°-clipped front fillet
     (starts at 45° on Z=0 bed -> looks 100% pebble-rounded with zero overhang
     curl or elephant foot!) + R1.6mm full rear fillet + R1.0mm side arch fillets.
  2. Tapered crown-arch bridge underside (6.2mm shoulders -> 5.0mm mid-span) for
     architectural lightness and pure concentric-wall translucency in PETG.
  3. Flowing floating side-leg bridge arches (R8.5mm sweeping curves, 4 sculpted
     feet, cable pass-through, ~30° ramp overhang, 100% support-free).
  4. Five smooth elliptical-rounded capsule louvers (no sharp corners, minimal
     top crest for clean support-free upright printing).
- Default exported part sits upright on the front face (Z = 0) for 100%
  support-free printing with continuous load-path perimeters.
"""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Axis,
    Box,
    Color,
    Compound,
    Edge,
    Face,
    GeomType,
    Location,
    Part,
    Plane,
    Vector,
    Wire,
    chamfer,
    extrude,
    fillet,
)

# ============================================================================
# Default Parameters (units: mm)
# ============================================================================
PARAMS: dict[str, Any] = {
    # Primary Envelope (matches bose_raiser.stl top interface & angle)
    "top_width": 140.0,         # Theoretical sharp-corner outer top width (flat span ~125.2mm)
    "depth": 60.0,              # Top deck length front-to-back along inclined plane
    "front_height": 30.0,       # Vertical height of front top edge above desk (Z_desk)
    "tilt_deg": 8.0,            # Upward tilt angle toward listener (deg)
    "leg_splay_ratio": 0.5,     # Outward leg flare dX/dY = 0.5 (26.565 deg, same as ref)
    # Wall & Arch Cross-Section (tuned for solid concentric perimeters in translucent PETG)
    "wall_t": 6.2,              # Leg & shoulder thickness (prints solid with 7-8 walls)
    "crown_arch_rise": 1.2,     # Gentle underside bridge crown rise (center t = 5.0mm)
    "outer_corner_r": 12.0,     # Outer shoulder bend radius (matches ref R12)
    "inner_corner_r": 8.0,      # Inner shoulder bend radius
    # Floating Side-Leg Arch Cutout (flowing bridge feet + cable pass-through)
    "side_arch_h": 9.0,         # Clear arch height above desk (0 = solid side walls)
    "foot_front_len": 12.5,     # Front foot contact length on desk
    "foot_rear_len": 12.0,      # Rear foot contact length on desk
    "side_arch_ramp_f": 11.0,   # Front ramp horizontal run (desk coords)
    "side_arch_ramp_r": 12.0,   # Rear ramp horizontal run (~29 deg print overhang!)
    "side_arch_r": 8.5,         # Sweeping upper arch rounding radius
    "side_arch_foot_r": 3.2,    # Smooth lower foot-to-arch transition radius
    # Top Deck Smooth Rounded Capsule Louvers (0 = solid top deck)
    "slot_count": 5,            # Number of slender rounded capsule light slots
    "slot_w": 5.2,              # Individual slot width
    "slot_len": 35.0,           # Slot overall length along depth
    "slot_pitch": 20.5,         # Center-to-center spacing along width
    "slot_end_stretch": 1.45,   # Tall-arch elliptical end aspect (>1 = softer & steeper for FDM!)
    # Smooth Rounded Fillets (45°-clipped front fillet eliminates bed overhang curl!)
    "front_fillet_r": 2.0,      # Lush R2.0 front fillet, clipped at 45° on Z=0 print bed
    "front_clip_deg": 45.0,     # Bed contact start angle (45° = zero curl, looks full-round)
    "rear_fillet_r": 1.5,       # Matching full R1.5 rounded fillet on rear (Z=depth, faces up)
    "slot_fillet_r": 0.65,      # Soft rounded fillet around top/bottom of capsule slots
    "arch_edge_r": 1.0,         # Soft rounded fillet along side arch cutout edges
    "foot_fillet_r": 0.8,       # Smooth rounded bottom foot edges
    # Optional Low Rear Stop Lip (0.0 = open flat deck like bose_raiser.stl)
    "rear_lip_h": 0.0,          # Optional raised rear stop height (e.g., 2.5mm)
    "rear_lip_t": 3.2,          # Rear stop thickness if enabled
}

# Bamboo jade translucent preview color (RGBA)
BAMBOO_JADE_RGBA = (0.24, 0.58, 0.42, 0.86)
SPEAKER_GHOST_RGBA = (0.28, 0.30, 0.33, 0.28)


def _arch_profile_2d(p: dict[str, Any], h_perp: float) -> Face:
    """Build the 2D U-arch cross-section in Print Frame (X = width, Y = perp height)."""
    half_top = p["top_width"] / 2.0
    splay = p["leg_splay_ratio"]
    wall_t = p["wall_t"]
    crown = p["crown_arch_rise"]
    r_out = p["outer_corner_r"]
    r_in = p["inner_corner_r"]

    # Extend legs below Y = 0 so tilted desk-plane trim is completely clean
    y_ext = -6.0
    x_out_bot = half_top + splay * (h_perp - y_ext)

    # Outer polygon (sharp corners -> filleted at the two upper shoulders)
    outer_pts = [
        (-x_out_bot, y_ext),
        (-half_top, h_perp),
        (half_top, h_perp),
        (x_out_bot, y_ext),
    ]
    outer_face = Face(Wire.make_polygon(outer_pts))
    # Fillet the two top shoulder vertices (Y == h_perp)
    top_verts = [v for v in outer_face.vertices() if abs(v.Y - h_perp) < 1e-4]
    outer_face = fillet(top_verts, radius=r_out)

    # Inner leg lines offset perpendicular inward by wall_t
    dx_leg = wall_t * math.hypot(1.0, splay)
    y_in_base = h_perp - wall_t

    # Compute exact inner shoulder intersection points (where inner leg meets Y = y_in_base)
    x_in_shoulder = half_top + splay * wall_t - dx_leg
    x_in_bot = x_out_bot - dx_leg

    # Construct inner cavity boundary (to subtract from outer_face)
    y_cav_bot = y_ext - 4.0
    x_cav_bot = half_top + splay * (h_perp - y_cav_bot) - dx_leg

    if crown > 1e-3:
        # Gentle circular crown arch across the central underside span
        # Keep straight transition stubs near shoulders so inner fillet blends cleanly
        span_half = max(10.0, x_in_shoulder - r_in - 3.0)
        p_left_arch = (-span_half, y_in_base)
        p_mid_arch = (0.0, y_in_base + crown)
        p_right_arch = (span_half, y_in_base)

        inner_edges = [
            Edge.make_line((-x_cav_bot, y_cav_bot), (-x_in_shoulder, y_in_base)),
            Edge.make_line((-x_in_shoulder, y_in_base), p_left_arch),
            Edge.make_three_point_arc(p_left_arch, p_mid_arch, p_right_arch),
            Edge.make_line(p_right_arch, (x_in_shoulder, y_in_base)),
            Edge.make_line((x_in_shoulder, y_in_base), (x_cav_bot, y_cav_bot)),
            Edge.make_line((x_cav_bot, y_cav_bot), (-x_cav_bot, y_cav_bot)),
        ]
        cav_face = Face(Wire(inner_edges))
    else:
        cav_pts = [
            (-x_cav_bot, y_cav_bot),
            (-x_in_shoulder, y_in_base),
            (x_in_shoulder, y_in_base),
            (x_cav_bot, y_cav_bot),
        ]
        cav_face = Face(Wire.make_polygon(cav_pts))

    # Fillet inner shoulder knees
    knee_verts = [
        v
        for v in cav_face.vertices()
        if abs(v.Y - y_in_base) < 1e-4 and abs(abs(v.X) - x_in_shoulder) < 1e-4
    ]
    cav_face = fillet(knee_verts, radius=r_in)

    arch_face = outer_face - cav_face
    return arch_face.faces().sort_by(lambda f: f.area)[-1]


def _rounded_capsule_slot_2d(w: float, length: float, end_stretch: float = 1.45) -> Face:
    """Create an exact analytical C1 elliptical-rounded capsule slot in (X, Z).

    Uses exact OCCT elliptical arcs (major axis along Z, minor axis along X)
    so 3D fillets along both flat and curved faces succeed cleanly with zero
    sharp corners and gentle upper arch overhangs.
    """
    hw = w / 2.0
    hl = length / 2.0
    rx = hw
    ry = hw * max(1.0, end_stretch)
    z_straight = hl - ry
    assert z_straight > 2.0, "slot_len must be noticeably larger than end arch height"

    # Local plane with x_dir = (0, 1, 0) so major axis (ry >= rx) aligns with local X!
    # In this plane: local (x_loc, y_loc) -> global (-y_loc, x_loc)
    # Wait: x_dir=(0,1,0), z_dir=(0,0,1) -> y_dir = z_dir x x_dir = (-1, 0, 0).
    # At angle a: pt = origin + ry*cos(a)*(0,1,0) + rx*sin(a)*(-1,0,0) = (-rx*sin(a), z_c + ry*cos(a)).
    # Top arch (local x >= 0): a from -90 deg (270) to +90 deg -> (+rx, z_st) -> (0, z_st+ry) -> (-rx, z_st)!
    # Bottom arch (local x <= 0): a from 90 deg to 270 deg -> (-rx, -z_st) -> (0, -z_st-ry) -> (+rx, -z_st)!
    pl_top = Plane(origin=(0.0, z_straight, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(0.0, 0.0, 1.0))
    pl_bot = Plane(origin=(0.0, -z_straight, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(0.0, 0.0, 1.0))

    top_arc = Edge.make_ellipse(ry, rx, plane=pl_top, start_angle=270.0, end_angle=90.0)
    bot_arc = Edge.make_ellipse(ry, rx, plane=pl_bot, start_angle=90.0, end_angle=270.0)
    right_line = Edge.make_line((rx, -z_straight), (rx, z_straight))
    left_line = Edge.make_line((-rx, z_straight), (-rx, -z_straight))

    return Face(Wire([right_line, top_arc, left_line, bot_arc]))


def _side_arch_cutter_print_frame(p: dict[str, Any], h_perp: float) -> Part:
    """Build the 3D cutter for the floating side-leg arch in Print Frame."""
    tilt_rad = math.radians(p["tilt_deg"])
    depth = p["depth"]
    arch_h = p["side_arch_h"]
    f_len = p["foot_front_len"]
    r_len = p["foot_rear_len"]
    ramp_f = p["side_arch_ramp_f"]
    ramp_r = p["side_arch_ramp_r"]
    r_arch = p["side_arch_r"]

    # Desk-plane footprint runs along the desk from s = 0 (front foot tip at Z=0, Y=0)
    # to s_total = depth / cos(tilt) (rear foot tip at Z=depth, Y=depth*tan(tilt))
    s_total = depth / math.cos(tilt_rad)
    s1 = f_len
    s2 = f_len + ramp_f
    s3 = s_total - r_len - ramp_r
    s4 = s_total - r_len
    assert s3 > s2 + 2.0, (
        f"Side arch span too tight: s2={s2:.2f}, s3={s3:.2f}, s_total={s_total:.2f}"
    )

    # Check print-orientation overhang angle of the rear ramp:
    # Rear ramp vector in desk coords (ds, dz_desk) = (+ramp_r, -arch_h)
    # Print +Z vector in desk coords = (cos(tilt), -sin(tilt))
    # Overhang angle from +Z_print:
    ramp_r_desk_deg = math.degrees(math.atan2(arch_h, ramp_r))
    overhang_deg = abs(ramp_r_desk_deg - p["tilt_deg"])
    assert overhang_deg <= 42.0, f"Rear arch ramp overhang {overhang_deg:.1f} deg exceeds 42 deg!"

    # Build 2D trapezoid in desk side coordinates (s = along desk, z_d = height above desk)
    # Extend below z_d = 0 so boolean cut is clean
    z_below = -8.0
    pts_desk = [
        (s1, z_below),
        (s1, 0.0),
        (s2, arch_h),
        (s3, arch_h),
        (s4, 0.0),
        (s4, z_below),
    ]
    # Convert desk side coords (s, z_d) -> Print Frame (Z_p, Y_p):
    # At s along desk: Z_p = s * cos(tilt) - z_d * sin(tilt)
    #                  Y_p = s * sin(tilt) + z_d * cos(tilt)
    c, s = math.cos(tilt_rad), math.sin(tilt_rad)
    # Plane.YZ has local X = global Y, local Y = global Z, normal = global +X
    pts_yz = [(pt[0] * s + pt[1] * c, pt[0] * c - pt[1] * s) for pt in pts_desk]
    cutter_face = Face(Wire.make_polygon(pts_yz))

    # Fillet the two upper arch corners (corresponding to pts_yz[2] and pts_yz[3])
    top_targets = [pts_yz[2], pts_yz[3]]
    upper_verts = [
        v
        for v in cutter_face.vertices()
        if any(math.hypot(v.X - tx, v.Y - ty) < 1e-3 for tx, ty in top_targets)
    ]
    if r_arch > 0.1 and upper_verts:
        cutter_face = fillet(upper_verts, radius=r_arch)

    # Also smoothly round the lower foot-to-ramp transitions (pts_yz[1] and pts_yz[4])
    bot_targets = [pts_yz[1], pts_yz[4]]
    lower_verts = [
        v
        for v in cutter_face.vertices()
        if any(math.hypot(v.X - tx, v.Y - ty) < 1e-3 for tx, ty in bot_targets)
    ]
    r_foot = p.get("side_arch_foot_r", 2.5)
    if r_foot > 0.1 and lower_verts:
        cutter_face = fillet(lower_verts, radius=r_foot)

    # Place on Plane.YZ at X = 0 and extrude symmetrically in both +X and -X directions
    span_x = p["top_width"] + 2.0 * p["leg_splay_ratio"] * h_perp + 60.0
    face_3d = Plane.YZ * cutter_face
    return extrude(face_3d, amount=span_x / 2.0, dir=Vector(1, 0, 0), both=True)


def _desk_trim_box_print_frame(p: dict[str, Any], h_perp: float) -> Part:
    """Half-space cutter removing everything below the desk plane Y_p < Z_p * tan(tilt)."""
    tilt_rad = math.radians(p["tilt_deg"])
    c, s = math.cos(tilt_rad), math.sin(tilt_rad)
    # Plane whose origin is (0, 0, 0) and whose +normal points DOWN below the desk:
    # Desk up normal in Print Frame is (0, cos(tilt), -sin(tilt)).
    # Desk down normal is (0, -cos(tilt), sin(tilt)).
    # Create huge rectangle on desk_plane centered along Z = depth/2 and extrude downward along (0, -c, s)
    desk_plane = Plane(
        origin=(0.0, (p["depth"] / 2.0) * math.tan(tilt_rad), p["depth"] / 2.0),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, -c, s),
    )
    span_x = p["top_width"] + 2.0 * p["leg_splay_ratio"] * h_perp + 80.0
    span_d = p["depth"] + 80.0
    rect = desk_plane * Face.make_rect(span_x, span_d)
    return extrude(rect, amount=40.0, dir=Vector(0.0, -c, s))


def _h_perp_for_front_height(p: dict[str, Any]) -> float:
    """Compute perpendicular top height so actual physical front top edge is exact front_height."""
    tilt_rad = math.radians(p["tilt_deg"])
    fr = p["front_fillet_r"]
    clip_rad = math.radians(p["front_clip_deg"])
    # The front fillet meets the flat top deck at Z = fr * sin(clip_rad) (after Z < 0 clip)
    # Wait: circle center is at Z_c = fr - d_clip = fr * cos(clip_rad), so top tangent is at Z = Z_c?
    # Let's check: circle radius R, center at (Y = H - R, Z = -d_clip + R).
    # It meets the flat top (Y = H) at Z = -d_clip + R = R * cos(clip_rad)!
    # And the highest point in desk Z_desk on the circular arc is slightly before Z_c, at angle tilt_rad:
    # Z_desk_max = (H - R)*cos(tilt) - Z_c*sin(tilt) + R = H*cos(tilt) - R*cos(clip_rad)*sin(tilt) + R*(1 - cos(tilt))
    # Solving Z_desk_max = front_height:
    z_c = fr * math.cos(clip_rad) if fr > 0.05 else 0.0
    return (
        p["front_height"] + z_c * math.sin(tilt_rad) - fr * (1.0 - math.cos(tilt_rad))
    ) / math.cos(tilt_rad)


def _build_print_part(p: dict[str, Any]) -> Part:
    """Build the printable Bose Riser in Print Orientation (front face flat on Z = 0)."""
    tilt_rad = math.radians(p["tilt_deg"])
    depth = p["depth"]
    wall_t = p["wall_t"]
    crown = p["crown_arch_rise"]

    fr = p["front_fillet_r"]
    clip_rad = math.radians(p["front_clip_deg"])
    d_clip = fr * (1.0 - math.cos(clip_rad)) if fr > 0.05 else 0.0

    h_perp = _h_perp_for_front_height(p)
    back_vertical_h = p["front_height"] - depth * math.sin(tilt_rad)

    # Compile-time geometric assertions
    assert p["front_height"] >= 18.0, "front_height too small"
    assert back_vertical_h >= wall_t + 6.0, (
        f"Rear height ({back_vertical_h:.2f}mm) too low for wall_t ({wall_t}mm)"
    )
    assert wall_t - crown >= 3.5, "Minimum mid-span deck thickness must be >= 3.5mm"
    if p["side_arch_h"] > 0:
        min_beam_rear = back_vertical_h - wall_t * math.cos(tilt_rad) - p["side_arch_h"]
        assert min_beam_rear >= 6.0, (
            f"Remaining side beam height at rear ({min_beam_rear:.2f}mm) < 6.0mm"
        )

    # 1. Extrude the sculpted U-arch profile from Z = -d_clip to Z = +depth
    #    (extending -d_clip allows a lush R2.0 front fillet clipped cleanly at 45° on Z = 0!)
    arch_2d = _arch_profile_2d(p, h_perp)
    body = extrude(arch_2d, amount=depth + d_clip, dir=Vector(0, 0, 1))
    if d_clip > 1e-6:
        body = body.moved(Location((0.0, 0.0, -d_clip)))

    # 2. Optional rear safety stop lip (default 0.0 = open flat deck like bose_raiser.stl)
    if p["rear_lip_h"] > 0.1:
        lip_h = p["rear_lip_h"]
        lip_t = p["rear_lip_t"]
        flat_span = p["top_width"] - 2.0 * p["outer_corner_r"] * math.tan(
            (math.pi / 2.0 - math.atan(p["leg_splay_ratio"])) / 2.0
        )
        lip_w = flat_span - 8.0
        lip_box = Location((0.0, h_perp + lip_h / 2.0, depth - lip_t / 2.0)) * Box(
            lip_w, lip_h, lip_t
        )
        body = body + lip_box

    # 3. Trim feet cleanly flush with the 8-deg tilted desk plane
    body = body - _desk_trim_box_print_frame(p, h_perp)

    # 4. Carve the flowing floating side-leg bridge arches
    if p["side_arch_h"] > 0.1:
        body = body - _side_arch_cutter_print_frame(p, h_perp)

    # 5. Cut smooth elliptical-rounded capsule top light louvers
    slot_count = int(p["slot_count"])
    if slot_count > 0:
        slot_w = p["slot_w"]
        slot_len = p["slot_len"]
        slot_pitch = p["slot_pitch"]
        total_slot_span = (slot_count - 1) * slot_pitch + slot_w
        flat_span = p["top_width"] - 2.0 * p["outer_corner_r"] * math.tan(
            (math.pi / 2.0 - math.atan(p["leg_splay_ratio"])) / 2.0
        )
        assert total_slot_span <= flat_span - 24.0, (
            f"Slots span ({total_slot_span:.1f}mm) too wide for flat deck ({flat_span:.1f}mm)"
        )
        assert slot_len <= depth - 18.0, "slot_len too close to front/rear beam edges"

        slot_2d = _rounded_capsule_slot_2d(
            slot_w, slot_len, p.get("slot_end_stretch", 1.45)
        )
        z_mid = depth / 2.0
        cut_y_start = h_perp + 3.0
        cut_thickness = wall_t + 8.0
        for i in range(slot_count):
            cx = (i - (slot_count - 1) / 2.0) * slot_pitch
            pl = Plane(
                origin=(cx, cut_y_start, z_mid),
                x_dir=(1.0, 0.0, 0.0),
                z_dir=(0.0, -1.0, 0.0),
            )
            slot_3d = extrude(pl * slot_2d, amount=cut_thickness, dir=Vector(0.0, -1.0, 0.0))
            body = body - slot_3d

    # 6. Apply smooth organic rounded fillets across all edges
    # 6a. Front face (Z = -d_clip) lush rounded fillet (will be clipped at 45° on Z = 0)
    if fr > 0.05:
        front_edges = [
            e
            for e in body.edges()
            if abs(e.bounding_box().min.Z + d_clip) < 1e-3
            and abs(e.bounding_box().max.Z + d_clip) < 1e-3
        ]
        if front_edges:
            body = fillet(front_edges, radius=fr)

    # 6b. Rear face (Z = depth) full rounded fillet (faces upward -> zero overhang!)
    rr = p["rear_fillet_r"]
    if rr > 0.05:
        rear_edges = [
            e
            for e in body.edges()
            if abs(e.bounding_box().min.Z - depth) < 1e-3
            and abs(e.bounding_box().max.Z - depth) < 1e-3
        ]
        if rear_edges:
            body = fillet(rear_edges, radius=rr)

    # 6c. Capsule slot rim rounded fillets (on top flat deck & arched underside)
    sr = p["slot_fillet_r"]
    if slot_count > 0 and sr > 0.05:
        z_margin = (depth - p["slot_len"]) / 2.0 - 1.5
        slot_rim_edges = [
            e
            for e in body.edges()
            if (
                e.bounding_box().min.Z > z_margin
                and e.bounding_box().max.Z < depth - z_margin
                and e.bounding_box().min.Y > h_perp - wall_t - 1.0
                and abs(e.center().X) < (slot_count * p["slot_pitch"]) / 2.0 + 4.0
                and (e.bounding_box().max.Y - e.bounding_box().min.Y) < 2.5
            )
        ]
        if slot_rim_edges:
            body = fillet(slot_rim_edges, radius=sr)

    # 6d. Side arch cutout edges (soft tactile fillet on outer/inner leg openings)
    aer = p["arch_edge_r"]
    if p["side_arch_h"] > 0.1 and aer > 0.05:
        c_t, s_t = math.cos(tilt_rad), math.sin(tilt_rad)
        arch_edges = []
        for e in body.edges():
            bb = e.bounding_box()
            mid = e.center()
            z_desk_mid = mid.Y * c_t - mid.Z * s_t
            if (
                bb.min.Z > 4.0
                and bb.max.Z < depth - 4.0
                and 0.3 < z_desk_mid < p["side_arch_h"] + 1.5
                and abs(mid.X) > p["top_width"] / 2.0 - 5.0
                and (bb.max.Z - bb.min.Z) > 0.8
            ):
                arch_edges.append(e)
        if arch_edges:
            try:
                body = fillet(arch_edges, radius=aer)
            except Exception:
                body = fillet(arch_edges, radius=min(0.6, aer))

    # 6e. Smooth rounded fillets on the 4 desk-contacting foot perimeter edges
    ftr = p["foot_fillet_r"]
    if ftr > 0.05:
        c_t, s_t = math.cos(tilt_rad), math.sin(tilt_rad)
        foot_edges = []
        for e in body.edges():
            bb = e.bounding_box()
            p0 = e.position_at(0.0)
            p1 = e.position_at(1.0)
            zd0 = p0.Y * c_t - p0.Z * s_t
            zd1 = p1.Y * c_t - p1.Z * s_t
            if (
                abs(zd0) < 0.08
                and abs(zd1) < 0.08
                and bb.min.Z > 0.5
                and bb.max.Z < depth - 0.5
            ):
                foot_edges.append(e)
        if foot_edges:
            try:
                body = fillet(foot_edges, radius=ftr)
            except Exception:
                pass

    # 7. Slice off Z < 0 cleanly flat -> leaves a lush R2.0 circular fillet meeting Z=0 at 45°!
    if d_clip > 1e-6:
        clip_box = Location((0.0, h_perp / 2.0, -20.0)) * Box(400.0, 200.0, 40.0)
        body = body - clip_box

    # Verify exact Z_min = 0
    bb = body.bounding_box()
    if abs(bb.min.Z) > 1e-6:
        body = body.moved(Location((0.0, 0.0, -bb.min.Z)))

    body.label = "bose_raiser"
    body.color = Color(*BAMBOO_JADE_RGBA)
    return body


def _to_desk_orientation(part: Part, p: dict[str, Any]) -> Part:
    """Rotate Print Frame part into real Desk Orientation (4 feet flat on Z = 0).

    Print Frame: X = width, Y = perp-to-top, Z = front(0)->back(60)
    Desk Frame:  X = width, Y = front(0)->back(~62), Z = vertical height above desk (>=0)
    """
    # Map (X, Y, Z)_print -> (X, Z, Y)_raw via rotate X by +90 deg, wait:
    # Let's verify exact rotation around X axis:
    # Rx(alpha): y' = y*cos(a) - z*sin(a), z' = y*sin(a) + z*cos(a)
    # We want z_desk = Y_p * cos(tilt) - Z_p * sin(tilt)
    #   => sin(a) = cos(tilt), cos(a) = -sin(tilt) => a = 90 + tilt (deg)!
    # Check y' with a = 90 + tilt:
    #   y' = Y_p * (-sin(tilt)) - Z_p * cos(tilt) -> negative depth (front at 0, back at -60)
    # Flip around Z by 180 deg (or keep front facing -Y toward camera!):
    # Wait: if front is at y' = 0 and back is at y' = +60, we want:
    #   y_desk = +Z_p * cos(tilt) + Y_p * sin(tilt)
    #   z_desk = +Y_p * cos(tilt) - Z_p * sin(tilt)
    # Check: rotate around X by -(90 - tilt) = tilt - 90 deg:
    #   cos(tilt - 90) = sin(tilt), sin(tilt - 90) = -cos(tilt)
    #   y' = Y_p * sin(tilt) - Z_p * (-cos(tilt)) = Z_p * cos(tilt) + Y_p * sin(tilt)  [YES!]
    #   z' = Y_p * (-cos(tilt)) + Z_p * sin(tilt) = -(Y_p * cos(tilt) - Z_p * sin(tilt)) [upside down!]
    # Instead, rotate around X by +(90 + tilt) then around Z by 180:
    #   Rx(90 + tilt): (X, -Y*sin - Z*cos, Y*cos - Z*sin)
    #   Rz(180):       (-X, +Y*sin + Z*cos, Y*cos - Z*sin)  [Right-handed, X symmetric, +Y = back, +Z = up!]
    desk_part = part.rotate(Axis.X, 90.0 + p["tilt_deg"]).rotate(Axis.Z, 180.0)
    bb = desk_part.bounding_box()
    desk_part = desk_part.moved(Location((0.0, -bb.min.Y, -bb.min.Z)))
    desk_part.label = "bose_raiser_desk"
    desk_part.color = Color(*BAMBOO_JADE_RGBA)
    return desk_part


def _speaker_mockup(p: dict[str, Any], desk_part: Part) -> Part:
    """Translucent Bose SoundLink Mini II reference envelope (~180 x 58 x 51 mm) on the riser."""
    spk_w, spk_d, spk_h = 180.0, 58.0, 51.0
    tilt_deg = p["tilt_deg"]
    tilt_rad = math.radians(tilt_deg)
    depth = p["depth"]

    # Rounded aluminum body silhouette
    spk = Box(spk_w, spk_d, spk_h)
    y_edges = [
        e
        for e in spk.edges()
        if abs(e.bounding_box().max.Y - e.bounding_box().min.Y - spk_d) < 0.1
    ]
    spk = fillet(y_edges, radius=8.0)

    # Shift so bottom sits at Z = 0, centered on Y = depth/2, then tilt around X by -tilt_deg
    # Find top-front corner of desk_part in Desk Frame:
    # In Print Frame, top deck center is (0, H_perp, depth/2)
    h_perp = _h_perp_for_front_height(p)
    # Transform (0, h_perp, depth/2) into Desk Frame before Y-shift:
    # Wait: compute exact Y-shift used in _to_desk_orientation!
    raw = _build_print_part(p).rotate(Axis.X, 90.0 + tilt_deg).rotate(Axis.Z, 180.0)
    raw_bb = raw.bounding_box()
    # Center of top deck in raw Desk Frame:
    # y_raw = Y_p * sin + Z_p * cos, z_raw = Y_p * cos - Z_p * sin
    c, s = math.cos(tilt_rad), math.sin(tilt_rad)
    y_top_mid = h_perp * s + (depth / 2.0) * c - raw_bb.min.Y
    z_top_mid = h_perp * c - (depth / 2.0) * s - raw_bb.min.Z

    # Place speaker bottom center at (0, y_top_mid, z_top_mid), rotated by -tilt_deg around X
    # (so front of speaker at -Y is HIGHER, matching the stand's 8-deg upward tilt)
    spk = spk.moved(Location((0.0, 0.0, spk_h / 2.0)))
    spk = spk.rotate(Axis.X, -tilt_deg)
    spk = spk.moved(Location((0.0, y_top_mid, z_top_mid)))
    spk.label = "bose_soundlink_mini_ref"
    spk.color = Color(*SPEAKER_GHOST_RGBA)
    return spk


def build(part: str = "default", **overrides: Any) -> Part | Compound:
    """Unified entry point for build123d export & preview.

    Parts:
    - "default" / "print": Printable orientation (front face on Z = 0, support-free)
    - "desk" / "assembly": Desk-use orientation (4 feet flat on Z = 0, 30mm front height)
    - "with_speaker": Desk-use orientation with translucent Bose SoundLink Mini mockup
    - "section": Mid-plane (X = 0) cutaway in desk orientation showing wall & louver profile
    """
    p = {**PARAMS, **overrides}
    printable = _build_print_part(p)

    if part in ("default", "print", "bose_raiser"):
        return printable

    desk = _to_desk_orientation(printable, p)
    if part in ("desk", "assembly"):
        return desk

    if part == "with_speaker":
        spk = _speaker_mockup(p, desk)
        return Compound(label="bose_raiser_with_speaker", children=[desk, spk])

    if part == "section":
        cut_box = Location((120.0, 30.0, 30.0)) * Box(240.0, 200.0, 120.0)
        sec = desk - cut_box
        sec.label = "bose_raiser_section"
        sec.color = Color(*BAMBOO_JADE_RGBA)
        return sec

    raise ValueError(
        f"Unknown part '{part}'. Expected one of: default, print, desk, assembly, with_speaker, section"
    )


if __name__ == "__main__":
    p_def = build("default")
    p_desk = build("desk")
    print("Print bbox:", p_def.bounding_box())
    print("Desk bbox: ", p_desk.bounding_box())
    print("Volume:    ", round(p_def.volume, 2), "mm^3")
