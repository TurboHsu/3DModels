#!/usr/bin/env python3
"""Interactive browser 3D previewer powered by yacv-server.

Automatically discovers all build123d models in the repository via render.json
(no manual registration needed).

Usage:
  uv run preview                              # Interactive model picker
  uv run preview --list                       # List discovered models & parts
  uv run preview <model>                      # Preview default/assembly view
  uv run preview <model> --part <name>        # Preview a specific part
  uv run preview <model> --all-parts          # Show all parts in the viewer tree
  uv run preview <model> -D wall_th=4.5       # Override model parameters
  uv run preview <model> --watch              # Auto-reload on .py file save
"""

from __future__ import annotations

import argparse
import os
import sys
import time
import webbrowser
from pathlib import Path
from typing import Any

from scripts.cad_common import (
    REPO_ROOT,
    build_part,
    check_shape_geometry,
    discover_model_dirs,
    load_render_config,
    parse_define_override,
)


def _list_available_parts(cfg: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Extract unique (label, defines) entries from render.json parts & previews."""
    seen: set[str] = set()
    items: list[tuple[str, dict[str, Any]]] = []
    for p in cfg.get("parts", []):
        label = p["name"]
        if label not in seen:
            seen.add(label)
            items.append((label, dict(p.get("defines", {}))))
    for pv in cfg.get("previews", []):
        defines = dict(pv.get("defines", {}))
        part_name = str(defines.get("part", ""))
        if part_name and part_name not in seen:
            seen.add(part_name)
            items.append((part_name, defines))
    return items


def _pick_default_defines(cfg: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Prefer assembly view if declared in previews, otherwise first part."""
    for pv in cfg.get("previews", []):
        defines = dict(pv.get("defines", {}))
        if defines.get("part") == "assembly":
            return "assembly", defines
    parts = cfg.get("parts", [])
    if parts:
        return parts[0]["name"], dict(parts[0].get("defines", {}))
    return "default", {}


def _interactive_choose(models: list[Path]) -> tuple[Path, str | None]:
    if not models:
        print("No build123d models found in repository.", file=sys.stderr)
        sys.exit(1)

    print("\nAvailable build123d models:")
    for idx, m in enumerate(models, 1):
        cfg = load_render_config(m)
        part_names = [name for name, _ in _list_available_parts(cfg)]
        print(f"  [{idx}] {m.name:<26} parts: {', '.join(part_names)}")

    raw = input("\nSelect model (number or name): ").strip()
    if not raw:
        sys.exit(0)
    if raw.isdigit():
        idx = int(raw)
        if 1 <= idx <= len(models):
            chosen = models[idx - 1]
        else:
            print(f"Invalid index: {raw}", file=sys.stderr)
            sys.exit(1)
    else:
        chosen = REPO_ROOT / raw
        if not chosen.is_dir():
            print(f"Model not found: {raw}", file=sys.stderr)
            sys.exit(1)

    cfg = load_render_config(chosen)
    available = _list_available_parts(cfg)
    if len(available) > 1:
        default_label, _ = _pick_default_defines(cfg)
        print(f"\nParts for {chosen.name} (Enter = {default_label}, 'all' = all parts):")
        for idx, (label, _) in enumerate(available, 1):
            print(f"  [{idx}] {label}")
        part_raw = input("Select part: ").strip()
        if not part_raw:
            return chosen, None
        if part_raw.lower() == "all":
            return chosen, "__ALL__"
        if part_raw.isdigit() and 1 <= int(part_raw) <= len(available):
            return chosen, available[int(part_raw) - 1][0]
        return chosen, part_raw

    return chosen, None


def _build_and_show(
    yacv_mod: Any,
    model_dir: Path,
    cfg: dict[str, Any],
    *,
    part_selector: str | None,
    all_parts: bool,
    overrides: dict[str, Any],
) -> None:
    entry = cfg.get("entry", f"{model_dir.name}.py")
    objs: list[Any] = []
    names: list[str] = []

    if all_parts:
        for item in cfg.get("parts", []):
            name = item["name"]
            defines = {**item.get("defines", {}), **overrides}
            shape = build_part(model_dir, item.get("entry", entry), defines)
            m = check_shape_geometry(shape)
            print(f"  [loaded] {name}: size={m['size']} vol={m['volume']}mm^3 Z_min={m['z_min']:.3f}")
            objs.append(shape)
            names.append(name)
    else:
        if part_selector:
            # Match named part/preview in render.json if present, else pass directly as part=...
            matched_defines: dict[str, Any] | None = None
            for label, defs in _list_available_parts(cfg):
                if label == part_selector:
                    matched_defines = defs
                    break
            defines = dict(matched_defines) if matched_defines is not None else {"part": part_selector}
            defines.update(overrides)
            label = part_selector
        else:
            label, base_defs = _pick_default_defines(cfg)
            defines = {**base_defs, **overrides}

        shape = build_part(model_dir, entry, defines)
        m = check_shape_geometry(shape)
        print(f"  [loaded] {model_dir.name}/{label}: size={m['size']} vol={m['volume']}mm^3 Z_min={m['z_min']:.3f}")
        objs.append(shape)
        names.append(f"{model_dir.name}:{label}")

    yacv_mod.show(*objs, names=names, auto_clear=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Interactive browser 3D preview via yacv-server.")
    parser.add_argument("model", nargs="?", help="Model directory name (omit for interactive picker).")
    parser.add_argument("--list", "-l", action="store_true", help="List all discovered build123d models and exit.")
    parser.add_argument("--part", "-p", default=None, help="Specific part or preview variant name to show.")
    parser.add_argument("--all-parts", action="store_true", help="Load all parts from render.json into the viewer tree.")
    parser.add_argument("-D", "--define", action="append", default=[], help="Override parameter (e.g. -D wall_th=4.5).")
    parser.add_argument("--watch", "-w", action="store_true", help="Watch model .py file and hot-reload on save.")
    parser.add_argument("--host", default="localhost", help="Server host (default: localhost).")
    parser.add_argument("--port", type=int, default=32323, help="Server port (default: 32323).")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the web browser.")
    args = parser.parse_args()

    models = discover_model_dirs(backend="build123d")

    if args.list:
        if not models:
            print("No build123d models found yet.")
            return 0
        for m in models:
            cfg = load_render_config(m)
            part_names = [name for name, _ in _list_available_parts(cfg)]
            print(f"- {m.name}: {', '.join(part_names)}")
        return 0

    all_parts = args.all_parts
    part_selector = args.part

    if args.model:
        model_dir = REPO_ROOT / args.model
        if not model_dir.is_dir():
            print(f"Error: model directory not found: {model_dir}", file=sys.stderr)
            return 1
    else:
        model_dir, picked_part = _interactive_choose(models)
        if picked_part == "__ALL__":
            all_parts = True
        elif picked_part is not None:
            part_selector = picked_part

    cfg = load_render_config(model_dir)
    if cfg.get("backend") != "build123d":
        print(f"Error: {model_dir.name} is not a build123d model (backend={cfg.get('backend', 'openscad')}).", file=sys.stderr)
        return 1

    overrides: dict[str, Any] = {}
    for raw_def in args.define:
        k, v = parse_define_override(raw_def)
        overrides[k] = v

    os.environ["YACV_HOST"] = args.host
    os.environ["YACV_PORT"] = str(args.port)
    os.environ.setdefault("YACV_GRACEFUL_SECS_CONNECT", "0")

    import yacv_server

    url = f"http://{args.host}:{args.port}"
    print(f"\nStarting yacv-server at {url}")
    _build_and_show(
        yacv_server,
        model_dir,
        cfg,
        part_selector=part_selector,
        all_parts=all_parts,
        overrides=overrides,
    )

    if not args.no_browser:
        webbrowser.open(url)

    entry_path = model_dir / cfg.get("entry", f"{model_dir.name}.py")
    last_mtime = entry_path.stat().st_mtime if entry_path.is_file() else 0.0

    if args.watch:
        print(f"Watching {entry_path.relative_to(REPO_ROOT)} for changes... (Ctrl+C to stop)")
    else:
        print("Preview server running. Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(0.5)
            if args.watch and entry_path.is_file():
                mtime = entry_path.stat().st_mtime
                if mtime != last_mtime:
                    last_mtime = mtime
                    print(f"\n[reload] Detected change in {entry_path.name}, rebuilding...")
                    try:
                        cfg = load_render_config(model_dir)
                        _build_and_show(
                            yacv_server,
                            model_dir,
                            cfg,
                            part_selector=part_selector,
                            all_parts=all_parts,
                            overrides=overrides,
                        )
                    except Exception as exc:
                        print(f"  [error] Rebuild failed: {exc}", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nStopping preview server...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
