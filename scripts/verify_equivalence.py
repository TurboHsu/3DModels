#!/usr/bin/env python3
"""Verify geometric equivalence between OpenSCAD baseline STLs and build123d STLs.

Usage:
  uv run verify-eq <baseline.stl> <candidate.stl>
  uv run verify-eq --model <model_name>
  uv run verify-eq --all
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class ComparisonResult:
    name: str
    passed: bool
    bbox_err: float
    zmin_base: float
    zmin_cand: float
    vol_base: float
    vol_cand: float
    vol_rel_pct: float
    com_err: float
    p95_dist: float
    p99_dist: float
    max_dist: float
    worst_point: tuple[float, float, float]
    watertight: bool
    bodies: int
    reasons: list[str]


def _surface_distances(src: trimesh.Trimesh, dst: trimesh.Trimesh, n_samples: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    # Use trimesh area-weighted surface sampling
    pts, _ = trimesh.sample.sample_surface(src, n_samples, seed=int(rng.integers(0, 2**31 - 1)))
    _, dists, _ = trimesh.proximity.closest_point(dst, pts)
    return dists, pts


def compare_meshes(
    baseline_path: Path,
    candidate_path: Path,
    *,
    samples: int = 20000,
    bbox_tol: float = 0.08,
    vol_tol_pct: float = 0.8,
    com_tol: float = 0.15,
    p99_tol: float = 0.08,
    max_tol: float = 0.25,
) -> ComparisonResult:
    base = trimesh.load_mesh(baseline_path, force="mesh")
    cand = trimesh.load_mesh(candidate_path, force="mesh")

    bbox_err = float(np.max(np.abs(base.bounds - cand.bounds)))
    zmin_base = float(base.bounds[0, 2])
    zmin_cand = float(cand.bounds[0, 2])

    vol_base = float(abs(base.volume))
    vol_cand = float(abs(cand.volume))
    vol_rel_pct = abs(vol_cand - vol_base) / max(vol_base, 1e-9) * 100.0

    com_err = float(np.linalg.norm(base.center_mass - cand.center_mass))

    d_b2c, pts_b = _surface_distances(base, cand, samples, seed=42)
    d_c2b, pts_c = _surface_distances(cand, base, samples, seed=43)

    all_d = np.concatenate([d_b2c, d_c2b])
    all_pts = np.vstack([pts_b, pts_c])
    p95 = float(np.percentile(all_d, 95))
    p99 = float(np.percentile(all_d, 99))
    worst_idx = int(np.argmax(all_d))
    max_d = float(all_d[worst_idx])
    worst_pt = tuple(round(float(v), 2) for v in all_pts[worst_idx])

    watertight = bool(cand.is_watertight)
    bodies = len(cand.split(only_watertight=False))

    reasons: list[str] = []
    if not watertight:
        reasons.append("candidate mesh is NOT watertight")
    if bbox_err > bbox_tol:
        reasons.append(f"bbox_err {bbox_err:.3f}mm > {bbox_tol}mm")
    if vol_rel_pct > vol_tol_pct:
        reasons.append(f"vol_err {vol_rel_pct:.3f}% > {vol_tol_pct}%")
    if com_err > com_tol:
        reasons.append(f"com_err {com_err:.3f}mm > {com_tol}mm")
    if p99 > p99_tol:
        reasons.append(f"p99_dist {p99:.3f}mm > {p99_tol}mm")
    if max_d > max_tol:
        reasons.append(f"max_dist {max_d:.3f}mm > {max_tol}mm at {worst_pt}")

    return ComparisonResult(
        name=candidate_path.name,
        passed=len(reasons) == 0,
        bbox_err=bbox_err,
        zmin_base=zmin_base,
        zmin_cand=zmin_cand,
        vol_base=vol_base,
        vol_cand=vol_cand,
        vol_rel_pct=vol_rel_pct,
        com_err=com_err,
        p95_dist=p95,
        p99_dist=p99,
        max_dist=max_d,
        worst_point=worst_pt,
        watertight=watertight,
        bodies=bodies,
        reasons=reasons,
    )


def print_result(res: ComparisonResult) -> None:
    status = "PASS" if res.passed else "FAIL"
    print(f"  [{status}] {res.name}")
    print(
        f"         bbox_err={res.bbox_err:.3f}mm | Z_min: {res.zmin_base:.3f} -> {res.zmin_cand:.3f} | "
        f"vol: {res.vol_base:.1f} -> {res.vol_cand:.1f} ({res.vol_rel_pct:.3f}%) | com_err={res.com_err:.3f}mm"
    )
    print(
        f"         surf_dist: p95={res.p95_dist:.3f}mm p99={res.p99_dist:.3f}mm max={res.max_dist:.3f}mm "
        f"@ {res.worst_point} | watertight={res.watertight} bodies={res.bodies}"
    )
    for r in res.reasons:
        print(f"         -> {r}")


def verify_model(model_name: str, args: argparse.Namespace) -> bool:
    base_dir = REPO_ROOT / "_baseline" / model_name / "stl"
    cand_dir = REPO_ROOT / model_name / "stl"
    if not base_dir.is_dir():
        print(f"Error: baseline directory not found: {base_dir}", file=sys.stderr)
        return False

    base_stls = sorted(base_dir.glob("*.stl"))
    if not base_stls:
        print(f"Error: no baseline STLs found in {base_dir}", file=sys.stderr)
        return False

    print(f"\n=== Equivalence Check: {model_name} ({len(base_stls)} parts) ===")
    all_ok = True
    for base_stl in base_stls:
        cand_stl = cand_dir / base_stl.name
        if not cand_stl.is_file():
            print(f"  [FAIL] {base_stl.name} -> missing candidate STL: {cand_stl}")
            all_ok = False
            continue
        res = compare_meshes(
            base_stl,
            cand_stl,
            samples=args.samples,
            bbox_tol=args.bbox_tol,
            vol_tol_pct=args.vol_tol,
            com_tol=args.com_tol,
            p99_tol=args.p99_tol,
            max_tol=args.max_tol,
        )
        print_result(res)
        if not res.passed:
            all_ok = False
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify geometric equivalence against OpenSCAD baseline STLs.")
    parser.add_argument("files", nargs="*", help="Optional pair: <baseline.stl> <candidate.stl>")
    parser.add_argument("--model", "-m", action="append", help="Model directory name to verify against _baseline/<model>/stl/")
    parser.add_argument("--all", action="store_true", help="Verify all models present in _baseline/")
    parser.add_argument("--samples", type=int, default=20000, help="Surface sample points per direction (default: 20000)")
    parser.add_argument("--bbox-tol", type=float, default=0.08, help="Max bounding-box diff in mm (default: 0.08)")
    parser.add_argument("--vol-tol", type=float, default=0.8, help="Max relative volume diff in %% (default: 0.8)")
    parser.add_argument("--com-tol", type=float, default=0.15, help="Max center-of-mass diff in mm (default: 0.15)")
    parser.add_argument("--p99-tol", type=float, default=0.08, help="Max 99th-percentile surface distance in mm (default: 0.08)")
    parser.add_argument("--max-tol", type=float, default=0.25, help="Max Hausdorff surface distance in mm (default: 0.25)")
    args = parser.parse_args()

    if args.files:
        if len(args.files) != 2:
            parser.error("Provide exactly two STL files: <baseline.stl> <candidate.stl>")
        res = compare_meshes(
            Path(args.files[0]),
            Path(args.files[1]),
            samples=args.samples,
            bbox_tol=args.bbox_tol,
            vol_tol_pct=args.vol_tol,
            com_tol=args.com_tol,
            p99_tol=args.p99_tol,
            max_tol=args.max_tol,
        )
        print_result(res)
        return 0 if res.passed else 1

    models: list[str] = []
    if args.all:
        baseline_root = REPO_ROOT / "_baseline"
        if baseline_root.is_dir():
            models = sorted(p.name for p in baseline_root.iterdir() if p.is_dir())
    elif args.model:
        models = args.model
    else:
        parser.error("Specify <baseline.stl> <candidate.stl>, --model <name>, or --all.")

    ok = True
    for m in models:
        if not verify_model(m, args):
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
