"""Freeze matching 2000--September 2026 French/VIX inputs separately."""
from __future__ import annotations

import csv
import hashlib
import json
import urllib.request
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from prepare_data import INDUSTRIES, parse_daily_block, read_zip_lines

FROZEN_VIX_SHA256 = "2ca6080f7be64148aa2982e7d1f32288f36610f35a50dc7637831fbcb12cda8b"


def main() -> None:
    industry = parse_daily_block(read_zip_lines(ROOT / "data/raw/10_Industry_Portfolios_daily_CSV.zip"), INDUSTRIES)
    factors = parse_daily_block(read_zip_lines(ROOT / "data/raw/F-F_Research_Data_Factors_daily_CSV.zip"),
                                ("Mkt-RF", "SMB", "HML", "RF"))
    dates = sorted(d for d in industry if "2000-01-01" <= d <= "2026-09-30")
    if not dates or dates[-1] != "2026-09-30":
        raise ValueError("Expected frozen French archive to finish on September 30, 2026")
    if any(d not in factors for d in dates):
        raise ValueError("Industry/risk-free date mismatch")
    HERE.joinpath("data").mkdir(exist_ok=True)
    out = HERE / "data/industry_returns_through_2026_09.csv"
    with out.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["date", *INDUSTRIES, "RF"])
        writer.writeheader()
        for day in dates:
            writer.writerow({"date": day, **industry[day], "RF": factors[day]["RF"]})
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS"
    vix_path = HERE / "data/VIXCLS_through_2026_09.csv"
    if vix_path.exists():
        payload = vix_path.read_bytes()
    else:
        with urllib.request.urlopen(url, timeout=30) as response:
            fetched = response.read().decode("utf-8-sig")
        source_rows = list(csv.DictReader(fetched.splitlines()))
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, fieldnames=["observation_date", "VIXCLS"])
        writer.writeheader()
        writer.writerows(r for r in source_rows if r["observation_date"] <= "2026-09-30")
        payload = buffer.getvalue().encode()
        if hashlib.sha256(payload).hexdigest() != FROZEN_VIX_SHA256:
            raise ValueError("FRED extract changed; do not silently replace the frozen VIX file")
        vix_path.write_bytes(payload)
    if hashlib.sha256(payload).hexdigest() != FROZEN_VIX_SHA256:
        raise ValueError("Frozen VIX checksum mismatch")
    rows = list(csv.DictReader(payload.decode("utf-8-sig").splitlines()))
    if not rows or set(rows[0]) != {"observation_date", "VIXCLS"}:
        raise ValueError("Unexpected FRED VIX CSV schema")
    observed = {row["observation_date"]: row["VIXCLS"] for row in rows}
    if any(observed.get(d, ".") in ("", ".") for d in dates):
        missing = [d for d in dates if observed.get(d, ".") in ("", ".")]
        raise ValueError(f"VIX unavailable on industry dates: {missing[:5]}")
    audit = {"industry_dates": len(dates), "start": dates[0], "end": dates[-1],
             "industry_2026_days": sum(d.startswith("2026") for d in dates),
             "vix_source": url, "vix_sha256": hashlib.sha256(vix_path.read_bytes()).hexdigest(),
             "industry_source": "frozen 202609 CRSP archive in data/raw",
             "industry_file_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (HERE / "data/holdout_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
