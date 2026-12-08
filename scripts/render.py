#!/usr/bin/env python3
"""Render build123d (and legacy OpenSCAD) models into STEP/STL/3MF and PNG previews.

Usage:
  uv run render <model_dir>
  uv run render --all
  uv run render <model_dir> --formats step,stl
  uv run render <model_dir> --formats step,3mf
  uv run render <model_dir> --export-only
  uv run render <model_dir> --preview-only
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from scripts.cad_common import (
    REPO_ROOT,
    build_part,
    check_shape_geometry,
    discover_model_dirs,
    export_shape,
    render_preview_png,
)

DEFAULT_FORMATS = ["step"]

DEFAULT_PREVIEWS = [
    {
        "output": "preview/iso.png",
        "camera": "130,-95,115,0,0,0",
        "imgsize": "900,700",
    },
    {
        "output": "preview/side.png",
        "camera": "0,0,200,0,0,0",
        "projection": "ortho",
        "imgsize": "900,700",
    },
    {
        "output": "preview/front.png",
        "camera": "200,0,0,0,0,0",
        "projection": "ortho",
        "imgsize": "900,700",
    },
]

STRICT_FLAGS = [
    "--hardwarnings",
    "--check-parameters=true",
    "--check-parameter-ranges=true",
]


def load_dotenv(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.is_file():
        return values
    for raw in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def find_openscad(explicit: str | None) -> str:
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    for env_key in ("OPENSCAD_CLI", "OPENSCAD"):
        if os.environ.get(env_key):
            candidates.append(os.environ[env_key])

    dotenv = load_dotenv(REPO_ROOT / ".env")
    for env_key in ("OPENSCAD_CLI", "OPENSCAD"):
        if dotenv.get(env_key):
            candidates.append(dotenv[env_key])

    candidates.extend(
        [
            r"C:\Program Files\OpenSCAD\openscad.com",
            r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
            "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
            "openscad",
        ]
    )

    for cand in candidates:
        if Path(cand).is_file():
            return str(Path(cand))
        resolved = shutil.which(cand)
        if resolved:
            return resolved

    raise FileNotFoundError(
        "OpenSCAD CLI not found. Set OPENSCAD_CLI in .env or pass --openscad."
    )


def format_define(key: str, val: Any) -> str:
    if isinstance(val, bool):
        return f"{key}={'true' if val else 'false'}"
    if isinstance(val, (int, float)):
        return f"{key}={val}"
    escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
    return f'{key}="{escaped}"'


def run_openscad(openscad: str, args: list[str], parse_summary: bool = False) -> None:
    cmd = [openscad, *args]
    print("  >", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    json_line: str | None = None
    for stream in (result.stdout, result.stderr):
        if not stream.strip():
            continue
        for line in stream.strip().splitlines():
            if parse_summary and line.lstrip().startswith("{"):
                json_line = line
            elif any(k in line for k in ("Status:", "Facets:", "Vertices:", "WARNING", "ERROR", "ECHO:")):
                print("    ", line)
    if result.returncode != 0:
        if result.stderr.strip():
            print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"OpenSCAD exited with code {result.returncode}")
    if parse_summary and json_line:
        try:
            data = json.loads(json_line)
            geom = data.get("geometry")
            if geom:
                bbox = geom.get("bounding_box", {})
                size = [round(v, 2) for v in bbox.get("size", [])]
                z_min = round(bbox.get("min", [0, 0, 0])[2], 3)
                print(
                    f"    Geometry: simple={geom.get('simple')} dims={geom.get('dimensions')} "
                    f"facets={geom.get('facets')} size={size} Z_min={z_min:.3f}"
                )
                if not geom.get("simple"):
                    raise RuntimeError("Non-simple / non-manifold geometry detected!")
        except json.JSONDecodeError:
            pass


def resolve_config(model_dir: Path) -> dict[str, Any]:
    manifest = model_dir / "render.json"
    if manifest.is_file():
        return json.loads(manifest.read_text(encoding="utf-8"))

    py_files = sorted(model_dir.glob("*.py"))
    if py_files:
        preferred = model_dir / f"{model_dir.name}.py"
        entry = preferred if preferred.is_file() else py_files[0]
        return {
            "backend": "build123d",
            "entry": entry.name,
            "formats": DEFAULT_FORMATS,
            "parts": [{"name": entry.stem}],
            "previews": DEFAULT_PREVIEWS,
        }

    scad_files = sorted(model_dir.glob("*.scad"))
    if not scad_files:
        raise FileNotFoundError(f"No render.json, .py, or .scad found in {model_dir}")

    preferred = model_dir / f"{model_dir.name}.scad"
    scad_file = preferred if preferred.is_file() else scad_files[0]
    return {
        "backend": "openscad",
        "scad": scad_file.name,
        "stls": [{"output": f"stl/{scad_file.stem}.stl"}],
        "previews": DEFAULT_PREVIEWS,
    }


def render_build123d_model(
    model_dir: Path,
    cfg: dict[str, Any],
    *,
    do_export: bool,
    do_preview: bool,
    formats_override: list[str] | None,
) -> None:
    entry = cfg.get("entry", f"{model_dir.name}.py")
    formats = formats_override or cfg.get("formats", DEFAULT_FORMATS)
    parts = cfg.get("parts", [])

    if do_export:
        for item in parts:
            name = item["name"]
            defines = item.get("defines", {})
            item_entry = item.get("entry", entry)
            item_formats = formats_override or item.get("formats", formats)
            print(f"  > build123d {item_entry} -> {name} {defines or ''} [{','.join(item_formats)}]")
            shape = build_part(model_dir, item_entry, defines)
            metrics = check_shape_geometry(shape)
            print(
                f"    Geometry: valid={metrics['valid']} solids={metrics['solids']} "
                f"vol={metrics['volume']}mm^3 size={metrics['size']} Z_min={metrics['z_min']:.3f}"
            )
            if not metrics["valid"]:
                raise RuntimeError(f"Invalid B-Rep geometry detected for {name}!")
            written = export_shape(shape, model_dir, name, item_formats)
            for p in written:
                print(f"    Wrote: {p.relative_to(model_dir)}")

    if do_preview:
        for item in cfg.get("previews", []):
            item_entry = item.get("entry", entry)
            defines = item.get("defines", {})
            out_path = model_dir / item["output"]
            print(f"  > preview {item_entry} -> {item['output']} {defines or ''}")
            shape = build_part(model_dir, item_entry, defines)
            render_preview_png(
                shape,
                out_path,
                camera=item.get("camera"),
                projection=item.get("projection"),
                imgsize=item.get("imgsize", "900,700"),
            )


def render_openscad_model(
    openscad: str,
    model_dir: Path,
    cfg: dict[str, Any],
    *,
    do_export: bool,
    do_preview: bool,
    strict: bool,
) -> None:
    default_scad = model_dir / cfg["scad"]
    strict_args = list(STRICT_FLAGS) if strict else []

    if do_export:
        for item in cfg.get("stls", []):
            scad_path = model_dir / item.get("scad", cfg["scad"])
            out_path = model_dir / item["output"]
            out_path.parent.mkdir(parents=True, exist_ok=True)
            args: list[str] = [*strict_args, "--summary=all", "--summary-file=-"]
            for k, v in item.get("defines", {}).items():
                args.extend(["-D", format_define(k, v)])
            args.extend(["-o", str(out_path), str(scad_path)])
            run_openscad(openscad, args, parse_summary=True)

    if do_preview:
        for item in cfg.get("previews", []):
            scad_path = model_dir / item.get("scad", default_scad.name)
            out_path = model_dir / item["output"]
            out_path.parent.mkdir(parents=True, exist_ok=True)
            args = [
                *strict_args,
                "--autocenter",
                "--viewall",
                f"--imgsize={item.get('imgsize', '900,700')}",
            ]
            if item.get("camera"):
                args.append(f"--camera={item['camera']}")
            if item.get("projection"):
                args.append(f"--projection={item['projection']}")
            for k, v in item.get("defines", {}).items():
                args.extend(["-D", format_define(k, v)])
            args.extend(["-o", str(out_path), str(scad_path)])
            run_openscad(openscad, args)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render build123d / OpenSCAD models and PNG previews.")
    parser.add_argument("models", nargs="*", help="Model directory name(s) to render.")
    parser.add_argument("--all", action="store_true", help="Render all model directories.")
    parser.add_argument(
        "--formats",
        "-f",
        default=None,
        help="Comma-separated export formats for build123d: step, stl, 3mf (e.g. step,stl or step,3mf).",
    )
    parser.add_argument("--export-only", "--stl-only", dest="export_only", action="store_true", help="Only export CAD/mesh files.")
    parser.add_argument("--preview-only", action="store_true", help="Only render PNG previews.")
    parser.add_argument("--no-strict", action="store_true", help="Disable strict OpenSCAD warning/parameter checks.")
    parser.add_argument("--openscad", default=None, help="Explicit OpenSCAD CLI path (for legacy .scad models).")
    args = parser.parse_args()

    if not args.all and not args.models:
        parser.error("Specify one or more model directories, or pass --all.")
    if args.export_only and args.preview_only:
        parser.error("Cannot combine --export-only and --preview-only.")

    formats_override = (
        [f.strip().lower() for f in args.formats.split(",") if f.strip()]
        if args.formats
        else None
    )

    targets = discover_model_dirs() if args.all else [REPO_ROOT / m for m in args.models]
    do_export = not args.preview_only
    do_preview = not args.export_only

    openscad_path: str | None = None
    for target in targets:
        if not target.is_dir():
            print(f"Error: model directory not found: {target}", file=sys.stderr)
            return 1
        print(f"\n=== {target.name} ===")
        cfg = resolve_config(target)
        backend = cfg.get("backend", "openscad")
        if backend == "build123d":
            render_build123d_model(
                target,
                cfg,
                do_export=do_export,
                do_preview=do_preview,
                formats_override=formats_override,
            )
        else:
            if openscad_path is None:
                openscad_path = find_openscad(args.openscad)
                print(f"Using OpenSCAD: {openscad_path}")
            render_openscad_model(
                openscad_path,
                target,
                cfg,
                do_export=do_export,
                do_preview=do_preview,
                strict=not args.no_strict,
            )

    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
