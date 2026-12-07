"""Prepare a self-contained, frozen 17-industry daily research dataset.

Inputs are the official Kenneth French 202609 daily archives and the VIX
snapshot copied into this experiment's data directory. Only the value-weighted
industry section is used. Returns and RF are converted from percent to decimal.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
INDUSTRY_ZIP = DATA / "17_Industry_Portfolios_daily_CSV.zip"
FACTOR_ZIP = DATA / "F-F_Research_Data_Factors_daily_CSV.zip"
VIX_FULL = DATA / "VIXCLS_through_2026_09.csv"
INDUSTRIES = ("Food", "Mines", "Oil", "Clths", "Durbl", "Chems", "Cnsum",
              "Cnstr", "Steel", "FabPr", "Machn", "Cars", "Trans", "Utils",
              "Rtail", "Finan", "Other")
FIRST, LAST = "2000-01-03", "2026-09-30"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive_section(path: Path, expected_header: list[str]) -> dict[str, list[float]]:
    with ZipFile(path) as archive:
        members = archive.namelist()
        if len(members) != 1:
            raise ValueError(f"Unexpected archive members: {members}")
        lines = archive.read(members[0]).decode("latin1").splitlines()
    start = next((i for i, line in enumerate(lines)
                  if next(csv.reader([line], skipinitialspace=True)) == expected_header), None)
    if start is None:
        raise ValueError(f"Cannot find expected value-weighted header in {path}")
    output = {}
    for line in lines[start + 1:]:
        cells = next(csv.reader([line], skipinitialspace=True))
        if not cells or not re.fullmatch(r"\d{8}", cells[0].strip()):
            break
        if len(cells) != len(expected_header):
            raise ValueError(f"Wrong column count at {cells[0]}")
        day = datetime.strptime(cells[0].strip(), "%Y%m%d").date().isoformat()
        if not FIRST <= day <= LAST:
            continue
        values = [float(v.strip()) for v in cells[1:]]
        if any(v in (-99.99, -999.0) for v in values):
            raise ValueError(f"Declared missing-value code at {day}")
        if day in output:
            raise ValueError(f"Duplicate date {day}")
        output[day] = [v / 100 for v in values]
    if not output or min(output) != FIRST or max(output) != LAST:
        raise ValueError("Unexpected date coverage")
    return output


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    industry = archive_section(INDUSTRY_ZIP, ["", *INDUSTRIES])
    factor = archive_section(FACTOR_ZIP, ["", "Mkt-RF", "SMB", "HML", "RF"])
    dates = sorted(industry)
    if dates != sorted(factor):
        raise ValueError("Industry and risk-free trading dates differ")
    with VIX_FULL.open(newline="") as stream:
        vix = list(csv.DictReader(stream))
    if not vix or set(vix[0]) != {"observation_date", "VIXCLS"}:
        raise ValueError("Unexpected VIX columns")
    vix_dates = [r["observation_date"] for r in vix]
    if vix_dates != sorted(set(vix_dates)):
        raise ValueError("VIX dates are not strictly increasing")
    vix_by_date = {r["observation_date"]: r["VIXCLS"] for r in vix}
    if any(vix_by_date.get(d, "") in ("", ".") for d in dates):
        raise ValueError("An industry trading date has no VIX observation")
    full = [{"date": day, **dict(zip(INDUSTRIES, industry[day])), "RF": factor[day][-1]}
            for day in dates]
    restricted = [r for r in full if r["date"] <= "2014-12-31"]
    restricted_vix = [r for r in vix if FIRST <= r["observation_date"] <= "2014-12-31"]
    write_csv(DATA / "industry17_returns_through_2026_09.csv", ["date", *INDUSTRIES, "RF"], full)
    write_csv(DATA / "train_validation_returns.csv", ["date", *INDUSTRIES, "RF"], restricted)
    write_csv(DATA / "train_validation_vix.csv", ["observation_date", "VIXCLS"], restricted_vix)
    manifest = {
        "train_validation_returns.csv": {"rows": len(restricted), "min": restricted[0]["date"],
                                         "max": restricted[-1]["date"],
                                         "sha256": digest(DATA / "train_validation_returns.csv")},
        "train_validation_vix.csv": {"rows": len(restricted_vix),
                                     "min": restricted_vix[0]["observation_date"],
                                     "max": restricted_vix[-1]["observation_date"],
                                     "sha256": digest(DATA / "train_validation_vix.csv")},
    }
    (DATA / "RESTRICTED_INPUT_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    provenance = {
        "industry_source_url": "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/17_Industry_Portfolios_daily_CSV.zip",
        "factor_source_url": "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip",
        "vix_source_url": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS",
        "source_vintage": "202609 CRSP archive and frozen VIX snapshot",
        "industry_zip_sha256": digest(INDUSTRY_ZIP),
        "factor_zip_sha256": digest(FACTOR_ZIP),
        "vix_snapshot_sha256": digest(VIX_FULL),
        "full_returns_sha256": digest(DATA / "industry17_returns_through_2026_09.csv"),
        "industry_count": len(INDUSTRIES), "industry_names": INDUSTRIES,
        "study_rows": len(full), "min_date": dates[0], "max_date": dates[-1],
        "value_weighted": True, "return_unit": "decimal", "missing_codes_found": 0,
        "restricted_selection_input": manifest,
    }
    for name in ("reference_10industry_forecast_results.json",
                 "reference_10industry_decision_results.json"):
        if (DATA / name).exists():
            provenance[name + "_sha256"] = digest(DATA / name)
    (DATA / "DATA_PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(json.dumps({"study_rows": len(full), "restricted_rows": len(restricted),
                      "industries": len(INDUSTRIES), "first": dates[0], "last": dates[-1]}, indent=2))


if __name__ == "__main__":
    main()
