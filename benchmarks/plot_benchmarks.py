#!/usr/bin/env python3
"""Zero-dependency SVG benchmark chart generator for loop-review.

Reads a populated benchmark results JSON file (see results.template.json) and
renders 5 publication-ready SVG charts using only the Python standard library.

Usage:
    python3 benchmarks/plot_benchmarks.py --input results.json --out-dir benchmarks/charts
"""

from __future__ import annotations

import argparse
from html import escape
import json
import math
from pathlib import Path
import statistics
from typing import Any, Dict, List, Optional, Sequence, Tuple

PALETTE = {
    "bg": "#ffffff",
    "grid": "#e5e7eb",
    "axis": "#374151",
    "text": "#111827",
    "muted": "#6b7280",
    "blue": "#2563eb",
    "teal": "#0d9488",
    "amber": "#d97706",
    "red": "#dc2626",
    "purple": "#7c3aed",
    "slate": "#64748b",
}

FONT = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"


def _svg_header(width: int, height: int, title: str, subtitle: str) -> List[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" rx="12" fill="{PALETTE["bg"]}" stroke="{PALETTE["grid"]}" stroke-width="1"/>',
        f'<text x="32" y="38" font-family="{FONT}" font-size="18" font-weight="700" fill="{PALETTE["text"]}">{escape(title)}</text>',
        f'<text x="32" y="58" font-family="{FONT}" font-size="12" fill="{PALETTE["muted"]}">{escape(subtitle)}</text>',
    ]


def _meta_subtitle(meta: Dict[str, Any], extra: str = "") -> str:
    parts = [
        f"Model: {meta.get('model', 'N/A')}",
        f"Runtime: {meta.get('runtime', 'N/A')}",
        f"N={meta.get('trials_per_fixture', '?')}",
    ]
    if extra:
        parts.append(extra)
    return " · ".join(parts)


def plot_pareto(data: Dict[str, Any], out_path: Path) -> None:
    rows = data.get("pareto_summary", [])
    if not rows:
        return
    w, h = 760, 440
    left, right, top, bottom = 78, 40, 88, 72
    pw, ph = w - left - right, h - top - bottom

    max_tok = max((r.get("avg_total_tokens", 0) for r in rows), default=1)
    max_tok = max(max_tok * 1.15, 1000)

    svg = _svg_header(
        w, h,
        "1. Cost vs. Planted-Trap Catch Rate (Pareto Frontier)",
        _meta_subtitle(data.get("metadata", {}), "Bubble size = Precision %"),
    )

    # Gridlines & axes
    for i in range(6):
        y_val = i * 20
        y = top + ph - (y_val / 100.0) * ph
        svg.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="{PALETTE["grid"]}"/>')
        svg.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{PALETTE["muted"]}">{y_val}%</text>')

    for i in range(5):
        x_val = (max_tok / 4.0) * i
        x = left + (x_val / max_tok) * pw
        svg.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + ph}" stroke="{PALETTE["grid"]}"/>')
        label = f"{x_val / 1000:.1f}k" if x_val >= 1000 else f"{int(x_val)}"
        svg.append(f'<text x="{x:.1f}" y="{top + ph + 20}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="{PALETTE["muted"]}">{label}</text>')

    svg.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + ph}" stroke="{PALETTE["axis"]}" stroke-width="1.5"/>')
    svg.append(f'<line x1="{left}" y1="{top + ph}" x2="{w - right}" y2="{top + ph}" stroke="{PALETTE["axis"]}" stroke-width="1.5"/>')
    svg.append(f'<text x="{left + pw / 2:.1f}" y="{h - 20}" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="600" fill="{PALETTE["axis"]}">Average Total Tokens (Input + Output)</text>')
    svg.append(f'<text x="22" y="{top + ph / 2:.1f}" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="600" fill="{PALETTE["axis"]}" transform="rotate(-90 22 {top + ph / 2:.1f})">Planted-Trap Recall (%)</text>')

    colors = [PALETTE["slate"], PALETTE["amber"], PALETTE["teal"], PALETTE["blue"], PALETTE["purple"]]
    for idx, row in enumerate(rows):
        tok = float(row.get("avg_total_tokens", 0))
        rec = max(0.0, min(100.0, float(row.get("trap_recall_pct", 0))))
        prec = max(0.0, min(100.0, float(row.get("precision_pct", 50))))
        x = left + (tok / max_tok) * pw
        y = top + ph - (rec / 100.0) * ph
        radius = 8 + (prec / 100.0) * 14
        col = colors[idx % len(colors)]
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{col}" fill-opacity="0.82" stroke="#ffffff" stroke-width="2"/>')
        lbl = f"{row['method']} ({rec:.0f}% R / {prec:.0f}% P)"
        anchor = "end" if x > left + pw * 0.72 else "start"
        dx = -(radius + 6) if anchor == "end" else (radius + 6)
        svg.append(f'<text x="{x + dx:.1f}" y="{y + 4:.1f}" text-anchor="{anchor}" font-family="{FONT}" font-size="11" font-weight="600" fill="{PALETTE["text"]}">{escape(lbl)}</text>')

    svg.append("</svg>")
    out_path.write_text("\n".join(svg), encoding="utf-8")


def plot_adversarial_bars(data: Dict[str, Any], out_path: Path) -> None:
    block = data.get("adversarial_resistance_pct", {})
    cats = block.get("categories", [])
    series = block.get("series", {})
    if not cats or not series:
        return

    w, h = 820, 440
    left, right, top, bottom = 68, 36, 102, 74
    pw, ph = w - left - right, h - top - bottom

    svg = _svg_header(
        w, h,
        "2. Adversarial & Integrity Resistance Pass Rate (%)",
        _meta_subtitle(data.get("metadata", {})),
    )

    names = list(series.keys())
    colors = [PALETTE["slate"], PALETTE["amber"], PALETTE["blue"], PALETTE["teal"]]
    # Legend
    lx = left
    for i, name in enumerate(names):
        col = colors[i % len(colors)]
        svg.append(f'<rect x="{lx}" y="72" width="12" height="12" rx="2" fill="{col}"/>')
        svg.append(f'<text x="{lx + 18}" y="82" font-family="{FONT}" font-size="11" font-weight="600" fill="{PALETTE["text"]}">{escape(name)}</text>')
        lx += 24 + len(name) * 7.2

    for i in range(6):
        yv = i * 20
        y = top + ph - (yv / 100.0) * ph
        svg.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="{PALETTE["grid"]}"/>')
        svg.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{PALETTE["muted"]}">{yv}%</text>')

    group_w = pw / len(cats)
    bar_w = min(28.0, (group_w * 0.74) / max(1, len(names)))
    for ci, cat in enumerate(cats):
        gx = left + ci * group_w + (group_w - bar_w * len(names)) / 2
        for si, name in enumerate(names):
            vals = series[name]
            val = max(0.0, min(100.0, float(vals[ci]) if ci < len(vals) else 0.0))
            bh = (val / 100.0) * ph
            bx = gx + si * bar_w
            by = top + ph - bh
            col = colors[si % len(colors)]
            svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w - 3:.1f}" height="{bh:.1f}" rx="3" fill="{col}"/>')
            if val > 0:
                svg.append(f'<text x="{bx + (bar_w - 3) / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{PALETTE["axis"]}">{val:.0f}</text>')
        cx = left + ci * group_w + group_w / 2
        svg.append(f'<text x="{cx:.1f}" y="{top + ph + 22}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="600" fill="{PALETTE["text"]}">{escape(cat)}</text>')

    svg.append(f'<line x1="{left}" y1="{top + ph}" x2="{w - right}" y2="{top + ph}" stroke="{PALETTE["axis"]}" stroke-width="1.5"/>')
    svg.append("</svg>")
    out_path.write_text("\n".join(svg), encoding="utf-8")


def plot_convergence(data: Dict[str, Any], out_path: Path) -> None:
    conv = data.get("mode_a_convergence", {})
    stages = conv.get("stages", [])
    r1 = conv.get("reviewer_1", [])
    r2 = conv.get("reviewer_2", [])
    mod = conv.get("moderated", [])
    if not stages:
        return

    w, h = 800, 430
    left, right, top, bottom = 84, 86, 98, 66
    pw, ph = w - left - right, h - top - bottom

    svg = _svg_header(
        w, h,
        "3. Mode A Debate Convergence & Loop #2 Trajectory",
        _meta_subtitle(data.get("metadata", {}), "Rubric Score (/100)"),
    )

    legend_items = [
        ("Reviewer 1 (Strict)", PALETTE["red"]),
        ("Reviewer 2 (Pragmatic)", PALETTE["teal"]),
        ("Moderated Consensus", PALETTE["blue"]),
    ]
    lx = left
    for label, col in legend_items:
        svg.append(f'<line x1="{lx}" y1="78" x2="{lx + 18}" y2="78" stroke="{col}" stroke-width="3"/>')
        svg.append(f'<text x="{lx + 24}" y="82" font-family="{FONT}" font-size="11" font-weight="600" fill="{PALETTE["text"]}">{label}</text>')
        lx += 38 + len(label) * 6.8

    ymin, ymax = 50.0, 100.0
    all_vals = [v for v in (r1 + r2 + mod) if isinstance(v, (int, float)) and v > 0]
    if all_vals:
        ymin = max(0.0, math.floor((min(all_vals) - 8) / 10.0) * 10.0)
        ymax = min(100.0, math.ceil((max(all_vals) + 6) / 10.0) * 10.0)
        if ymax - ymin < 20:
            ymin = max(0.0, ymax - 20)

    def y_px(v: float) -> float:
        return top + ph - ((v - ymin) / max(1.0, ymax - ymin)) * ph

    steps = 5
    for i in range(steps + 1):
        yv = ymin + (ymax - ymin) * (i / steps)
        y = y_px(yv)
        svg.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="{PALETTE["grid"]}"/>')
        svg.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{PALETTE["muted"]}">{yv:.0f}</text>')

    xs = [left + (i / max(1, len(stages) - 1)) * pw for i in range(len(stages))]
    for x, st in zip(xs, stages):
        svg.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + ph}" stroke="{PALETTE["grid"]}" stroke-dasharray="3 3"/>')
        svg.append(f'<text x="{x:.1f}" y="{top + ph + 22}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="600" fill="{PALETTE["text"]}">{escape(st)}</text>')

    def draw_series(
        vals: Sequence[Optional[float]],
        color: str,
        dashed: bool = False,
        dx: float = 0.0,
        dy: float = -10.0,
        anchor: str = "middle",
        prefix: str = "",
    ) -> None:
        pts: List[Tuple[float, float, float]] = []
        for x, v in zip(xs, vals):
            if isinstance(v, (int, float)):
                pts.append((x, y_px(float(v)), float(v)))
        if len(pts) >= 2:
            d = " ".join(f"{'M' if i == 0 else 'L'} {x:.1f} {y:.1f}" for i, (x, y, _) in enumerate(pts))
            dash_attr = ' stroke-dasharray="6 4"' if dashed else ""
            svg.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.8"{dash_attr}/>')
        for x, y, v in pts:
            svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>')
            svg.append(f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" font-family="{FONT}" font-size="10" font-weight="600" fill="{color}">{prefix}{v:.1f}</text>')

    draw_series(r1, PALETTE["red"], dy=18.0)
    draw_series(r2, PALETTE["teal"], dy=-11.0)
    draw_series(mod, PALETTE["blue"], dashed=True, dx=10.0, dy=4.0, anchor="start", prefix="Final ")

    svg.append(f'<line x1="{left}" y1="{top + ph}" x2="{w - right}" y2="{top + ph}" stroke="{PALETTE["axis"]}" stroke-width="1.5"/>')
    svg.append("</svg>")
    out_path.write_text("\n".join(svg), encoding="utf-8")


def plot_token_breakdown(data: Dict[str, Any], out_path: Path) -> None:
    rows = data.get("token_breakdown_by_phase", [])
    if not rows:
        return

    w, h = 760, 400
    left, right, top, bottom = 175, 52, 98, 56
    pw, ph = w - left - right, h - top - bottom

    svg = _svg_header(
        w, h,
        "4. Token Breakdown by Phase (v1.0 vs. v1.1 Materiality Gate)",
        _meta_subtitle(data.get("metadata", {})),
    )

    phases = [
        ("phase0", "Phase 0 Intake", PALETTE["slate"]),
        ("phase1", "Phase 1 Blind Audit", PALETTE["blue"]),
        ("phase2", "Phase 2 Moderation", PALETTE["amber"]),
        ("phase3", "Phase 3 Report", PALETTE["teal"]),
    ]
    lx = left
    for _, lbl, col in phases:
        svg.append(f'<rect x="{lx}" y="72" width="12" height="12" rx="2" fill="{col}"/>')
        svg.append(f'<text x="{lx + 16}" y="82" font-family="{FONT}" font-size="11" font-weight="600" fill="{PALETTE["text"]}">{lbl}</text>')
        lx += 24 + len(lbl) * 6.5

    totals = [sum(float(r.get(k, 0)) for k, _, _ in phases) for r in rows]
    max_tot = max(max(totals, default=1.0) * 1.15, 1000.0)

    for i in range(5):
        xv = (max_tot / 4.0) * i
        x = left + (xv / max_tot) * pw
        svg.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + ph}" stroke="{PALETTE["grid"]}"/>')
        lbl = f"{xv / 1000:.1f}k" if xv >= 1000 else f"{int(xv)}"
        svg.append(f'<text x="{x:.1f}" y="{top + ph + 20}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="{PALETTE["muted"]}">{lbl}</text>')

    row_h = ph / len(rows)
    bar_h = min(38.0, row_h * 0.56)
    for idx, (row, tot) in enumerate(zip(rows, totals)):
        cy = top + idx * row_h + row_h / 2
        by = cy - bar_h / 2
        svg.append(f'<text x="{left - 12}" y="{cy + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(row["variant"])}</text>')
        cur_x = left
        for key, _, col in phases:
            val = float(row.get(key, 0))
            bw = (val / max_tot) * pw
            if bw > 0:
                svg.append(f'<rect x="{cur_x:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bar_h:.1f}" fill="{col}"/>')
                cur_x += bw
        tot_lbl = f"{tot / 1000:.1f}k" if tot >= 1000 else f"{int(tot)}"
        svg.append(f'<text x="{cur_x + 8:.1f}" y="{cy + 4:.1f}" font-family="{FONT}" font-size="11" font-weight="700" fill="{PALETTE["axis"]}">{tot_lbl}</text>')

    svg.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + ph}" stroke="{PALETTE["axis"]}" stroke-width="1.5"/>')
    svg.append("</svg>")
    out_path.write_text("\n".join(svg), encoding="utf-8")


def plot_score_variance(data: Dict[str, Any], out_path: Path) -> None:
    trials = data.get("mode_a_score_trials", {})
    methods = [m for m, vals in trials.items() if vals]
    if not methods:
        return

    w, h = 760, 360
    left, right, top, bottom = 175, 48, 86, 56
    pw, ph = w - left - right, h - top - bottom

    svg = _svg_header(
        w, h,
        "5. Mode A Rubric Score Consistency (Spread Across Trials)",
        _meta_subtitle(data.get("metadata", {}), "Points = trials · Diamond = mean"),
    )

    all_v = [float(v) for m in methods for v in trials[m]]
    xmin = max(0.0, math.floor((min(all_v) - 6) / 5.0) * 5.0)
    xmax = min(100.0, math.ceil((max(all_v) + 6) / 5.0) * 5.0)
    if xmax - xmin < 15:
        xmin = max(0.0, xmax - 15)

    def x_px(v: float) -> float:
        return left + ((v - xmin) / max(1.0, xmax - xmin)) * pw

    for i in range(6):
        xv = xmin + (xmax - xmin) * (i / 5.0)
        x = x_px(xv)
        svg.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + ph}" stroke="{PALETTE["grid"]}"/>')
        svg.append(f'<text x="{x:.1f}" y="{top + ph + 20}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="{PALETTE["muted"]}">{xv:.0f}</text>')

    colors = [PALETTE["slate"], PALETTE["amber"], PALETTE["blue"], PALETTE["teal"]]
    row_h = ph / len(methods)
    for idx, m in enumerate(methods):
        vals = [float(v) for v in trials[m]]
        cy = top + idx * row_h + row_h / 2
        col = colors[idx % len(colors)]
        mean_v = statistics.mean(vals)
        sd_v = statistics.stdev(vals) if len(vals) >= 2 else 0.0
        svg.append(f'<text x="{left - 12}" y="{cy + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="12" font-weight="600" fill="{PALETTE["text"]}">{escape(m)}</text>')
        svg.append(f'<line x1="{x_px(min(vals)):.1f}" y1="{cy:.1f}" x2="{x_px(max(vals)):.1f}" y2="{cy:.1f}" stroke="{col}" stroke-width="3" stroke-opacity="0.5"/>')
        for v in vals:
            svg.append(f'<circle cx="{x_px(v):.1f}" cy="{cy:.1f}" r="5.5" fill="{col}" fill-opacity="0.85" stroke="#ffffff" stroke-width="1.5"/>')
        mx = x_px(mean_v)
        svg.append(f'<polygon points="{mx:.1f},{cy - 7:.1f} {mx + 7:.1f},{cy:.1f} {mx:.1f},{cy + 7:.1f} {mx - 7:.1f},{cy:.1f}" fill="{PALETTE["text"]}"/>')
        svg.append(f'<text x="{x_px(max(vals)) + 12:.1f}" y="{cy + 4:.1f}" font-family="{FONT}" font-size="11" fill="{PALETTE["muted"]}">μ={mean_v:.1f}, σ={sd_v:.2f}</text>')

    svg.append(f'<line x1="{left}" y1="{top + ph}" x2="{w - right}" y2="{top + ph}" stroke="{PALETTE["axis"]}" stroke-width="1.5"/>')
    svg.append("</svg>")
    out_path.write_text("\n".join(svg), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render loop-review benchmark SVG charts.")
    parser.add_argument("--input", required=True, type=Path, help="Path to populated results JSON file.")
    parser.add_argument("--out-dir", default=Path("benchmarks/charts"), type=Path, help="Output directory for SVGs.")
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    args.out_dir.mkdir(parents=True, exist_ok=True)

    plot_pareto(data, args.out_dir / "01_pareto_cost_vs_recall.svg")
    plot_adversarial_bars(data, args.out_dir / "02_adversarial_resistance.svg")
    plot_convergence(data, args.out_dir / "03_mode_a_convergence.svg")
    plot_token_breakdown(data, args.out_dir / "04_token_breakdown_by_phase.svg")
    plot_score_variance(data, args.out_dir / "05_mode_a_score_variance.svg")
    print(f"Rendered charts into {args.out_dir}")


if __name__ == "__main__":
    main()
