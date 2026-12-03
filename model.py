"""Two-echelon supply chain network design model (MILP) built with PuLP.

Plants --(inbound)--> Distribution Centres --(outbound)--> Customers
Decides which DCs to open and how many tonnes flow on every lane, minimising
total monthly cost subject to capacity, demand and service-time constraints.
"""
from dataclasses import dataclass, field, replace
import pulp
from .network import (Network, INBOUND_RATE, OUTBOUND_RATE, EMISSION_KG_PER_TKM,
                      UNMET_PENALTY)


@dataclass(frozen=True)
class Config:
    """Scenario levers. Defaults describe the baseline."""
    name: str = "Baseline"
    max_lead_time_h: float = 48.0      # service promise DC -> customer
    demand_multiplier: float = 1.0
    transport_multiplier: float = 1.0  # fuel price shock etc.
    carbon_price_per_kg: float = 0.0   # Rs per kg CO2
    single_sourcing: bool = False      # each customer served by exactly 1 DC
    plant_outage: tuple = ()           # plants unavailable
    force_all_dcs_open: bool = False
    forced_closed_dcs: tuple = ()
    min_open_dcs: int = 0
    fixed_cost_multiplier: float = 1.0  # sensitivity on DC rent/staff cost


def build_and_solve(net: Network, cfg: Config, msg=False):
    """Build the MILP, solve it and return a result dict."""
    plants, dcs, cust = net.plants.set_index("name"), net.dcs.set_index("name"), net.customers.set_index("name")
    P, D, C = net.P, net.D, net.C
    demand = {c: cust.loc[c, "demand_t"] * cfg.demand_multiplier for c in C}

    # Per-tonne lane costs (transport + optional carbon charge)
    carbon = cfg.carbon_price_per_kg * EMISSION_KG_PER_TKM
    in_cost = {(p, d): net.dist_pd[p, d] * (INBOUND_RATE * cfg.transport_multiplier + carbon)
               for p in P for d in D}
    out_cost = {(d, c): net.dist_dc[d, c] * (OUTBOUND_RATE * cfg.transport_multiplier + carbon)
                for d in D for c in C}

    # Service-time feasibility: only create outbound lanes that meet the promise
    arcs = [(d, c) for d in D for c in C if net.lead_time_h(d, c) <= cfg.max_lead_time_h]

    m = pulp.LpProblem(cfg.name.replace(" ", "_"), pulp.LpMinimize)
    x = pulp.LpVariable.dicts("inflow", [(p, d) for p in P for d in D], lowBound=0)
    y = pulp.LpVariable.dicts("outflow", arcs, lowBound=0)
    z = pulp.LpVariable.dicts("open", D, cat="Binary")
    short = pulp.LpVariable.dicts("unmet", C, lowBound=0)
    if cfg.single_sourcing:
        s = pulp.LpVariable.dicts("assign", arcs, cat="Binary")

    # ---- Objective: total monthly cost (Rs) --------------------------------
    prod = pulp.lpSum(plants.loc[p, "prod_cost_per_t"] * x[p, d] for p in P for d in D)
    inb = pulp.lpSum(in_cost[p, d] * x[p, d] for p in P for d in D)
    outb = pulp.lpSum(out_cost[a] * y[a] for a in arcs)
    hand = pulp.lpSum(dcs.loc[d, "handling_cost_per_t"] * y[d, c] for (d, c) in arcs)
    fixed = pulp.lpSum(dcs.loc[d, "fixed_cost_month"] * cfg.fixed_cost_multiplier * z[d] for d in D)
    pen = pulp.lpSum(UNMET_PENALTY * short[c] for c in C)
    m += prod + inb + outb + hand + fixed + pen

    # ---- Constraints ---------------------------------------------------------
    for c in C:   # (1) demand satisfaction (shortfall allowed at a penalty)
        m += pulp.lpSum(y[d, c] for d in D if (d, c) in y) + short[c] == demand[c], f"demand_{c}"
    for d in D:   # (2) flow conservation at DCs (no inventory build-up)
        m += (pulp.lpSum(x[p, d] for p in P) ==
              pulp.lpSum(y[d, c] for c in C if (d, c) in y)), f"balance_{d}"
    for p in P:   # (3) plant capacity (0 if on outage)
        cap = 0 if p in cfg.plant_outage else plants.loc[p, "capacity_t"]
        m += pulp.lpSum(x[p, d] for d in D) <= cap, f"plantcap_{p}"
    for d in D:   # (4) DC capacity linked to open/close decision
        m += pulp.lpSum(x[p, d] for p in P) <= dcs.loc[d, "capacity_t"] * z[d], f"dccap_{d}"
    if cfg.single_sourcing:  # (5) one DC per customer
        for c in C:
            m += pulp.lpSum(s[d, c] for d in D if (d, c) in s) <= 1, f"single_{c}"
        for (d, c) in arcs:
            m += y[d, c] <= demand[c] * s[d, c], f"link_{d}_{c}"
    if cfg.force_all_dcs_open:
        for d in D: m += z[d] == 1, f"force_{d}"
    for d in cfg.forced_closed_dcs:
        m += z[d] == 0, f"closed_{d}"
    if cfg.min_open_dcs:
        m += pulp.lpSum(z.values()) >= cfg.min_open_dcs, "min_dcs"

    m.solve(pulp.PULP_CBC_CMD(msg=msg, timeLimit=60))
    status = pulp.LpStatus[m.status]
    v = lambda e: pulp.value(e) or 0.0

    flows_in = [(p, d, x[p, d].value()) for p in P for d in D if (x[p, d].value() or 0) > 1e-6]
    flows_out = [(d, c, y[d, c].value()) for (d, c) in arcs if (y[d, c].value() or 0) > 1e-6]
    open_dcs = [d for d in D if (z[d].value() or 0) > 0.5]
    served = sum(f for _, _, f in flows_out)
    total_t = sum(demand.values())
    tkm = (sum(net.dist_pd[p, d] * f for p, d, f in flows_in) +
           sum(net.dist_dc[d, c] * f for d, c, f in flows_out))
    wavg_lead = (sum(net.lead_time_h(d, c) * f for d, c, f in flows_out) / served) if served else 0

    return {
        "scenario": cfg.name, "status": status, "config": cfg,
        "total_cost": v(m.objective),
        "network_cost": v(m.objective) - v(prod), "production": v(prod), "inbound": v(inb), "outbound": v(outb),
        "handling": v(hand), "fixed": v(fixed), "penalty": v(pen),
        "open_dcs": open_dcs, "n_open": len(open_dcs),
        "demand_t": total_t, "served_t": served, "service_level": served / total_t if total_t else 1,
        "tonne_km": tkm, "co2_t": tkm * EMISSION_KG_PER_TKM / 1000,
        "wavg_lead_h": wavg_lead,
        "flows_in": flows_in, "flows_out": flows_out,
    }
