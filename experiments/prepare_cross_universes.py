"""Create isolated 10+3 and 17+3 inputs and generalized model modules."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parent
PANEL = EXPERIMENTS / "cross_asset_feasibility/cross_asset_returns.csv"
BASE_MODEL = (EXPERIMENTS / "industry17_cap20/01_fit_and_select.py").read_text()
ADDED = ("Cash1Y", "Bond10Y", "Gold")
CASES = {
    "cross_asset_10plus3": (EXPERIMENTS / "risk_forecast_final/data/industry_returns_through_2026_09.csv",
                            EXPERIMENTS / "risk_forecast_final/data/VIXCLS_through_2026_09.csv"),
    "cross_asset_17plus3": (EXPERIMENTS / "industry17_cap20/data/industry17_returns_through_2026_09.csv",
                            EXPERIMENTS / "industry17_cap20/data/VIXCLS_through_2026_09.csv"),
}


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    added = {row["date"]: row for row in read(PANEL)}
    for name, (source, vix) in CASES.items():
        folder = EXPERIMENTS / name
        data = folder / "data"
        data.mkdir(parents=True, exist_ok=True)
        old = read(source)
        industry_names = tuple(key for key in old[0] if key not in ("date", "RF"))
        assert len(industry_names) in (10, 17)
        rows = []
        for row in old:
            day = row["date"]
            if day not in added:
                continue
            new = dict(row)
            new.update({"Cash1Y": added[day]["cash_ret"],
                        "Bond10Y": added[day]["bond_ret"],
                        "Gold": added[day]["gold_ret"]})
            rows.append(new)
        assert len(rows) == 6725 and rows[0]["date"] == "2000-01-04"
        assert rows[-1]["date"] == "2026-09-30"
        full = data / "mixed_returns_through_2026_09.csv"
        restricted = data / "train_validation_returns.csv"
        write(full, rows)
        write(restricted, [row for row in rows if row["date"] <= "2014-12-31"])
        shutil.copyfile(vix, data / "VIXCLS_through_2026_09.csv")
        vix_rows = [row for row in read(vix) if row["observation_date"] <= "2014-12-31"]
        write(data / "train_validation_vix.csv", vix_rows)
        manifest = {}
        for filename in ("train_validation_returns.csv", "train_validation_vix.csv"):
            file = data / filename
            contents = read(file)
            key = "date" if "returns" in filename else "observation_date"
            manifest[filename] = {"rows": len(contents), "min": contents[0][key],
                                  "max": contents[-1][key], "sha256": sha(file)}
        (data / "RESTRICTED_INPUT_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
        names = industry_names + ADDED
        module = re.sub(r'INDUSTRIES = \(.*?\)\nN_ASSETS',
                        'INDUSTRIES = ' + repr(names) + '\nN_ASSETS', BASE_MODEL, flags=re.S)
        if 'INDUSTRIES = ' + repr(names) not in module:
            raise ValueError("Could not generalize industry list")
        module = module.replace('"industry_log_rms_', '"asset_log_rms_').replace('"industry_mean_', '"asset_mean_').replace('"industry_downside_', '"asset_downside_')
        module = module.replace('"training_industry_rows"', '"training_asset_rows"')
        module = module.replace('"industry": asset', '"industry": asset')  # Retain compatible CSV schema.
        module = module.replace('"asset_cap":ASSET_CAP', '"asset_cap":ASSET_CAP')
        (folder / "01_fit_and_select.py").write_text(module)
        provenance = {"source_equity_returns": str(source.resolve()),
            "source_equity_sha256": sha(source), "cross_asset_panel": str(PANEL.resolve()),
            "cross_asset_panel_sha256": sha(PANEL), "vix_source": str(vix.resolve()),
            "vix_sha256": sha(vix), "full_mixed_sha256": sha(full),
            "assets": names, "asset_count": len(names),
            "first_date": rows[0]["date"], "last_date": rows[-1]["date"],
            "restricted_input_manifest": manifest,
            "cross_asset_data_caveat": "1Y/10Y are yield-derived approximations; gold price has a provider splice."}
        (folder / "INPUT_PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n")
        print(name, len(names), len(rows), manifest["train_validation_returns.csv"]["rows"], flush=True)


if __name__ == "__main__":
    main()
