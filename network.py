"""Load network data and derive distances, transport cost and lead times."""
from dataclasses import dataclass, field
from math import radians, sin, cos, asin, sqrt
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Engineering / cost assumptions (all documented in the report)
ROAD_FACTOR = 1.25            # road distance = 1.25 x great-circle distance
AVG_SPEED_KMH = 40.0          # average loaded truck speed incl. driver rests
HANDLING_HOURS = 4.0          # cross-dock / dispatch time at each DC
INBOUND_RATE = 2.2            # Rs per tonne-km, plant -> DC (full truckloads)
OUTBOUND_RATE = 3.0           # Rs per tonne-km, DC -> customer (smaller drops)
EMISSION_KG_PER_TKM = 0.08    # kg CO2 per tonne-km
UNMET_PENALTY = 60000.0       # Rs per tonne of unserved demand (lost sales)


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km."""
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * asin(sqrt(a))


def road_km(a, b):
    return ROAD_FACTOR * haversine_km(a.lat, a.lon, b.lat, b.lon)


@dataclass
class Network:
    plants: pd.DataFrame
    dcs: pd.DataFrame
    customers: pd.DataFrame
    dist_pd: dict = field(default_factory=dict)   # (plant, dc)  -> km
    dist_dc: dict = field(default_factory=dict)   # (dc, cust)   -> km

    @property
    def P(self): return list(self.plants.name)
    @property
    def D(self): return list(self.dcs.name)
    @property
    def C(self): return list(self.customers.name)

    def lead_time_h(self, d, c):
        """Hours from DC dispatch to customer delivery."""
        return HANDLING_HOURS + self.dist_dc[d, c] / AVG_SPEED_KMH


def load_network(data_dir=DATA_DIR) -> Network:
    data_dir = Path(data_dir)
    plants = pd.read_csv(data_dir / "plants.csv")
    dcs = pd.read_csv(data_dir / "dcs.csv")
    cust = pd.read_csv(data_dir / "customers.csv")
    net = Network(plants, dcs, cust)
    for p in plants.itertuples():
        for d in dcs.itertuples():
            net.dist_pd[p.name, d.name] = road_km(p, d)
    for d in dcs.itertuples():
        for c in cust.itertuples():
            net.dist_dc[d.name, c.name] = road_km(d, c)
    return net
