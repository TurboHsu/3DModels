"""Shared helpers for discovering, loading, exporting, and rendering build123d models."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent


def discover_model_dirs(backend: str | None = None) -> list[Path]:
    """Discover model directories containing render.json or *.py / *.scad."""
    models: list[Path] = []
    for entry in sorted(REPO_ROOT.iterdir()):
        if not entry.is_dir() or entry.name.startswith((".", "_")) or entry.name == "scripts":
            continue
        manifest = entry / "render.json"
        if manifest.is_file():
            cfg = json.loads(manifest.read_text(encoding="utf-8"))
            cfg_backend = cfg.get("backend", "openscad")
            if backend is None or cfg_backend == backend:
                models.append(entry)
        elif backend in (None, "openscad") and list(entry.glob("*.scad")):
            models.append(entry)
    return models


def load_render_config(model_dir: Path) -> dict[str, Any]:
    manifest = model_dir / "render.json"
    if manifest.is_file():
        return json.loads(manifest.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"render.json not found in {model_dir}")


def load_model_module(py_path: Path):
    """Dynamically load (or reload) a build123d model module from its file path."""
    mod_name = f"_cad_model_{py_path.parent.name}_{py_path.stem}"
    if mod_name in sys.modules:
        del sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, py_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {py_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


def build_part(model_dir: Path, entry: str, defines: dict[str, Any] | None = None):
    """Invoke module.build(**defines) and return a build123d Shape."""
    py_path = model_dir / entry
    mod = load_model_module(py_path)
    kwargs = dict(defines or {})
    part = kwargs.pop("part", None)
    if part is not None:
        return mod.build(part=part, **kwargs)
    return mod.build(**kwargs)


def parse_define_override(raw: str) -> tuple[str, Any]:
    """Parse CLI -D key=value into typed Python values."""
    if "=" not in raw:
        raise ValueError(f"Invalid define '{raw}', expected key=value")
    key, val = raw.split("=", 1)
    key = key.strip()
    val = val.strip()
    if val.lower() == "true":
        return key, True
    if val.lower() == "false":
        return key, False
    try:
        if "." in val or "e" in val.lower():
            return key, float(val)
        return key, int(val)
    except ValueError:
        return key, val.strip('"').strip("'")


def export_shape(
    shape: Any,
    model_dir: Path,
    stem: str,
    formats: list[str],
    *,
    stl_tolerance: float = 0.01,
    stl_angular_tolerance: float = 0.1,
) -> list[Path]:
    """Export a build123d shape to requested formats (step, stl, 3mf)."""
    from build123d import Mesher, export_step, export_stl

    written: list[Path] = []
    for fmt in formats:
        fmt_l = fmt.lower().strip()
        if fmt_l in ("step", "stp"):
            out = model_dir / "step" / f"{stem}.step"
            out.parent.mkdir(parents=True, exist_ok=True)
            export_step(shape, str(out))
            written.append(out)
        elif fmt_l == "stl":
            out = model_dir / "stl" / f"{stem}.stl"
            out.parent.mkdir(parents=True, exist_ok=True)
            export_stl(
                shape,
                str(out),
                tolerance=stl_tolerance,
                angular_tolerance=stl_angular_tolerance,
            )
            written.append(out)
        elif fmt_l == "3mf":
            out = model_dir / "3mf" / f"{stem}.3mf"
            out.parent.mkdir(parents=True, exist_ok=True)
            mesher = Mesher()
            mesher.add_shape(shape)
            mesher.write(str(out))
            written.append(out)
        else:
            raise ValueError(f"Unsupported export format: {fmt}")
    return written


def check_shape_geometry(shape: Any) -> dict[str, Any]:
    """Return B-Rep geometry metrics (bbox, size, Z_min, volume, solids, valid)."""
    bb = shape.bounding_box()
    solids = list(shape.solids()) if hasattr(shape, "solids") else []
    is_valid = bool(shape.is_valid) if hasattr(shape, "is_valid") else True
    vol = float(shape.volume) if hasattr(shape, "volume") else 0.0
    size = [round(bb.max.X - bb.min.X, 2), round(bb.max.Y - bb.min.Y, 2), round(bb.max.Z - bb.min.Z, 2)]
    return {
        "valid": is_valid,
        "solids": len(solids),
        "volume": round(vol, 2),
        "size": size,
        "z_min": round(bb.min.Z, 3),
        "min": [round(bb.min.X, 3), round(bb.min.Y, 3), round(bb.min.Z, 3)],
        "max": [round(bb.max.X, 3), round(bb.max.Y, 3), round(bb.max.Z, 3)],
    }


def _collect_colored_leaves(shape: Any, default_color: tuple[float, float, float, float] = (0.85, 0.78, 0.45, 1.0)):
    """Flatten a Compound/Part into (shape, rgba) pairs preserving per-child colors."""
    from build123d import Compound

    col = default_color
    if getattr(shape, "color", None) is not None:
        c = shape.color
        try:
            rgba = tuple(c)
            if len(rgba) == 3:
                col = (float(rgba[0]), float(rgba[1]), float(rgba[2]), 1.0)
            elif len(rgba) >= 4:
                col = (float(rgba[0]), float(rgba[1]), float(rgba[2]), float(rgba[3]))
        except TypeError:
            pass

    if isinstance(shape, Compound) and getattr(shape, "children", None):
        leaves = []
        for child in shape.children:
            leaves.extend(_collect_colored_leaves(child, default_color=col))
        if leaves:
            return leaves
    return [(shape, col)]


def render_preview_png(
    shape: Any,
    out_path: Path,
    *,
    camera: str | None = None,
    projection: str | None = None,
    imgsize: str = "900,700",
) -> None:
    """Render an off-screen PNG preview using PyVista with OpenSCAD-compatible camera spec."""
    import pyvista as pv
    from build123d import export_stl

    out_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = (int(x.strip()) for x in imgsize.split(","))

    plotter = pv.Plotter(off_screen=True, window_size=(w, h))
    plotter.set_background("#f7f7f2")

    leaves = _collect_colored_leaves(shape)
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, (leaf, rgba) in enumerate(leaves):
            stl_tmp = Path(tmpdir) / f"leaf_{idx}.stl"
            export_stl(leaf, str(stl_tmp), tolerance=0.05, angular_tolerance=0.15)
            mesh = pv.read(str(stl_tmp))
            plotter.add_mesh(
                mesh,
                color=rgba[:3],
                opacity=rgba[3],
                smooth_shading=False,
                specular=0.25,
                diffuse=0.8,
                ambient=0.25,
                show_edges=False,
            )

    if projection == "ortho":
        plotter.enable_parallel_projection()

    if camera:
        vals = [float(x.strip()) for x in camera.split(",")]
        if len(vals) == 6:
            eye = (vals[0], vals[1], vals[2])
            center = (vals[3], vals[4], vals[5])
            dx, dy, dz = eye[0] - center[0], eye[1] - center[1], eye[2] - center[2]
            # Avoid gimbal lock when looking straight down Z
            up = (0.0, 1.0, 0.0) if (abs(dx) < 1e-3 and abs(dy) < 1e-3) else (0.0, 0.0, 1.0)
            plotter.camera_position = [eye, center, up]
            plotter.reset_camera()
            plotter.camera.zoom(0.92)
        else:
            plotter.view_isometric()
    else:
        plotter.view_isometric()

    plotter.show_axes()
    plotter.screenshot(str(out_path))
    plotter.close()
