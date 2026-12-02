"""Expanded figures from canonical computed research artifacts."""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.stattools import acf
import matplotlib.pyplot as plt

from .generate import canvas, save, qq, NAVY, BLUE, CYAN, ORANGE
from ..config import ROOT
from ..diagnostics import wilson


def extension_figures(prices, common, log, forecasts, results, cfg):
    e, setting = results["extensions"], cfg["research"]
    rng = np.random.default_rng(cfg["seed"] + 777)
    fig, ax = canvas(1, 3.3)
    horizon = np.linspace(1/252, 30, 500)
    for mu, sigma in [(0.08, 0.2), (0.08, 0.4), (0.04, 0.4), (0.12, 0.2)]:
        ax[0].plot(horizon, stats.norm.cdf((mu-sigma**2/2)
                     * np.sqrt(horizon)/sigma),
                    label=f"Drift {100*mu:.0f}%, SD {100*sigma:.0f}%")
    ax[0].axhline(0.5, color=ORANGE, ls="--")
    ax[0].set(xlabel="Positive horizon (years)", ylabel="Probability of profit",
               ylim=(0, 1))
    ax[0].legend(ncol=2)
    save(fig, 29)

    fig, ax = canvas(1)
    rho = np.linspace(-1, 1, 201)
    for sigma in [0.1, 0.2, 0.3]:
        ax[0].plot(rho, 100*sigma**2*(1-rho)/4,
                    label=f"Constituent SD {100*sigma:.0f}%")
    ax[0].set(xlabel="Correlation", ylabel="Excess log growth (pp/year)")
    ax[0].legend()
    save(fig, 30)

    fig, ax = canvas(1)
    k = np.array([2, 3, 4, 5])
    observed = np.array([results["tails"][str(v)]["observed"] for v in k])
    expected = np.array([results["tails"][str(v)]["normal_expected"]
                         for v in k])
    ax[0].scatter(k-0.07, observed, label="Observed", color=NAVY, zorder=3)
    ax[0].scatter(k+0.07, expected, marker="s", color=ORANGE,
                    label="Fitted-normal expected", zorder=3)
    for threshold, count, reference in zip(k, observed, expected):
        ax[0].plot([threshold-0.07, threshold+0.07], [count, reference],
                    color=BLUE, alpha=0.4)
        if count:
            ax[0].annotate(str(count), (threshold-0.07, count),
                            xytext=(-6, 8), textcoords="offset points")
        ax[0].annotate(f"{reference:.4g}", (threshold+0.07, reference),
                        xytext=(9, -3), textcoords="offset points")
    ax[0].set(yscale="log", xticks=k, xlim=(1.6, 5.6),
               xlabel="Absolute standardised log-return threshold",
               ylabel="Exceedance count (log scale)")
    ax[0].legend()
    save(fig, 31)

    fig, ax = canvas(2, 3.4)
    sigma = 100*np.asarray(setting["mixture_sigmas"])
    x = np.linspace(-8, 8, 1601)
    density = np.mean([stats.norm.pdf(x, scale=s) for s in sigma], axis=0)
    for axis in ax:
        axis.plot(x, density, color=NAVY, label="Equal-weight mixture")
        axis.plot(x, stats.norm.pdf(x, scale=np.sqrt(np.mean(sigma**2))),
                   color=ORANGE, ls="--", label="Matched Gaussian")
        for s in sigma:
            axis.plot(x, stats.norm.pdf(x, scale=s), ls=":", lw=0.8,
                      label=f"Conditional SD {s:g}%")
        axis.set(xlabel="Synthetic return (%)", ylabel="Density per pp")
    ax[0].set_xlim(-4, 4)
    ax[0].legend(fontsize=7)
    ax[1].set(yscale="log", ylim=(1e-5, 1))
    save(fig, 32)

    fig, ax = canvas(2, 3.7)
    names = sorted({r["model"] for r in e["score_intervals"]})
    for axis, metric in zip(ax, ["qlike", "log_score"]):
        for shift, block in zip([-0.2, 0, 0.2], cfg["bootstrap_blocks"]):
            rows = [next(v for v in e["score_intervals"]
                         if v["metric"] == metric and v["model"] == name
                         and v["block"] == block) for name in names]
            means = np.array([v["mean"] for v in rows])
            limits = np.array([v["interval"] for v in rows])
            # Percentile intervals need not contain the original point estimate.
            ys = np.arange(len(names)) + shift
            axis.hlines(ys, limits[:, 0], limits[:, 1], lw=1.5,
                        label=f"Block {block}")
            axis.scatter(means, ys, s=12)
        axis.axvline(0, color=ORANGE, ls="--")
        axis.set(yticks=np.arange(len(names)), yticklabels=names,
                 xlabel="Improvement over historical baseline",
                 title="QLIKE reduction" if metric == "qlike" else
                 "Log-score increase")
    ax[0].legend(fontsize=7)
    save(fig, 33)

    fig, ax = canvas()
    for axis, c in zip(ax, [0.95, 0.99]):
        names = ["Historical", "Normal", "GARCH t", "GJR t"]
        for pos, name in enumerate(names):
            row = next(v for v in e["backtests"] if v["confidence"] == c
                       and v["method"] == name)
            lower, upper = wilson(row["hits"], row["n"])
            rate = row["hits"] / row["n"]
            axis.errorbar(100*rate, pos, xerr=[[100*(rate-lower)],
                           [100*(upper-rate)]], fmt="o", capsize=3)
        axis.axvline(100*(1-c), color=ORANGE, ls="--")
        axis.set(yticks=range(len(names)), yticklabels=names,
                 xlabel="Breach rate (%)", title=f"{100*c:.0f}% VaR")
    save(fig, 34)

    # Two empirical fingerprint pages, with every panel drawn from frozen data.
    z = (log - log.mean()) / log.std(ddof=1)
    fig, axes = plt.subplots(2, 2, figsize=(7.1, 4.8), layout="constrained")
    axes[0, 0].hist(z, bins=80, density=True, alpha=0.5)
    grid = np.linspace(-6, 6, 300)
    axes[0, 0].plot(grid, stats.norm.pdf(grid), color=ORANGE)
    axes[0, 0].set(xlim=(-6, 6), xlabel="Log return (sample SD)",
                    ylabel="Density", title="Marginal shape")
    axes[0, 1].plot(log.index, 100*log, lw=0.45)
    axes[0, 1].set(ylabel="Log return (%)", title="Clustered magnitude")
    for q in setting["powers"]:
        values = acf(np.abs(log)**q, nlags=100, fft=True)[1:]
        axes[1, 0].plot(np.arange(1, 101), values, label=f"q={q:g}")
    axes[1, 0].set(xlabel="Observation lag", ylabel="ACF", title="Persistence")
    axes[1, 0].legend(fontsize=7)
    for h in [1, 5, 21]:
        values = log.to_numpy()[:len(log)//h*h].reshape(-1, h).sum(1)
        values = (values-values.mean())/values.std(ddof=1)
        theoretical = stats.norm.ppf((np.arange(len(values))+0.5)/len(values))
        axes[1, 1].plot(theoretical, np.sort(values), label=f"h={h}", lw=0.8)
    axes[1, 1].plot([-4, 4], [-4, 4], color=ORANGE, ls="--")
    axes[1, 1].set(xlabel="Normal quantile", ylabel="Sample quantile (SD)",
                    title="Horizon shape")
    axes[1, 1].legend(fontsize=7)
    save(fig, 35)

    fig, axes = plt.subplots(2, 2, figsize=(7.1, 4.8), layout="constrained")
    rows = results["asymmetry"]
    for sign, shift in [("negative", -0.16), ("positive", 0.16)]:
        axes[0, 0].bar(np.arange(3)+shift,
                       [100*v[sign]["mean"] for v in rows], 0.3, label=sign)
    axes[0, 0].set(xticks=range(3), xticklabels=["0–1", "1–2", "2+"],
                    xlabel="Lagged-scale shock bin", ylabel="Next |r| (%)",
                    title="Signed-shock association")
    axes[0, 0].legend(fontsize=7)
    comparison = cfg["comparison_asset"]
    axes[0, 1].plot(common.index,
                    common[cfg["benchmark"]].rolling(60).corr(
                        common[comparison]))
    axes[0, 1].set(ylabel="Rolling correlation", title="Changing dependence")
    axes[1, 0].semilogy([2, 3, 4, 5], observed, "o-", label="Observed")
    axes[1, 0].semilogy([2, 3, 4, 5], expected, "s--", label="Normal expected")
    axes[1, 0].set(xlabel="Absolute threshold (SD)", ylabel="Count",
                    title="Finite-threshold extremes")
    axes[1, 0].legend(fontsize=7)
    levels = prices[cfg["benchmark"]]
    axes[1, 1].fill_between(levels.index, 100*(levels/levels.cummax()-1), 0)
    axes[1, 1].set(ylabel="Drawdown (%)", title="Path risk")
    save(fig, 36)

    fig, axes = plt.subplots(1, 4, figsize=(7.1, 4.4), layout="constrained")
    assets = list(e["dashboard"])
    for axis, key, title, colour in zip(axes,
            ["excess", "tail3", "abs_acf1", "monthly_excess"],
            ["Daily excess", ">3 SD (%)", "|r| ACF(1)", "Monthly excess"],
            ["Blues", "Oranges", "Blues", "Oranges"]):
        values = np.array([e["dashboard"][asset][key] for asset in assets])
        if key == "tail3":
            values *= 100
        axis.imshow(values[:, None], aspect="auto", cmap=colour)
        axis.grid(False)
        for i, value in enumerate(values):
            text = "white" if value > (values.min()+values.max())/2 else NAVY
            axis.text(0, i, f"{value:.2f}", ha="center", va="center",
                      fontsize=8, color=text)
        axis.set(yticks=range(len(assets)), yticklabels=assets if
                 axis == axes[0] else [], xticks=[], title=title)
    save(fig, 37)

    fig, ax = canvas()
    masses = e["central_mass"]
    for name in ["empirical", "normal", "unit_t"]:
        ax[0].plot([float(k) for k in masses],
                    [100*v[name] for v in masses.values()], "o-", label=name)
        ax[1].plot(range(len(e["mass_bins"])),
                    [100*v[name] for v in e["mass_bins"]], "o-", label=name)
    ax[0].set(xlabel="Central half-width (sample SD)", ylabel="Probability (%)")
    ax[1].set(xticks=range(6), xticklabels=["0–.25", ".25–.5", ".5–1",
               "1–2", "2–3", "3+"], xlabel="Disjoint |z| bin",
               ylabel="Probability (%)")
    ax[0].legend(fontsize=7)
    save(fig, 38)

    fig, ax = canvas(3, 3.6)
    all_max = max(max(v[1:]) for row in e["long_acfs"].values()
                  for v in row.values())
    all_min = min(min(v[1:]) for row in e["long_acfs"].values()
                  for v in row.values())
    for axis, (asset, values) in zip(ax, e["long_acfs"].items()):
        for q in setting["powers"]:
            axis.plot(range(1, setting["long_lags"]+1), values[str(q)][1:],
                       label=f"q={q:g}")
        axis.plot(range(1, setting["long_lags"]+1), values["half1"][1:],
                   color="gray", ls=":", lw=0.6, label="|r| first half")
        axis.plot(range(1, setting["long_lags"]+1), values["half2"][1:],
                   color=ORANGE, ls=":", lw=0.6, label="|r| second half")
        axis.set(title=asset, xlabel="Observation lag", ylabel="ACF",
                 ylim=(min(-0.05, all_min-0.03), all_max+0.05))
    ax[0].legend(fontsize=6)
    save(fig, 39)

    fig, ax = canvas(1)
    h = np.array([int(k) for k in e["offsets"]])
    zero = np.array([v["offset_zero"] for v in e["offsets"].values()])
    lower = np.array([v["min"] for v in e["offsets"].values()])
    upper = np.array([v["max"] for v in e["offsets"].values()])
    ax[0].fill_between(h, lower, upper, alpha=0.25,
                        label="Starting-offset range")
    ax[0].plot(h, zero, "o-", label="Offset zero")
    ax[0].axhline(1, color=ORANGE, ls="--")
    ax[0].set(xlabel="Observations per sum", ylabel="Variance ratio")
    ax[0].legend(fontsize=7)
    save(fig, 40)

    fig, ax = canvas()
    sessions = pd.read_csv(ROOT / "outputs/sessions.csv", parse_dates=[0])
    sessions = sessions.loc[sessions.clean]
    for name in ["overnight", "intraday"]:
        ax[0].hist(100*sessions[name], bins=80, histtype="step", density=True,
                    label=name, linewidth=1.2)
        ax[1].bar(np.arange(2)[["overnight", "intraday"].index(name)],
                   100*sessions[name].mean(), label=name)
    ax[0].set(xlim=(-5, 5), xlabel="Clean-date log return (%)",
               ylabel="Density per pp")
    ax[0].legend(fontsize=7)
    ax[1].set(xticks=range(2), xticklabels=["Overnight", "Intraday"],
               ylabel="Mean log increment (%)")
    save(fig, 41)

    fig, ax = canvas()
    for name in ["gain", "loss"]:
        row = e["passage"][name]
        axis_x = np.arange(1, setting["passage_horizon"]+1)
        ax[0].plot(axis_x, 100*np.asarray(row["cdf"]), label=name)
        ax[1].plot(axis_x, row["at_risk"], label=name)
    ax[0].set(xlabel="Benchmark observations since origin",
               ylabel="Estimated cumulative passage (%)")
    ax[1].set(xlabel="Benchmark observations since origin",
               ylabel="Observed origins still at risk")
    ax[0].legend()
    ax[1].legend()
    save(fig, 42)

    fig, ax = canvas()
    for name in ["Historical", "IID t", "GARCH t", "GJR t"]:
        pit = np.sort(forecasts.loc[forecasts.model == name, "pit"])
        theoretical = (np.arange(len(pit))+0.5)/len(pit)
        ax[0].plot(theoretical, pit, label=name, lw=1)
        normal_scores = stats.norm.ppf(np.clip(pit, 1e-12, 1-1e-12))
        ax[1].plot(stats.norm.ppf(theoretical), normal_scores, label=name)
    ax[0].plot([0, 1], [0, 1], color=ORANGE, ls="--")
    ax[1].plot([-4, 4], [-4, 4], color=ORANGE, ls="--")
    ax[0].set(xlabel="Uniform quantile", ylabel="PIT quantile")
    ax[1].set(xlabel="Normal quantile", ylabel="Normal-score PIT quantile")
    ax[0].legend(fontsize=7)
    save(fig, 43)

    fig, axes = plt.subplots(2, 1, figsize=(7.1, 4.5), sharex=True,
                             layout="constrained")
    risk = pd.read_csv(ROOT / "outputs/risk_forecasts.csv", parse_dates=[0])
    for axis, c in zip(axes, [0.95, 0.99]):
        group = risk.loc[(risk.method == "GARCH t") & (risk.confidence == c)]
        axis.plot(group.Date, 100*group.loss, color=BLUE, lw=0.5,
                  label="Realised simple loss")
        axis.plot(group.Date, 100*group["var"], color=ORANGE, lw=0.9,
                  label=f"{100*c:.0f}% causal VaR")
        hits = group.loc[group.hit]
        axis.scatter(hits.Date, 100*hits.loss, s=9, color=NAVY,
                     label="Breaches", zorder=4)
        axis.set_ylabel("Simple loss (%)")
        axis.legend(ncol=3, fontsize=7)
    save(fig, 44)

    fig, ax = canvas(1)
    gammas = [float(k) for k in e["certainty_equivalents"]]
    for name in ["narrow", "wide"]:
        values = [v[name] for v in e["certainty_equivalents"].values()]
        ax[0].plot(gammas, values,
                    "o-", label=name)
    ax[0].set(xlabel="CRRA risk-aversion coefficient",
               ylabel="Certainty equivalent")
    ax[0].legend()
    save(fig, 45)

    fig, ax = canvas()
    measures = np.load(ROOT / "outputs/measure_paths.npz")
    for name in ["physical", "neutral"]:
        ax[0].hist(measures[name], bins=100, histtype="step", density=True,
                    label=name, linewidth=1.2)
    ax[0].set(xlabel="One-year ex-dividend price", ylabel="Density")
    ax[0].legend()
    price = e["measures"]
    ax[1].errorbar(["Q Monte Carlo"], [price["call_mc"]],
                    yerr=[1.96*price["call_se"]], fmt="o", capsize=5)
    ax[1].axhline(price["call_analytical"], color=ORANGE,
                  label="Analytical Q price")
    ax[1].set_ylabel("European call value (currency units)")
    ax[1].legend(fontsize=7)
    save(fig, 46)

    fig, ax = canvas()
    paths = np.load(ROOT / "outputs/portfolio_paths.npz")
    for name in paths.files:
        path = paths[name]
        ax[0].plot(range(len(path)), path, label=name)
        ax[1].plot(range(len(path)), 100*(path/np.maximum.accumulate(path)-1),
                    label=name)
    ax[0].set(xlabel="Common-sample observation", ylabel="Wealth (initial = 1)")
    ax[1].set(xlabel="Common-sample observation", ylabel="Drawdown (%)")
    ax[0].legend(fontsize=7)
    save(fig, 47)

    fig, ax = canvas()
    mix = np.load(ROOT / "outputs/mixture.npz")
    for name in ["iid", "clustered"]:
        ax[0].plot(range(1000), 100*mix[name][:1000], lw=0.5, label=name)
    ax[0].set(xlabel="Synthetic observation", ylabel="Return (%)")
    ax[0].legend(fontsize=7)
    for name in mix.files:
        ax[1].plot(range(1, 101), acf(np.abs(mix[name]), nlags=100)[1:],
                    label=name)
    ax[1].set(xlabel="Simulation lag", ylabel="Absolute-return ACF")
    ax[1].legend(fontsize=7)
    save(fig, 48)

    fig, ax = canvas(1)
    constants = np.array([0.001, 0, -0.001])
    for r in constants:
        ax[0].plot(range(253), 100*(1+r)**np.arange(253),
                    label=f"Daily {100*r:+.1f}%")
    ax[0].set(xlabel="Deterministic periods", ylabel="Wealth (initial = 100)")
    ax[0].legend()
    save(fig, 49)
