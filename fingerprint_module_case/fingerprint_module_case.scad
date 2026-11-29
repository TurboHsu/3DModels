// ============================================================================
// Fingerprint Module Enclosure (1:1 STEP Reconstruction + 4x D6x2 Magnet Pockets)
// Reference: https://oshwhub.com/e-x-e/zhi-wen-mo-kuai-_hp (指纹外壳.STEP)
//
// Print Orientation:
//   - Closed bottom face flat on build plate (Z = 0), open cavity facing +Z.
//   - Bottom D6x2 magnet pockets require minimal support (or short 6.2 mm bridging).
//   - All internal cavity, screw boss, USB-C cutout, and support pad dimensions
//     are reconstructed 1:1 from the original STEP B-Rep geometry.
// ============================================================================

/* [Export / View Mode] */
// "case" = enclosure with 4x D6x2 bottom magnet pockets (default)
// "case_orig" = exact 1:1 STEP clone (no magnets, H = 5.5 mm)
// "pin" / "pin_M" = 3D-printable press-fit pin, Medium (default, w = 1.44 mm)
// "pin_S" = press-fit pin, Small (w = 1.34 mm, for tighter holes)
// "pin_L" = press-fit pin, Large (w = 1.54 mm, for looser holes)
// "pin_4pack" = 4x Medium pins plated together for one-shot printing
// "assembly" = enclosure + mock 1.6 mm PCB + 4x installed pins
// "section_x" = cutaway at Y = 0 (USB-C cutout & support pad)
// "section_magnet" = cutaway at Y = +magnet_y (magnet pocket & roof thickness)
// "section_pin" = cutaway at Y = +boss_y (pin seated through mock PCB into hole)
// "check_pcb_interference" = CSG overlap check between pin_L and Ø2.2 mm PCB hole
// "check_bottom_clearance" = CSG overlap check between pin_L tip and blind hole floor
part = "case";

/* [Original 1:1 Enclosure Dimensions (mm)] */
outer_x = 34.0;          // X: -17.0 .. +17.0
outer_y = 24.0;          // Y: -12.0 .. +12.0
outer_r = 2.0;           // Outer vertical corner fillet radius
wall_t = 1.5;            // Side wall thickness (inner: 31.0 x 21.0)
orig_base_h = 1.5;       // Original STEP bottom floor thickness (5.5 - 4.0)
cavity_h = 4.0;          // Internal cavity depth (Z = base_h .. total_h)

/* [Corner Screw Bosses (1:1 from STEP)] */
boss_x = 15.0;           // Boss centers at (±15.0, ±10.0), concentric with outer R2
boss_y = 10.0;
boss_r = 2.0;            // Boss outer radius (Ø4.0 mm)
screw_hole_d = 1.6;      // Blind screw hole diameter (r = 0.8 mm, depth = cavity_h)

/* [USB-C Cutout & Internal Support Pad on +X Wall (1:1 from STEP)] */
usbc_w = 9.0;            // Cutout width (Y: -4.5 .. +4.5)
usbc_h = 3.3;            // Cutout height from top rim downwards
usbc_r = 1.25;           // Bottom corner radius of USB-C cutout (centers at Y = ±3.25)
usbc_pad_x_min = 8.15;   // Inner -X edge of USB-C support pad (X: 8.15 .. 15.5)
usbc_pad_r = 1.5;        // Inner corner radius of support pad (centers at X = 9.65, Y = ±3.0)

/* [Bottom 4x D6x2 Magnet Recesses (mm)] */
enable_magnets = true;
magnet_d = 6.0;          // Nominal magnet diameter
magnet_h = 2.0;          // Nominal magnet thickness
magnet_d_tol = 0.2;      // Glue/drop-in diameter clearance (pocket Ø6.2 mm)
magnet_h_tol = 0.1;      // Depth clearance so magnet sits flush/slightly recessed (2.1 mm)
magnet_chamfer = 0.3;    // Bottom entry chamfer for easy insertion & support cleanup
magnet_roof_h = 1.2;     // Solid floor thickness above magnet pockets (>= 1.2 mm)
magnet_x = 12.0;         // Magnet centers at (±12.0, ±7.0) -> 1.9 mm wall on X & Y edges
magnet_y = 7.0;

/* [3D-Printable L-Shaped Press-Fit Pin (for Ø1.6x4.0 Corner Holes)] */
pin_w = 1.44;                // Default pin shaft width along X (mm)
pin_w_S = 1.34;              // Small / looser fit (circum-Ø 1.47 mm, barb Ø1.56 mm)
pin_w_M = 1.44;              // Medium / default fit (circum-Ø 1.56 mm, barb Ø1.65 mm)
pin_w_L = 1.54;              // Large / tighter fit (circum-Ø 1.65 mm, barb Ø1.75 mm)
pin_z = 1.00;                // Coplanar print height (5 layers at 0.20 mm layer height)
pin_chamfer = 0.20;          // 45° octagon corner chamfer along Z & X (1 layer)
pin_shaft_len = 4.8;         // Shaft length below head (fits 1.0..2.0 mm PCB, 0.8 mm bottom margin at 1.6 mm PCB)
pin_heel = 0.85;             // Flush outer -X heel width from shaft center (1.15 mm inside R2.0 corner)
pin_arm = 2.80;              // Single inward +X L-arm length from shaft center (spans Ø2.2 PCB hole)
pin_head_h = 1.2;            // Cap axial thickness along Y
pin_head_chamfer = 0.30;     // Outer cap corner chamfer on Y = 0 face
pin_arm_tip_chamfer = 0.20;  // Lower corner chamfer on +X tip of L-arm
pin_neck_fillet = 0.25;      // 45° inner elbow fillet on +X side only (Y = 1.20..1.45)
pin_barb_out = 0.05;         // Micro-barb radial protrusion per X flank
mock_pcb_t = 1.6;            // Reference PCB thickness for assembly/section verification
mock_pcb_hole_d = 2.2;       // Standard M2 PCB mounting hole diameter

/* [Mesh Resolution] */
$fn = 72;
eps = 0.02;

// ============================================================================
// Derived Dimensions & Compile-Time Assertions
// ============================================================================
use_magnets = (part == "case_orig") ? false : enable_magnets;

inner_x = outer_x - 2 * wall_t;                     // 31.0
inner_y = outer_y - 2 * wall_t;                     // 21.0
usbc_pad_h = cavity_h - usbc_h;                     // 0.7 mm

magnet_pocket_d = magnet_d + magnet_d_tol;          // 6.2 mm
magnet_pocket_r = magnet_pocket_d / 2;              // 3.1 mm
magnet_pocket_h = magnet_h + magnet_h_tol;          // 2.1 mm

base_h = use_magnets ? max(orig_base_h, magnet_pocket_h + magnet_roof_h) : orig_base_h;
total_h = base_h + cavity_h;                        // 7.3 mm (magnet) / 5.5 mm (orig)

magnet_wall_x = outer_x / 2 - magnet_x - magnet_pocket_r;
magnet_wall_y = outer_y / 2 - magnet_y - magnet_pocket_r;
magnet_gap_x = 2 * magnet_x - magnet_pocket_d;
magnet_gap_y = 2 * magnet_y - magnet_pocket_d;
actual_roof_h = base_h - magnet_pocket_h;

assert(wall_t >= 1.2 - 1e-6, "Side wall too thin (< 1.2 mm)");
assert(usbc_pad_h > 0, "USB-C cutout height exceeds cavity height");
if (use_magnets) {
    assert(actual_roof_h >= 1.2 - 1e-6, "Solid roof above magnet pockets too thin (< 1.2 mm)");
    assert(magnet_wall_x >= 1.2 - 1e-6, "Outer X wall around magnet pockets too thin (< 1.2 mm)");
    assert(magnet_wall_y >= 1.2 - 1e-6, "Outer Y wall around magnet pockets too thin (< 1.2 mm)");
    assert(magnet_gap_x >= 2.0 - 1e-6, "Left/right magnet pockets too close");
    assert(magnet_gap_y >= 2.0 - 1e-6, "Front/back magnet pockets too close");
}
assert(pin_heel <= boss_r - 0.5 + 1e-6, "Pin heel too close to outer corner");
assert(pin_arm >= mock_pcb_hole_d / 2 + 1.0 - 1e-6, "Pin L-arm overlap on PCB too small");
assert(pin_w_L / 2 + pin_neck_fillet < mock_pcb_hole_d / 2, "Pin neck fillet interferes with PCB hole");
assert(pin_z >= 1.0 - 1e-6 && pin_z <= screw_hole_d + 1e-6, "Pin height out of valid range");
assert(pin_w_S - 2 * pin_chamfer >= 0.8 - 1e-6, "Pin bed contact strip too narrow (< 0.8 mm)");
assert(pin_shaft_len <= mock_pcb_t + cavity_h - 0.2 + 1e-6, "Pin shaft bottoms out in blind hole");

echo(str(
    "Summary: part=", part,
    " | size=", outer_x, "x", outer_y, "x", total_h, " mm",
    " | base_h=", base_h, " mm (cavity_h=", cavity_h, " mm)",
    " | magnets=", use_magnets
        ? str("4x D", magnet_pocket_d, "x", magnet_pocket_h, " at (±", magnet_x, ", ±", magnet_y,
              "), wall_xy=", magnet_wall_x, "/", magnet_wall_y, " mm, roof=", actual_roof_h, " mm")
        : "OFF (1:1 STEP)"
));

// ============================================================================
// 2D Helper Modules
// ============================================================================
module rounded_rect_2d(w, d, r) {
    hull() {
        for (sx = [-1, 1], sy = [-1, 1]) {
            translate([sx * (w / 2 - r), sy * (d / 2 - r)])
                circle(r = r);
        }
    }
}

// USB-C internal support pad footprint (X: usbc_pad_x_min .. inner_x/2, Y: ±usbc_w/2)
// Rounded at the two -X corners with radius usbc_pad_r, flat against +X inner wall.
module usbc_pad_2d() {
    x_right = inner_x / 2 + eps;
    hull() {
        // Two rounded inner (-X) corners
        for (sy = [-1, 1]) {
            translate([usbc_pad_x_min + usbc_pad_r, sy * (usbc_w / 2 - usbc_pad_r)])
                circle(r = usbc_pad_r);
        }
        // Flat +X edge merging cleanly into the +X wall
        translate([x_right - 0.1, -usbc_w / 2])
            square([0.1, usbc_w]);
    }
}

// USB-C cutout cross-section in Y-Z plane (extruded along +X wall)
// Y: -usbc_w/2 .. +usbc_w/2, Z: (base_h + usbc_pad_h) .. (total_h + eps)
module usbc_cutout_3d() {
    z_bot = base_h + usbc_pad_h;
    x_start = inner_x / 2 - eps;
    x_len = wall_t + 2 * eps;

    translate([x_start, 0, 0])
        rotate([0, 90, 0])
            linear_extrude(height = x_len)
                // After rotate([0, 90, 0]): local X -> -Z, local Y -> +Y
                // Easier: build in (X_local = -Z, Y_local = Y)
                hull() {
                    // Bottom rounded corners (at z = z_bot + usbc_r)
                    for (sy = [-1, 1]) {
                        translate([-(z_bot + usbc_r), sy * (usbc_w / 2 - usbc_r)])
                            circle(r = usbc_r);
                    }
                    // Open top rim extending above total_h
                    translate([-(total_h + 1.0), -usbc_w / 2])
                        square([1.0, usbc_w]);
                }
}

// Single magnet pocket at Z = 0 with bottom entry chamfer
module magnet_pocket_3d() {
    // Main cylindrical recess
    translate([0, 0, -eps])
        cylinder(d = magnet_pocket_d, h = magnet_pocket_h + eps);
    // Entry chamfer at Z = 0
    if (magnet_chamfer > 0) {
        translate([0, 0, -eps])
            cylinder(
                d1 = magnet_pocket_d + 2 * magnet_chamfer,
                d2 = magnet_pocket_d,
                h = magnet_chamfer + eps
            );
    }
}

// ============================================================================
// Main Enclosure Assembly
// ============================================================================
module fingerprint_case(with_magnets = true) {
    difference() {
        union() {
            // 1. Hollow outer shell (solid base + side walls)
            difference() {
                linear_extrude(height = total_h)
                    rounded_rect_2d(outer_x, outer_y, outer_r);

                translate([0, 0, base_h])
                    linear_extrude(height = cavity_h + eps)
                        square([inner_x, inner_y], center = true);
            }

            // 2. Four corner screw bosses inside cavity (concentric with outer R2)
            for (sx = [-1, 1], sy = [-1, 1]) {
                translate([sx * boss_x, sy * boss_y, base_h - eps])
                    cylinder(r = boss_r, h = cavity_h + eps);
            }

            // 3. Internal USB-C support pad (0.7 mm raised step on cavity floor)
            translate([0, 0, base_h - eps])
                linear_extrude(height = usbc_pad_h + eps)
                    usbc_pad_2d();
        }

        // 4. Four corner blind screw holes (Ø1.6 mm, depth = cavity_h)
        for (sx = [-1, 1], sy = [-1, 1]) {
            translate([sx * boss_x, sy * boss_y, base_h])
                cylinder(d = screw_hole_d, h = cavity_h + eps);
        }

        // 5. USB-C cutout through +X outer wall
        usbc_cutout_3d();

        // 6. Optional 4x D6x2 magnet bonding recesses on bottom face (Z = 0)
        if (with_magnets) {
            for (sx = [-1, 1], sy = [-1, 1]) {
                translate([sx * magnet_x, sy * magnet_y, 0])
                    magnet_pocket_3d();
            }
        }
    }
}

// ============================================================================
// 3D-Printable L-Shaped Flat-Printed Barbed Press-Fit Pin (100% Support-Free)
// ============================================================================
// Thin 45°-chamfered asymmetric octagon slice in the X-Z plane at Y = y
module oct_slice_asym(y, x0, x1, z0, z1, cb, ct) {
    translate([0, y, 0])
        rotate([90, 0, 0])
            linear_extrude(height = 0.002, center = true)
                polygon(points = [
                    [x0 + cb, z0],
                    [x1 - cb, z0],
                    [x1,      z0 + cb],
                    [x1,      z1 - ct],
                    [x1 - ct, z1],
                    [x0 + ct, z1],
                    [x0,      z1 - ct],
                    [x0,      z0 + cb]
                ]);
}

// Single L-shaped press-fit pin lying flat on Z = 0, axis along +Y, shaft centered at X = 0
module press_fit_pin(w = pin_w) {
    hc = pin_head_chamfer;
    atc = pin_arm_tip_chamfer;
    y0 = pin_head_h;
    c = pin_chamfer;

    // Station table: [dy_from_head, x0, x1, z0, z1, cb, ct]
    // Note: z0 = 0.00 all the way to the tip -> 100% flat bottom, zero overhang > 45°
    stations = [
        [-eps,          -w / 2,                w / 2 + pin_neck_fillet, 0, pin_z, c,    c],
        [0.00,          -w / 2,                w / 2 + pin_neck_fillet, 0, pin_z, c,    c],
        [0.25,          -w / 2,                w / 2,                   0, pin_z, c,    c], // End of +X inner elbow fillet
        [1.90,          -w / 2,                w / 2,                   0, pin_z, c,    c], // Straight PCB shank
        [2.10,          -w / 2 - pin_barb_out, w / 2 + pin_barb_out,    0, pin_z, c,    c], // Barb 1 peak (steep shoulder facing -Y)
        [2.75,          -w / 2,                w / 2,                   0, pin_z, c,    c], // Barb 1 gentle +Y entry taper
        [2.95,          -w / 2 - pin_barb_out, w / 2 + pin_barb_out,    0, pin_z, c,    c], // Barb 2 peak
        [3.60,          -w / 2,                w / 2,                   0, pin_z, c,    c], // Barb 2 gentle +Y entry taper
        [3.70,          -w / 2,                w / 2,                   0, pin_z, c,    c], // Flat-bottom tip taper start
        [pin_shaft_len, -0.40,                 0.40,                    0, 0.60,  0.10, 0.20] // Flat-bottom nose (Z=0..0.60)
    ];

    union() {
        // Asymmetric L-head cap (Y = 0 .. pin_head_h): flush -X heel, clamping +X arm
        linear_extrude(height = pin_z)
            polygon(points = [
                [-pin_heel + hc,  0],
                [ pin_arm - hc,   0],
                [ pin_arm,        hc],
                [ pin_arm,        y0 - atc],
                [ pin_arm - atc,  y0],
                [-pin_heel,       y0],
                [-pin_heel,       hc]
            ]);

        // Shaft lofted via pairwise hull() across consecutive octagonal stations
        for (i = [0 : len(stations) - 2]) {
            s0 = stations[i];
            s1 = stations[i + 1];
            hull() {
                oct_slice_asym(y0 + s0[0], s0[1], s0[2], s0[3], s0[4], s0[5], s0[6]);
                oct_slice_asym(y0 + s1[0], s1[1], s1[2], s1[3], s1[4], s1[5], s1[6]);
            }
        }
    }
}

// Position a flat-printed pin vertically inserted into corner hole (x, y) through mock PCB
module installed_pin_at(x, y, w = pin_w_M, ang = 0) {
    translate([x, y, total_h + mock_pcb_t + pin_head_h])
        rotate([0, 0, ang])
            rotate([-90, 0, 0])
                translate([0, 0, -pin_z / 2])
                    press_fit_pin(w);
}

// Reference 1.6 mm PCB with Ø2.2 mm corner mounting holes for assembly/section verification
module mock_pcb() {
    translate([0, 0, total_h])
        linear_extrude(height = mock_pcb_t)
            difference() {
                rounded_rect_2d(outer_x, outer_y, outer_r);
                for (sx = [-1, 1], sy = [-1, 1]) {
                    translate([sx * boss_x, sy * boss_y])
                        circle(d = mock_pcb_hole_d);
                }
            }
}

// ============================================================================
// Part Dispatcher
// ============================================================================
if (part == "case") {
    fingerprint_case(with_magnets = use_magnets);
} else if (part == "case_orig") {
    fingerprint_case(with_magnets = false);
} else if (part == "pin" || part == "pin_M") {
    press_fit_pin(pin_w_M);
} else if (part == "pin_S") {
    press_fit_pin(pin_w_S);
} else if (part == "pin_L") {
    press_fit_pin(pin_w_L);
} else if (part == "pin_4pack") {
    for (ix = [-0.5, 0.5], iy = [-0.5, 0.5]) {
        translate([ix * 7.0 - (pin_arm - pin_heel) / 2, iy * 9.0 - (pin_head_h + pin_shaft_len) / 2, 0])
            press_fit_pin(pin_w_M);
    }
} else if (part == "assembly") {
    fingerprint_case(with_magnets = use_magnets);
    %color([0.1, 0.55, 0.25, 0.45]) mock_pcb();
    for (sx = [-1, 1], sy = [-1, 1]) {
        color([0.95, 0.45, 0.15])
            installed_pin_at(sx * boss_x, sy * boss_y, pin_w_M, (sx < 0) ? 0 : 180);
    }
} else if (part == "section_x") {
    difference() {
        fingerprint_case(with_magnets = use_magnets);
        translate([-50, -50, -5])
            cube([100, 50, 30]); // Keep Y >= 0
    }
} else if (part == "section_magnet") {
    difference() {
        fingerprint_case(with_magnets = use_magnets);
        translate([-50, magnet_y - 50, -5])
            cube([100, 50, 30]); // Cut right through Y = magnet_y
    }
} else if (part == "section_pin") {
    difference() {
        union() {
            fingerprint_case(with_magnets = use_magnets);
            color([0.1, 0.55, 0.25]) mock_pcb();
            for (sx = [-1, 1], sy = [-1, 1]) {
                color([0.95, 0.45, 0.15])
                    installed_pin_at(sx * boss_x, sy * boss_y, pin_w_M, (sx < 0) ? 0 : 180);
            }
        }
        translate([-50, boss_y - 100, -5])
            cube([100, 100, 30]); // Keep Y >= boss_y, bisecting +Y corner holes & pins
    }
} else if (part == "check_pcb_interference") {
    intersection() {
        translate([-20, -15, total_h])
            cube([40, 30, mock_pcb_t - 0.01]); // Exclude top coplanar seating plane at Z = total_h + mock_pcb_t
        mock_pcb();
        union() {
            for (sx = [-1, 1], sy = [-1, 1]) {
                installed_pin_at(sx * boss_x, sy * boss_y, pin_w_L, (sx < 0) ? 0 : 180);
            }
        }
    }
} else if (part == "check_bottom_clearance") {
    intersection() {
        translate([-20, -15, 0])
            cube([40, 30, base_h + 0.1]);
        union() {
            for (sx = [-1, 1], sy = [-1, 1]) {
                installed_pin_at(sx * boss_x, sy * boss_y, pin_w_L, (sx < 0) ? 0 : 180);
            }
        }
    }
} else {
    assert(false, str("Unknown part: ", part));
}
