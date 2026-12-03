import pytest
from src.network import load_network
from src.model import Config, build_and_solve


@pytest.fixture(scope="module")
def net():
    return load_network()


@pytest.fixture(scope="module")
def base(net):
    return build_and_solve(net, Config())


def test_baseline_optimal_and_full_service(base):
    assert base["status"] == "Optimal"
    assert base["service_level"] == pytest.approx(1.0)
    assert base["penalty"] == pytest.approx(0.0)


def test_flow_conservation(base):
    inflow = sum(f for _, _, f in base["flows_in"])
    outflow = sum(f for _, _, f in base["flows_out"])
    assert inflow == pytest.approx(outflow)


def test_capacities_respected(net, base):
    cap_p = net.plants.set_index("name").capacity_t
    cap_d = net.dcs.set_index("name").capacity_t
    for p in net.P:
        assert sum(f for pp, _, f in base["flows_in"] if pp == p) <= cap_p[p] + 1e-6
    for d in net.D:
        assert sum(f for dd, _, f in base["flows_out"] if dd == d) <= cap_d[d] + 1e-6
        if d not in base["open_dcs"]:
            assert sum(f for dd, _, f in base["flows_out"] if dd == d) == pytest.approx(0)


def test_service_time_respected(net, base):
    for d, c, _ in base["flows_out"]:
        assert net.lead_time_h(d, c) <= base["config"].max_lead_time_h + 1e-9


def test_optimum_not_worse_than_all_open(net, base):
    forced = build_and_solve(net, Config(force_all_dcs_open=True))
    assert base["total_cost"] <= forced["total_cost"] + 1e-3


def test_tighter_service_never_cheaper(net, base):
    tight = build_and_solve(net, Config(max_lead_time_h=24))
    assert tight["total_cost"] >= base["total_cost"] - 1e-3


def test_single_sourcing_assigns_one_dc(net):
    r = build_and_solve(net, Config(single_sourcing=True))
    for c in net.C:
        assert len({d for d, cc, f in r["flows_out"] if cc == c}) <= 1


def test_outage_creates_shortfall(net):
    r = build_and_solve(net, Config(plant_outage=("Pune",)))
    assert r["service_level"] < 1.0
