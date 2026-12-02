"""Generate SVG banners, matplotlib charts, social preview PNG, and static HTML dashboard."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TPL_DIR = ROOT / "tools" / "templates"
DOCS_DIR = ROOT / "docs"
DOCS_ASSETS = DOCS_DIR / "assets"
ROOT_ASSETS = ROOT / "assets"
RESULTS_DIR = ROOT / "experiments" / "results"


def _render_template(src: Path, dst: Path, mapping: dict[str, str]) -> None:
    text = src.read_text(encoding="utf-8")
    for k, v in mapping.items():
        text = text.replace("{{" + k + "}}", v)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text, encoding="utf-8")


def _plot_rollout_surge(exp4: dict, out_path: Path) -> None:
    labels = [r["label"] for r in exp4["sweep"]]
    clean_sec = [r["clean_gated_sec"] for r in exp4["sweep"]]
    blast = [r["alias_step1_blast_requests"] for r in exp4["sweep"]]

    fig, ax1 = plt.subplots(figsize=(8.6, 4.5), dpi=160)
    fig.patch.set_facecolor("#0f172a")
    ax1.set_facecolor("#1e293b")

    ax1.bar(labels, blast, width=0.45, color="#f97316", alpha=0.85, label="Step-1 Unattested Reqs")
    ax1.set_ylabel("Step-1 Unattested Requests (No Gate)", color="#f97316")
    ax1.tick_params(colors="#cbd5e1")
    ax1.grid(axis="y", color="#334155", linestyle="--", alpha=0.6)
    for sp in ax1.spines.values():
        sp.set_color("#334155")

    ax2 = ax1.twinx()
    ax2.plot(
        labels, clean_sec, marker="o", linewidth=2.4, color="#38bdf8", label="Clean Deploy (s)"
    )
    ax2.set_ylabel("Clean Gated Deploy Time (s)", color="#38bdf8")
    ax2.tick_params(axis="y", colors="#38bdf8")
    for sp in ax2.spines.values():
        sp.set_color("#334155")

    ax1.set_title("GKE Rollout Velocity vs. Unattested Step-1 Blast Radius", color="#f8fafc")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, facecolor=fig.get_facecolor())
    plt.close(fig)


def _plot_psi_comparison(exp3: dict, out_path: Path) -> None:
    categories = ["Benign Mix-Shift\nFalse Alarm Rate (%)", "True Drift\nRecall (%)"]
    global_vals = [
        exp3["global_false_alarm_rate_pct"],
        exp3["global_true_drift_recall_pct"],
    ]
    strat_vals = [
        exp3["stratified_false_alarm_rate_pct"],
        exp3["stratified_true_drift_recall_pct"],
    ]

    x = [0, 1]
    w = 0.32
    fig, ax = plt.subplots(figsize=(8.4, 4.5), dpi=160)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#1e293b")

    ax.bar([i - w / 2 for i in x], global_vals, width=w, color="#ef4444", label="Global PSI")
    ax.bar([i + w / 2 for i in x], strat_vals, width=w, color="#22c55e", label="Stratified PSI")
    ax.set_xticks(x)
    ax.set_xticklabels(categories, color="#cbd5e1")
    ax.set_ylim(0, 115)
    ax.set_ylabel("Rate (%)", color="#cbd5e1")
    ax.set_title("Global PSI vs. Covariate-Stratified PSI (40 Evaluation Windows)", color="#f8fafc")
    ax.tick_params(axis="y", colors="#cbd5e1")
    ax.grid(axis="y", color="#334155", linestyle="--", alpha=0.6)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#f8fafc")
    for sp in ax.spines.values():
        sp.set_color("#334155")

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, facecolor=fig.get_facecolor())
    plt.close(fig)


def _render_social_preview(metrics: dict, out_path: Path) -> None:
    img = Image.new("RGB", (1280, 640), (15, 23, 42))
    draw = ImageDraw.Draw(img)
    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
        font_xs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
    except OSError:
        font_lg = font_md = font_sm = font_xs = ImageFont.load_default()

    draw.rectangle([64, 60, 220, 68], fill=(34, 197, 94))
    draw.text((64, 92), "mlops-serving-parity", fill=(248, 250, 252), font=font_lg)
    draw.text(
        (64, 166),
        "3-Way Feature Parity, SHA-256 GKE Rollout Attestation & Stratified PSI",
        fill=(203, 213, 225),
        font=font_md,
    )

    cards = [
        ("3-WAY BLAME ACC", f"{metrics['referee_blame_acc_pct']:.2f}%", (34, 197, 94)),
        ("EXPOSED REQS", f"{metrics['alias_exposed_reqs']:,} -> 0", (245, 158, 11)),
        (
            "MIX-SHIFT FAR",
            f"{metrics['global_far_pct']:.0f}% -> {metrics['stratified_far_pct']:.0f}%",
            (56, 189, 248),
        ),
    ]
    for idx, (label, val, color) in enumerate(cards):
        x0 = 64 + idx * 392
        draw.rounded_rectangle(
            [x0, 270, x0 + 360, 440], radius=14, fill=(30, 41, 59), outline=(51, 65, 85), width=2
        )
        draw.text((x0 + 24, 300), label, fill=(148, 163, 184), font=font_xs)
        draw.text((x0 + 24, 348), val, fill=color, font=font_sm)

    draw.text(
        (64, 520),
        (
            f"{metrics['tests_passed']} Tests Passing  |  "
            f"{metrics['line_coverage_pct']:.2f}% Coverage  |  "
            "5 ADRs + 4 Experiments + MLflow / Vertex AI / SageMaker"
        ),
        fill=(148, 163, 184),
        font=font_xs,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def main() -> int:
    metrics = json.loads((DOCS_DIR / "metrics.json").read_text(encoding="utf-8"))
    exp3 = json.loads(
        (RESULTS_DIR / "exp3_psi_mix_shift_false_alarms.json").read_text(encoding="utf-8")
    )
    exp4 = json.loads(
        (RESULTS_DIR / "exp4_rollout_surge_tradeoff.json").read_text(encoding="utf-8")
    )

    mapping = {
        "commit": str(metrics["commit"]),
        "tests_passed": str(metrics["tests_passed"]),
        "line_coverage_pct": f"{metrics['line_coverage_pct']:.2f}",
        "two_way_masked": str(metrics["two_way_masked"]),
        "two_way_blame_acc_pct": f"{metrics['two_way_blame_acc_pct']:.2f}",
        "referee_blame_acc_pct": f"{metrics['referee_blame_acc_pct']:.2f}",
        "alias_exposed_reqs": f"{metrics['alias_exposed_reqs']:,}",
        "alias_served_reqs": f"{metrics['alias_served_reqs']:,}",
        "alias_exposure_pct": f"{metrics['alias_exposure_pct']:.2f}",
        "clean_alias_sec": f"{metrics['clean_alias_sec']:.1f}",
        "clean_gated_sec": f"{metrics['clean_gated_sec']:.1f}",
        "clean_overhead_pct": f"{metrics['clean_overhead_pct']:.2f}",
        "global_far_pct": f"{metrics['global_far_pct']:.2f}",
        "stratified_far_pct": f"{metrics['stratified_far_pct']:.2f}",
        "stratified_recall_pct": f"{metrics['stratified_recall_pct']:.2f}",
        "benign_global_psi": f"{metrics['benign_global_psi']:.4f}",
        "benign_stratified_psi": f"{metrics['benign_stratified_psi']:.4f}",
    }

    _render_template(TPL_DIR / "hero.svg", DOCS_ASSETS / "hero.svg", mapping)
    _render_template(TPL_DIR / "architecture.svg", DOCS_ASSETS / "architecture.svg", mapping)
    _render_template(TPL_DIR / "index.html", DOCS_DIR / "index.html", mapping)
    _plot_rollout_surge(exp4, DOCS_ASSETS / "rollout_surge_chart.png")
    _plot_psi_comparison(exp3, DOCS_ASSETS / "psi_comparison_chart.png")
    _render_social_preview(metrics, ROOT_ASSETS / "social-preview.png")
    print("Generated SVGs, charts, social preview, and static HTML dashboard.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
