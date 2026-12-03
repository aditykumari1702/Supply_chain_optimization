"""Entry point: python run.py  ->  results/*.csv and results/*.png"""
from pathlib import Path
import pandas as pd
from src.network import load_network
from src.scenarios import run_scenarios, summary_frame, lead_time_sweep, fixed_cost_sweep
from src import plots

OUT = Path(__file__).parent / "results"


def main():
    OUT.mkdir(exist_ok=True)
    net = load_network()
    results = run_scenarios(net)
    summary = summary_frame(results)
    summary.to_csv(OUT / "scenario_summary.csv", index=False)

    base = results[0]
    pd.DataFrame(base["flows_in"], columns=["plant", "dc", "tonnes"]).to_csv(OUT / "baseline_inbound_flows.csv", index=False)
    pd.DataFrame(base["flows_out"], columns=["dc", "customer", "tonnes"]).to_csv(OUT / "baseline_outbound_flows.csv", index=False)

    sweep = lead_time_sweep(net)
    sweep.to_csv(OUT / "lead_time_sweep.csv", index=False)

    fsweep = fixed_cost_sweep(net)
    fsweep.to_csv(OUT / "fixed_cost_sweep.csv", index=False)

    plots.plot_network(net, base, OUT / "network_baseline.png")
    plots.plot_cost_breakdown(summary, OUT / "cost_breakdown.png")
    plots.plot_sweep(sweep, OUT / "lead_time_sweep.png")
    plots.plot_utilisation(net, base, OUT / "dc_utilisation.png")

    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(summary.round(1).to_string(index=False))
    print("\n", sweep.round(1).to_string(index=False))
    print("\n", fsweep.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
