"""Post-hoc scenario-history sensitivity; original 500-scenario rule unchanged."""
from __future__ import annotations
import json
from pathlib import Path
from run_decisions import backtest, inputs

HERE=Path(__file__).resolve().parent

def main():
    radius=json.loads((HERE/"validation_decision_results.json").read_text())["selected_radius"]
    risk,returns,daily,rf=inputs()
    rows=[]
    for count in (250,750):
        for period in ("test","holdout"):
            report=backtest(period,risk,returns,daily,rf,alpha=.95,cost=.001,
                            focused_radius=radius,scenario_count=count)
            for policy,metrics in report["metrics"].items():
                rows.append({"period":period,"scenario_count":count,"policy":policy,**metrics})
    (HERE/"lookback_results.json").write_text(json.dumps({
        "status":"post-hoc exploratory sensitivity; not used to select policy",
        "selected_radius":radius,"results":rows},indent=2)+"\n")
    print(json.dumps(rows,indent=2))

if __name__=="__main__":main()
