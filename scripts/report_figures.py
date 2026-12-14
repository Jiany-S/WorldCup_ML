"""Render the research note's aggregate figures from a verified benchmark run."""

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("elo", "poisson_team_elo")
COLORS = ("#06705b", "#bf4c19")
OUTCOMES = {"a": "p_team_a_win", "draw": "p_draw", "b": "p_team_b_win"}


def svg(w, h, title, content):
    """Keep the charts self-contained for the web report and print."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">
<title>{title}</title>
<g font-family="Arial, sans-serif" font-size="14" fill="#344c49">
{content}
</g></svg>
"""


def dot(x, y, model, r=5):
    """Distinguish the two series by both shape and colour."""
    if model == 0:
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{COLORS[0]}"/>'
    return f'<path d="M{x} {y-r}l{r} {r} -{r} {r} -{r} -{r}Z" fill="{COLORS[1]}"/>'


def slope(scores):
    """Show the reversal in the prespecified comparison."""
    parts = []
    for x, label in [(98, "Raw"), (362, "Calibrated")]:
        parts += [f'<text x="{x}" y="20" text-anchor="middle">{label}</text>',
                  f'<path d="M{x} 35v147" stroke="#bdcbc3" stroke-dasharray="3 4"/>']
    for i, model in enumerate(MODELS):
        raw, calibrated = scores.loc[model, ["raw_log_loss", "log_loss"]]
        ya, yb = [round(45 + (p-.757)*14200, 2) for p in (raw, calibrated)]
        parts.append(f'<path d="M98 {ya}L362 {yb}" stroke="{COLORS[i]}" stroke-width="3.5"/>')
        for x, tx, y, val in [(98, 45, ya, raw), (362, 415, yb, calibrated)]:
            parts.extend([dot(x, y, i, 7), f'<text x="{tx}" y="{y+6}" text-anchor="middle" '
                          f'font-size="18" font-weight="bold" fill="{COLORS[i]}">{val:.5f}</text>'])
    return svg(460, 193, "Log loss before and after calibration, lower is better", "\n".join(parts))


def calibration(bins, outcome):
    """Show all populated deciles without drawing lines through empty bins."""
    parts = []
    for tick in range(0, 101, 25):
        x, y = 41 + tick*2, 211 - tick*2
        parts.extend([f'<path d="M41 {y}h200M{x} 211V11" stroke="#d4dcd4" fill="none"/>',
                      f'<text x="34" y="{y+5}" text-anchor="end">{tick}</text>',
                      f'<text x="{x}" y="231" text-anchor="middle">{tick}</text>'])
    parts.append('<path d="M41 211L241 11" stroke="#687c76" stroke-width="1.4" stroke-dasharray="5 4"/>')
    for i, name in enumerate(MODELS):
        sample = bins[(bins.model == name) & (bins.outcome == outcome)]
        if sample.n.sum() != 530 or not sample.bin.is_unique:
            raise ValueError("Unexpected reliability bins")
        for row in sample.itertuples():
            x, y = round(41 + 200*row.prediction, 2), round(211 - 200*row.frequency, 2)
            parts.append(f'<g><title>{row.n} games, {row.prediction:.1%} forecast, '
                         f'{row.frequency:.1%} observed</title>{dot(x, y, i, 4+i)}</g>')
    return svg(258, 240, "Observed frequency versus forecast probability in percent", "\n".join(parts))


def intervals(data):
    """Draw the team model minus Elo and the isolated team-effect comparison."""
    parts = ['<path d="M300 12v106" stroke="#798884" stroke-dasharray="4 4"/>']
    for x, label in [(32, "−0.020"), (166, "−0.010"), (300, "0"), (434, "+0.010")]:
        parts.append(f'<text x="{x}" y="135" text-anchor="middle">{label}</text>')
    for i, reference in enumerate(["elo", "poisson_elo"]):
        row = data[(data.reference == reference) & (data.model == MODELS[1]) & (data.months == 3)]
        a, b, x = [round(300 + row[k].item()*13400, 2) for k in ("lower", "upper", "difference")]
        y = 36 + i*58
        parts.append(f'<text x="6" y="{y+4}" font-weight="bold">{i+1}</text>')
        parts.append(f'<path d="M{a} {y}H{b}M{a} {y-8}v16M{b} {y-8}v16" '
                     'stroke="#0c5246" stroke-width="2.5"/>')
        parts.append(dot(x, y, 0, 6))
    return svg(466, 146, "Paired log loss differences with 95% block intervals", "\n".join(parts))


def render(run: Path):
    """Read only hashed aggregate scores, intervals and reliability tables."""
    hashes = json.loads((run / "manifest.json").read_text())["sha256"]

    def read(filename):
        path = run / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[filename]:
            raise ValueError(f"Changed benchmark table: {filename}")
        return pd.read_csv(path)

    scores = read("scores.csv").query("window == 'pooled'").set_index("model")
    bins = read("reliability.csv")
    figures = {"comparison": slope(scores), "intervals": intervals(read("intervals.csv"))}
    for k, outcome in OUTCOMES.items():
        figures["calibration-" + k] = calibration(bins, outcome)
    return figures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with committed figures without writing")
    args = parser.parse_args()
    for key, figure in render(ROOT / "runs/benchmark").items():
        target = ROOT / "docs/assets" / (key + ".svg")
        if args.check:
            if target.read_text(encoding="utf-8") != figure:
                raise SystemExit(f"Figure differs: {key}")
        else:
            target.write_text(figure, encoding="utf-8", newline="\n")
        print(key)
