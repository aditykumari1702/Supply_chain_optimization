"""Matplotlib visualisations (saved as PNG)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"production": "#4C72B0", "inbound": "#DD8452", "outbound": "#55A868",
          "handling": "#C44E52", "fixed": "#8172B3", "penalty": "#937860"}


def plot_network(net, result, path):
    fig, ax = plt.subplots(figsize=(8, 8))
    pl, dc, cu = (net.plants.set_index("name"), net.dcs.set_index("name"), net.customers.set_index("name"))
    for p, d, f in result["flows_in"]:
        ax.plot([pl.loc[p, "lon"], dc.loc[d, "lon"]], [pl.loc[p, "lat"], dc.loc[d, "lat"]],
                color="#DD8452", lw=0.5 + f / 800, alpha=0.8, zorder=1)
    for d, c, f in result["flows_out"]:
        ax.plot([dc.loc[d, "lon"], cu.loc[c, "lon"]], [dc.loc[d, "lat"], cu.loc[c, "lat"]],
                color="#55A868", lw=0.4 + f / 900, alpha=0.7, zorder=1)
    ax.scatter(cu.lon, cu.lat, s=cu.demand_t / 8, c="#999999", edgecolor="k", zorder=2, label="Customer (size = demand)")
    ax.scatter(pl.lon, pl.lat, marker="s", s=170, c="#4C72B0", edgecolor="k", zorder=3, label="Plant")
    opened = dc.loc[result["open_dcs"]]
    closed = dc.drop(result["open_dcs"])
    ax.scatter(opened.lon, opened.lat, marker="^", s=230, c="#C44E52", edgecolor="k", zorder=3, label="Open DC")
    ax.scatter(closed.lon, closed.lat, marker="^", s=170, facecolors="none", edgecolor="#C44E52", zorder=3, label="Closed DC")
    for df in (pl, dc, cu):
        for n, r in df.iterrows():
            ax.annotate(n, (r.lon, r.lat), xytext=(4, 4), textcoords="offset points", fontsize=7)
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.set_title(f"Optimal network - {result['scenario']}")
    ax.legend(loc="lower right", fontsize=8); ax.grid(alpha=0.2)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def plot_cost_breakdown(summary, path):
    keys = [("Production", "production"), ("Inbound", "inbound"), ("Outbound", "outbound"),
            ("Handling", "handling"), ("DC fixed", "fixed"), ("Unmet penalty", "penalty")]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    # production dominates, so show only the network-driven cost (excl. production) for clarity
    bottom = [0] * len(summary)
    for col, k in keys[1:5]:   # penalty omitted: it would dwarf the real costs
        ax.bar(summary["Scenario"], summary[col], bottom=bottom, label=col, color=COLORS[k])
        bottom = [b + v for b, v in zip(bottom, summary[col])]
    for i, (b, sl) in enumerate(zip(bottom, summary["Service level %"])):
        ax.text(i, b + 6, f"{sl:.0f}% served", ha="center", fontsize=8)
    ax.set_ylabel("Logistics cost excl. production & penalty (Rs lakh/month)")
    ax.set_title("Cost structure by scenario")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def plot_sweep(sweep, path):
    fig, ax1 = plt.subplots(figsize=(8, 4.8))
    ax1.plot(sweep.max_lead_time_h, sweep.total_cost_lakh, "o-", color="#4C72B0")
    ax1.set_xlabel("Maximum delivery lead time promised (hours)")
    ax1.set_ylabel("Total monthly cost (Rs lakh)", color="#4C72B0")
    ax2 = ax1.twinx()
    ax2.step(sweep.max_lead_time_h, sweep.n_open, "s--", color="#C44E52", where="mid")
    ax2.set_ylabel("DCs opened", color="#C44E52"); ax2.set_ylim(0, 7)
    ax1.set_xticks(sweep.max_lead_time_h)
    for h, c, sl in zip(sweep.max_lead_time_h, sweep.total_cost_lakh, sweep.service_level):
        if sl < 99.9: ax1.annotate(f'{sl:.0f}% served', (h, c), xytext=(6, 6), textcoords='offset points', fontsize=8)
    ax1.set_title("Cost of speed: service promise vs cost and network footprint\n(cost at <=20h includes lost-sales penalty)")
    ax1.grid(alpha=0.3); fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def plot_utilisation(net, result, path):
    dcs = net.dcs.set_index("name")
    thru = {d: 0.0 for d in net.D}
    for d, c, f in result["flows_out"]: thru[d] += f
    names = [d for d in net.D if thru[d] > 0]
    util = [100 * thru[d] / dcs.loc[d, "capacity_t"] for d in names]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(names, util, color="#55A868")
    for i, u in enumerate(util): ax.text(i, u + 1, f"{u:.0f}%", ha="center", fontsize=9)
    ax.set_ylim(0, 110); ax.set_ylabel("Capacity utilisation (%)")
    ax.set_title("DC utilisation - baseline"); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)
