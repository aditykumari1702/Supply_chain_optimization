# Supply Chain Network Optimization with Python (PuLP)

A two-echelon **network design** model (Plants -> Distribution Centres -> Customers) formulated as a
Mixed-Integer Linear Program and solved with [PuLP](https://github.com/coin-or/pulp) / CBC.
The model decides **which DCs to open** and **how many tonnes to ship on every lane** so that total monthly cost
is minimised while respecting plant/DC capacities, demand and a delivery lead-time promise.

The scenario is a hypothetical Indian FMCG-style network: 3 plants (Pune, Ludhiana, Chennai),
6 candidate DCs (Delhi NCR, Mumbai, Bengaluru, Kolkata, Hyderabad, Nagpur) and 14 customer regions
(12,300 t/month demand). All data is illustrative.

## Quick start

```bash
git clone <your-repo-url> && cd supply-chain-optimization
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py          # solves all scenarios, writes results/*.csv and results/*.png
pytest -q              # 8 sanity tests (feasibility, capacities, lead times, monotonicity)
```

> **Note:** `requirements.txt` pins `pulp==2.9.0` because it bundles the CBC solver. PuLP 3.x+ no longer ships CBC;
> if you use a newer PuLP, install HiGHS (`pip install highspy`) and pass `pulp.HiGHS(msg=False)` to `solve`.

## Repository layout

```
supply-chain-optimization/
├── data/                 # plants.csv, dcs.csv, customers.csv (edit to try your own network)
├── src/
│   ├── network.py        # data loading, distances, lead times, cost assumptions
│   ├── model.py          # the MILP (Config dataclass + build_and_solve)
│   ├── scenarios.py      # scenario list, lead-time sweep, fixed-cost sweep
│   └── plots.py          # matplotlib charts
├── tests/test_model.py   # pytest sanity checks
├── results/              # generated CSVs and PNGs
├── docs/                 # Word report
├── run.py                # entry point
├── requirements.txt
└── LICENSE
```

## Model in one paragraph

Minimise production + inbound freight + outbound freight + DC handling + DC fixed cost + lost-sales penalty,
subject to (1) demand satisfaction, (2) flow conservation at DCs, (3) plant capacity, (4) DC capacity linked to the
open/close binary, (5) optional single-sourcing, with outbound lanes pre-filtered so that only lanes meeting the
service-time promise exist. See `docs/Supply_Chain_Optimization_Report.docx` for the full formulation and analysis.

## Scenarios

Baseline, all DCs open, tight service (30 h), demand +25 %, fuel +30 %, carbon price, single sourcing, Pune plant outage,
plus sweeps over the lead-time promise and DC fixed cost. Add your own by appending a `Config(...)` in `src/scenarios.py`.

## Headline results (baseline)

Open Delhi NCR, Mumbai, Bengaluru and Kolkata; total cost Rs 2,611.8 lakh/month (Rs 21,234 per tonne), 100 % service,
average DC-to-customer lead time 16.7 h.

## License

MIT
