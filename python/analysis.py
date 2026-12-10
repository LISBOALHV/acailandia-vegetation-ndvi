"""
Acailandia (MA): seasonality, drought response and trends of NDVI/EVI.

EN: Input = CSVs exported by gee/01_modis_ndvi_evi_by_landcover.js,
    placed in data/. Outputs tables and figures in results/.
PT: Entrada = CSVs exportados pelo gee/01_modis_ndvi_evi_by_landcover.js,
    colocados em data/. Saidas: tabelas e figuras em results/.

Steps / Etapas:
  1. Monthly series per land cover / Serie mensal por cobertura
  2. Seasonal metrics: amplitude, month of max and min
     Metricas sazonais: amplitude, mes de maximo e de minimo
  3. Anomalies (z-score per calendar month) and rainfall correlation
     with 0 to 3 month lags (Spearman)
     Anomalias (z por mes) e correlacao com a chuva, defasagem 0 a 3 meses
  4. Trend: Mann-Kendall (seasonal) + Sen's slope on the monthly series
     Tendencia: Mann-Kendall sazonal + inclinacao de Sen
  5. Breakpoints and seasonal change with BEAST (optional, Rbeast)
     Rupturas e mudanca sazonal com BEAST (opcional)

Usage / Uso:
    pip install -r requirements.txt
    python python/analysis.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymannkendall as mk
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

COVERS = ["forest", "pasture", "eucalyptus"]
COLORS = {"forest": "#1a7f37", "pasture": "#c9a227", "eucalyptus": "#e69f00"}


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    veg = pd.read_csv(DATA / "acailandia_mod13q1_by_cover.csv", parse_dates=["date"])
    veg = veg.dropna(subset=["ndvi"])
    veg["month"] = veg["date"].dt.to_period("M").dt.to_timestamp()
    monthly = (veg.groupby(["cover", "month"])[["ndvi", "evi"]]
               .mean().reset_index())
    rain = pd.read_csv(DATA / "acailandia_chirps_monthly.csv")
    rain["month"] = pd.to_datetime(rain["month"] + "-01")
    return monthly, rain


def seasonal_metrics(monthly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cover, g in monthly.groupby("cover"):
        clim = g.groupby(g["month"].dt.month)[["ndvi", "evi"]].mean()
        for idx in ["ndvi", "evi"]:
            rows.append({
                "cover": cover, "index": idx,
                "mean": clim[idx].mean(),
                "amplitude": clim[idx].max() - clim[idx].min(),
                "month_max": int(clim[idx].idxmax()),
                "month_min": int(clim[idx].idxmin()),
            })
    return pd.DataFrame(rows)


def anomalies(monthly: pd.DataFrame) -> pd.DataFrame:
    df = monthly.copy()
    df["cal_month"] = df["month"].dt.month
    for idx in ["ndvi", "evi"]:
        grp = df.groupby(["cover", "cal_month"])[idx]
        df[f"{idx}_z"] = (df[idx] - grp.transform("mean")) / grp.transform("std")
    return df


def rain_correlation(anom: pd.DataFrame, rain: pd.DataFrame) -> pd.DataFrame:
    rain = rain.copy()
    rain["cal_month"] = rain["month"].dt.month
    grp = rain.groupby("cal_month")["rain_mm"]
    rain["rain_z"] = (rain["rain_mm"] - grp.transform("mean")) / grp.transform("std")
    rows = []
    for cover in COVERS:
        g = anom[anom["cover"] == cover].set_index("month")
        for lag in range(0, 4):
            r = rain.set_index("month")["rain_z"].shift(lag)
            joined = g[["ndvi_z", "evi_z"]].join(r, how="inner").dropna()
            for idx in ["ndvi_z", "evi_z"]:
                rho, p = spearmanr(joined[idx], joined["rain_z"])
                rows.append({"cover": cover, "index": idx.replace("_z", ""),
                             "lag_months": lag, "spearman_rho": rho,
                             "p_value": p, "n": len(joined)})
    return pd.DataFrame(rows)


def trends(monthly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cover, g in monthly.groupby("cover"):
        g = g.set_index("month").asfreq("MS")
        for idx in ["ndvi", "evi"]:
            series = g[idx].interpolate(limit=2)
            res = mk.seasonal_test(series.dropna(), period=12)
            rows.append({
                "cover": cover, "index": idx, "trend": res.trend,
                "p_value": res.p, "tau": res.Tau,
                "sen_slope_per_year": res.slope,
                "sen_slope_per_decade": res.slope * 10,
            })
    return pd.DataFrame(rows)


def beast_breaks(monthly: pd.DataFrame) -> pd.DataFrame:
    try:
        import Rbeast as rb
    except ImportError:
        print("Rbeast not installed, skipping BEAST / Rbeast nao instalado, pulando BEAST")
        return pd.DataFrame()
    rows = []
    for cover, g in monthly.groupby("cover"):
        g = g.set_index("month").asfreq("MS")
        y = g["ndvi"].interpolate(limit=2).to_numpy()
        t0 = g.index[0].year + (g.index[0].month - 1) / 12
        o = rb.beast(y, start=t0, deltat=1 / 12, period=1.0, quiet=True, print_progress=False)
        ncp = int(np.round(np.ravel(o.trend.ncp_mode)[0]))
        cps = np.ravel(o.trend.cp)
        probs = np.ravel(o.trend.cpPr)
        for k in range(ncp):
            rows.append({"cover": cover, "component": "trend",
                         "breakpoint_year": float(cps[k]),
                         "probability": float(probs[k])})
    return pd.DataFrame(rows)


def plot_series(monthly: pd.DataFrame, rain: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), dpi=150, sharex=True,
                                   gridspec_kw={"height_ratios": [3, 1]})
    for cover in COVERS:
        g = monthly[monthly["cover"] == cover]
        ax1.plot(g["month"], g["ndvi"], lw=1, color=COLORS[cover], label=cover)
    ax1.set_ylabel("NDVI (MOD13Q1)")
    ax1.legend(frameon=False, ncol=3)
    ax1.grid(alpha=0.3)
    ax2.bar(rain["month"], rain["rain_mm"], width=25, color="#4a90d9")
    ax2.set_ylabel("Rain / Chuva (mm)")
    ax2.grid(alpha=0.3)
    fig.suptitle("Açailândia (MA): NDVI by land cover and CHIRPS rainfall, 2001-2024")
    fig.tight_layout()
    fig.savefig(OUT / "ndvi_series_rain.png")


def main() -> None:
    monthly, rain = load()
    seasonal_metrics(monthly).to_csv(OUT / "seasonal_metrics.csv", index=False)
    anom = anomalies(monthly)
    anom.to_csv(OUT / "monthly_anomalies.csv", index=False)
    rain_correlation(anom, rain).to_csv(OUT / "rain_correlation_lags.csv", index=False)
    trends(monthly).to_csv(OUT / "trends_mann_kendall_sen.csv", index=False)
    beast = beast_breaks(monthly)
    if not beast.empty:
        beast.to_csv(OUT / "beast_breakpoints.csv", index=False)
    plot_series(monthly, rain)
    print(f"Done / Pronto: results in {OUT}")


if __name__ == "__main__":
    main()
