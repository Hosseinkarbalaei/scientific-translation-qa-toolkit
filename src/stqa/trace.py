"""Offline raster-to-vector tracing for monochrome scientific line art.

This is a *geometrical* conversion, not semantic reconstruction. It follows the
foreground's boundary on the sampling grid and emits closed SVG paths, including
holes. Original labels are outlines, not editable text. Color, texture, weak
strokes and subpixel details may be lost. The original image remains authoritative.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image

Direction = tuple[int, int]
Point = tuple[int, int]
_DIRECTIONS: tuple[Direction, ...] = ((1, 0), (0, 1), (-1, 0), (0, -1))
_SVG = "http://www.w3.org/2000/svg"


def _otsu(gray: np.ndarray) -> int:
    """Maximize between-class variance; constant input uses mid-gray cutoff."""
    h = np.bincount(gray.ravel(), minlength=256).astype(float)
    if np.count_nonzero(h) < 2:
        return 127
    values = np.arange(256, dtype=float)
    left_n = np.cumsum(h)
    right_n = left_n[-1] - left_n
    left_sum = np.cumsum(h * values)
    score = np.zeros(256)
    valid = (left_n > 0) & (right_n > 0)
    numerator = (left_sum[-1] * left_n - left_sum * left_n[-1]) ** 2
    score[valid] = numerator[valid] / (left_n[valid] * right_n[valid])
    # Midpoint of tied thresholds avoids arbitrary bias for pure black/white.
    ties = np.flatnonzero(score == score.max())
    return int(round(float(ties[0] + ties[-1]) / 2))


def _read_mask(path: Path, threshold: Optional[int], invert: bool,
               max_pixels: int) -> tuple[np.ndarray, int]:
    with Image.open(path) as im:
        width, height = im.size
        if width <= 0 or height <= 0 or width * height > max_pixels:
            raise ValueError(f"image exceeds allowed pixel count ({max_pixels})")
        # Composite transparent pixels onto a white page before thresholding.
        rgba = im.convert("RGBA")
        white = Image.new("RGBA", rgba.size, "white")
        gray = np.asarray(Image.alpha_composite(white, rgba).convert("L"),
                          dtype=np.uint8)
    if invert:
        gray = 255 - gray
    t = _otsu(gray) if threshold is None else threshold
    return gray <= t, t


def _edges(mask: np.ndarray, max_edges: int) -> dict[Point, int]:
    """Clockwise foreground edges only; shared interior edges are excluded."""
    padded = np.pad(mask, 1, constant_values=False)
    neighbors = (
        padded[:-2, 1:-1], padded[1:-1, 2:],
        padded[2:, 1:-1], padded[1:-1, :-2],
    )
    offsets = ((0, 0), (1, 0), (1, 1), (0, 1))
    result: dict[Point, int] = {}
    count = 0
    for direction, (neighbor, (ox, oy)) in enumerate(zip(neighbors, offsets)):
        yy, xx = np.nonzero(mask & ~neighbor)
        count += len(xx)
        if count > max_edges:
            raise ValueError("image boundary too complex; reduce size or noise")
        for y, x in zip(yy, xx):
            point = (int(x) + ox, int(y) + oy)
            result[point] = result.get(point, 0) | (1 << direction)
    return result


def _loops(edges: dict[Point, int]) -> list[list[Point]]:
    """Consume oriented edges, selecting right turns at diagonal contacts.

    This makes diagonally touching foreground pixels separate components,
    avoiding self-crossing loops produced by an arbitrary edge order.
    """
    out: list[list[Point]] = []
    while edges:
        start = next(iter(edges))
        point = start
        bits = edges[point]
        direction = (bits & -bits).bit_length() - 1
        outline = [start]
        while True:
            bits = edges[point]
            remaining = bits & ~(1 << direction)
            if remaining:
                edges[point] = remaining
            else:
                del edges[point]
            dx, dy = _DIRECTIONS[direction]
            point = point[0] + dx, point[1] + dy
            if point == start:
                break
            outline.append(point)
            bits = edges.get(point, 0)
            if not bits:
                raise RuntimeError("unexpected open foreground boundary")
            options = ((direction + 1) % 4, direction,
                       (direction - 1) % 4, (direction + 2) % 4)
            direction = next(d for d in options if bits & (1 << d))
        if len(outline) >= 3:
            out.append(_collinear(outline))
    return out


def _collinear(points: list[Point]) -> list[Point]:
    """Remove straight-line intermediate vertices, preserving corner topology."""
    kept = []
    n = len(points)
    for i, b in enumerate(points):
        a, c = points[i - 1], points[(i + 1) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
            kept.append(b)
    return kept if len(kept) >= 3 else points


def _dist_sq(p: Point, a: Point, b: Point) -> float:
    vx, vy = b[0] - a[0], b[1] - a[1]
    den = vx * vx + vy * vy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * vx +
                           (p[1] - a[1]) * vy) / den)) if den else 0.0
    return (p[0] - a[0] - t * vx) ** 2 + (p[1] - a[1] - t * vy) ** 2


def _rdp(points: list[Point], tolerance: float) -> list[Point]:
    if len(points) <= 2:
        return points
    # Iterative RDP avoids recursion limits on long scientific plots.
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    t2 = tolerance * tolerance
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        largest = t2
        pivot = None
        for i in range(a + 1, b):
            dist = _dist_sq(points[i], points[a], points[b])
            if dist > largest:
                largest = dist
                pivot = i
        if pivot is not None:
            keep.add(pivot)
            stack.extend(((a, pivot), (pivot, b)))
    return [points[i] for i in sorted(keep)]


def _simplify_closed(points: list[Point], tolerance: float) -> list[Point]:
    if tolerance <= 0 or len(points) < 5:
        return points
    # Split a closed loop at a distant vertex, so RDP has nonzero line lengths.
    a = points[0]
    split = max(range(1, len(points)),
                key=lambda i: (points[i][0] - a[0]) ** 2 + (points[i][1] - a[1]) ** 2)
    left = _rdp(points[:split + 1], tolerance)
    right = _rdp(points[split:] + [a], tolerance)
    result = left[:-1] + right[:-1]
    return result if len(result) >= 3 else points


def assert_vector_svg(path: str | Path) -> dict:
    """Strictly validate this module's SVG subset; no external resources."""
    root = ET.parse(path).getroot()
    if root.tag != f"{{{_SVG}}}svg":
        raise ValueError("not an SVG root")
    allowed = {"svg", "path", "title", "desc"}
    attrs = {"svg": {"width", "height", "viewBox"},
             "path": {"d", "fill", "fill-rule"},
             "title": set(), "desc": set()}
    paths = 0
    for node in root.iter():
        tag = node.tag.removeprefix(f"{{{_SVG}}}")
        if tag not in allowed or any(a not in attrs[tag] for a in node.attrib):
            raise ValueError(f"non-vector or unexpected SVG content: {tag}")
        if tag == "path":
            if not node.get("d", "").startswith("M ") or node.get("fill") != "#000000":
                raise ValueError("unexpected path geometry")
            if node.get("fill-rule") != "evenodd":
                raise ValueError("missing hole-preserving even-odd fill rule")
            paths += 1
    return {"vector_only": True, "path_elements": paths}


def _verify(svg: Path, mask: np.ndarray, timeout: int = 60) -> dict:
    """Optional real render with Inkscape; compare to binary input, not original."""
    inkscape = shutil.which("inkscape")
    if not inkscape:
        return {"status": "unavailable", "reason": "Inkscape is not installed"}
    height, width = mask.shape
    try:
        with tempfile.TemporaryDirectory(prefix="stqa-trace-") as tmp:
            dest = Path(tmp) / "render.png"
            subprocess.run(
                [inkscape, str(svg.resolve()), "--export-type=png",
                 f"--export-filename={dest}", f"--export-width={width}",
                 f"--export-height={height}", "--export-background=#ffffff",
                 "--export-background-opacity=1"],
                check=True, timeout=timeout, capture_output=True,
            )
            with Image.open(dest) as im:
                actual = np.asarray(im.convert("L")) <= 127
            if actual.shape != mask.shape:
                return {"status": "failed", "reason": "unexpected renderer dimensions"}
            intersection = int(np.count_nonzero(actual & mask))
            union = int(np.count_nonzero(actual | mask))
            return {
                "status": "rendered",
                "renderer": "Inkscape",
                "foreground_iou": intersection / union if union else 1.0,
                "pixel_agreement": float(np.mean(actual == mask)),
                "comparison_target": "thresholded monochrome input, not unprocessed original",
            }
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        return {"status": "failed", "reason": str(exc)[:300]}


def trace_image(input_path: str | Path, output_path: str | Path, *,
                threshold: Optional[int] = None, invert: bool = False,
                simplify: float = 0.0, max_pixels: int = 12_000_000,
                max_edges: int = 2_000_000, verify: bool = False) -> dict:
    """Create SVG contour paths from foreground of a raster line-art file.

    * threshold: 0–255 dark pixels inclusive; None estimates Otsu's threshold.
    * invert: treat light pixels as foreground (e.g., black-page negatives).
    * simplify: optional geometric tolerance in source pixels. Zero preserves
      the pixel-grid contour; positive values can destroy fine features and
      should be verified against the reference mask.
    * verify: try real-size Inkscape render and report similarity. No guarantee.

    Returns geometry, validation, uncertainty and optional similarity metadata.
    Does not overwrite the input and does not embed raster or external links.
    """
    src, dst = Path(input_path), Path(output_path)
    if src.resolve() == dst.resolve():
        raise ValueError("input and output must be different")
    if dst.suffix.lower() != ".svg":
        raise ValueError("output path must end in .svg")
    if threshold is not None and (not isinstance(threshold, int) or
                                  isinstance(threshold, bool) or not 0 <= threshold <= 255):
        raise ValueError("threshold must be an integer from 0 to 255")
    if not isinstance(simplify, (int, float)) or not math.isfinite(simplify) or simplify < 0:
        raise ValueError("simplify must be finite and nonnegative")
    if max_pixels <= 0 or max_edges <= 0:
        raise ValueError("size limits must be positive")
    mask, selected_threshold = _read_mask(src, threshold, invert, max_pixels)
    height, width = mask.shape
    contours = _loops(_edges(mask, max_edges))
    raw_vertices = sum(len(points) for points in contours)
    if simplify:
        contours = [_simplify_closed(points, simplify) for points in contours]
    cmds = []
    for points in contours:
        first, *rest = points
        cmds.append(f"M {first[0]} {first[1]} " +
                    " ".join(f"L {x} {y}" for x, y in rest) + " Z")
    ET.register_namespace("", _SVG)
    root = ET.Element(f"{{{_SVG}}}svg", {
        "width": str(width), "height": str(height), "viewBox": f"0 0 {width} {height}",
    })
    ET.SubElement(root, f"{{{_SVG}}}title").text = "Traced monochrome contours"
    ET.SubElement(root, f"{{{_SVG}}}desc").text = (
        "Thresholded raster silhouette represented by geometric paths; "
        "not semantic reconstruction. Compare with source before scientific use."
    )
    if cmds:
        ET.SubElement(root, f"{{{_SVG}}}path", {
            "d": " ".join(cmds), "fill": "#000000", "fill-rule": "evenodd",
        })
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=dst.parent, suffix=".svg", delete=False) as tmp:
            tmp_path = Path(tmp.name)
            ET.ElementTree(root).write(tmp, encoding="utf-8", xml_declaration=True)
        validation = assert_vector_svg(tmp_path)
        tmp_path.replace(dst)
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink()
    foreground = int(mask.sum())
    result = {
        "width": width, "height": height, "threshold": selected_threshold,
        "threshold_method": "otsu" if threshold is None else "manual",
        "invert": invert, "simplify_px": float(simplify),
        "foreground_pixels": foreground, "contours": len(contours),
        "vertices_before_simplify": raw_vertices,
        "vertices": sum(len(points) for points in contours),
        "vector_validation": validation,
        "warnings": [
            "Geometric monochrome trace only; no semantic symbols, editable text, or circuit connectivity.",
            "Thresholding may lose color, faint details, or subpixel information. Retain and compare the original.",
        ],
    }
    if not foreground or foreground == mask.size:
        result["warnings"].append("Entire input became blank or solid; inspect threshold and polarity.")
    if simplify:
        result["warnings"].append("Contour simplification can alter small gaps and holes; verify visually.")
    result["similarity"] = _verify(dst, mask) if verify else {"status": "not_requested"}
    return result
