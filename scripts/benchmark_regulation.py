"""Run the fixed retrospective benchmark after prepare_targets.py."""

import hashlib
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd
import scipy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from wc26.evaluation.research import join_cohort, predict_all, summaries


def run(root: Path = ROOT) -> None:
    """Check cohort integrity before scoring and record all prediction rows."""
    targets = root / "runs/research/targets"
    manifest = (targets / "manifest.json").read_bytes()
    source = json.loads(manifest)
    frozen = {
        "labels.csv": "f3f3c4c9691b7f353bdc0505b67004a1057258917e7175bd68949b2df5c9df0d",
        "predictors.csv": "afdd00e1162ec08bbc92f6d8bf2b56e37e4cd686a0589a49856394cffe7e5211",
    }
    for name in ("labels.csv", "predictors.csv"):
        actual = hashlib.sha256((targets / name).read_bytes()).hexdigest()
        if actual != source["output_sha256"][name] or actual != frozen[name]:
            raise ValueError(f"Target table changed: {name}")
    data = join_cohort(pd.read_csv(targets / "labels.csv"), pd.read_csv(targets / "predictors.csv"))
    if data.groupby("window").size().to_dict() != {
        "history": 1398, "2023-06-01": 183, "2024-06-01": 179, "2025-06-01": 168,
    }:
        raise ValueError("Research cohort changed. Review eligibility before rerunning.")
    ledger, fits = predict_all(data)
    results = {"predictions": ledger, "fits": fits, **summaries(ledger)}
    output = root / "runs/benchmark"
    output.mkdir(exist_ok=True)
    record = {"target_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
              "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
              "pandas": pd.__version__, "sha256": {}}
    for name, table in results.items():
        path = output / (name + ".csv")
        table.to_csv(path, index=False, lineterminator="\n")
        record["sha256"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (output / "manifest.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(results["scores"].query("window == 'pooled'").to_string(index=False))
    print(results["intervals"].query("months == 3").to_string(index=False))


if __name__ == "__main__":
    run()
