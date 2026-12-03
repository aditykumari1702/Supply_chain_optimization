"""Scenario definitions and service-level sweep."""
import pandas as pd
from dataclasses import replace
from .model import Config, build_and_solve

SCENARIOS = [
    Config(name="Baseline"),
    Config(name="All DCs open", force_all_dcs_open=True),
    Config(name="Tight service (30h)", max_lead_time_h=30),
    Config(name="Demand +25%", demand_multiplier=1.25),
    Config(name="Fuel +30%", transport_multiplier=1.30),
    Config(name="Carbon price Rs6/kg", carbon_price_per_kg=6.0),
    Config(name="Single sourcing", single_sourcing=True),
    Config(name="Pune plant outage", plant_outage=("Pune",)),
]


def run_scenarios(net, scenarios=SCENARIOS):
    return [build_and_solve(net, c) for c in scenarios]


def summary_frame(results):
    rows = []
    for r in results:
        rows.append({
            "Scenario": r["scenario"], "Status": r["status"],
            "Total cost (Rs lakh)": r["total_cost"] / 1e5,
            "Network cost excl. production (Rs lakh)": r["network_cost"] / 1e5,
            "Production": r["production"] / 1e5, "Inbound": r["inbound"] / 1e5,
            "Outbound": r["outbound"] / 1e5, "Handling": r["handling"] / 1e5,
            "DC fixed": r["fixed"] / 1e5, "Unmet penalty": r["penalty"] / 1e5,
            "Cost per tonne (Rs)": r["total_cost"] / r["served_t"] if r["served_t"] else float("nan"),
            "Open DCs": ", ".join(r["open_dcs"]), "# DCs": r["n_open"],
            "Service level %": 100 * r["service_level"],
            "Avg lead time (h)": r["wavg_lead_h"], "CO2 (t)": r["co2_t"],
        })
    return pd.DataFrame(rows)


def lead_time_sweep(net, hours=(12, 16, 20, 24, 28, 32, 36, 48, 72)):
    out = []
    for h in hours:
        r = build_and_solve(net, Config(name=f"{h}h", max_lead_time_h=h))
        out.append({"max_lead_time_h": h, "total_cost_lakh": r["total_cost"] / 1e5,
                    "n_open": r["n_open"], "service_level": 100 * r["service_level"],
                    "open_dcs": ", ".join(r["open_dcs"])})
    return pd.DataFrame(out)


def fixed_cost_sweep(net, multipliers=(1, 3, 6, 10, 15)):
    """How DC rent/staffing cost drives network consolidation."""
    out = []
    for k in multipliers:
        r = build_and_solve(net, Config(name=f"fixed x{k}", fixed_cost_multiplier=k))
        out.append({"fixed_cost_multiplier": k, "total_cost_lakh": r["total_cost"] / 1e5,
                    "n_open": r["n_open"], "open_dcs": ", ".join(r["open_dcs"]),
                    "outbound_plus_inbound_lakh": (r["inbound"] + r["outbound"]) / 1e5})
    return pd.DataFrame(out)
