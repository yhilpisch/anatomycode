"""Twenty-eight figures from the same frozen results contract as the text."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
from scipy import stats
from statsmodels.tsa.stattools import acf

from ..config import ROOT
from ..diagnostics import hill
from ..returns import absorbing_leverage, drawdown, wealth
from ..risk import historical_risk, performance

NAVY, BLUE, CYAN = "#001F5B", "#3477B8", "#55AFC1"
ORANGE = "#B86A36"
COLORS = [NAVY, BLUE, CYAN, ORANGE]


def canvas(n: int=2, height: float=3.1):
    fig, axes = plt.subplots(1, n, figsize=(7.1, height), squeeze=False,
                             layout="constrained")
    return fig, axes[0]


def save(fig, number: int):
    for axis in fig.axes:
        converter = axis.xaxis.get_converter() if \
            hasattr(axis.xaxis, "get_converter") else axis.xaxis.converter
        if converter and type(converter).__module__ == "matplotlib.dates":
            locator = mdates.AutoDateLocator(minticks=3, maxticks=5)
            axis.xaxis.set_major_locator(locator)
            axis.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    folder = ROOT / "figures"
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / f"fig{number:02d}.pdf",
                metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def qq(ax, x, label=None, standardise: bool=True):
    sample = np.sort(np.asarray(x))
    if standardise:
        sample = (sample - sample.mean()) / sample.std(ddof=1)
    theoretical = stats.norm.ppf((np.arange(len(sample)) + 0.5) / len(sample))
    ax.plot(theoretical, sample, ".", ms=2, label=label)
    ax.plot([-4, 4], [-4, 4], color=ORANGE, lw=1)
    ax.set(xlabel="Normal quantile (SD units)",
           ylabel="Standardised sample quantile")


def build_figures(prices, common, log, forecasts, results, cfg):
    plt.style.use("seaborn-v0_8")
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 9,
                         "axes.labelsize": 9, "axes.titlesize": 10,
                         "axes.prop_cycle": plt.cycler(color=COLORS),
                         "legend.fontsize": 8, "lines.linewidth": 1.1,
                         "pdf.fonttype": 42})
    rng = np.random.default_rng(cfg["seed"])
    bench, ann = cfg["benchmark"], cfg["annualisation"]
    comparison = cfg["comparison_asset"]
    x = log.to_numpy()
    z = (x - x.mean()) / x.std(ddof=1)
    fig, ax = canvas(1)
    t = np.arange(11)
    price = 100 * 1.04 ** t
    total = 100 * 1.07 ** t
    ax[0].plot(t, price, label="Price: 4% per period")
    ax[0].plot(t, total, label="Reinvested wealth: 7% per period")
    ax[0].set(xlabel="Synthetic period", ylabel="Index (initial = 100)")
    ax[0].legend()
    save(fig, 1)

    fig, ax = canvas()
    grid = np.linspace(-0.95, 1, 400)
    ax[0].plot(100 * grid, 100 * np.log1p(grid), label="Exact log return")
    ax[0].plot(100 * grid, 100 * grid, label="Linear approximation")
    ax[0].set(xlabel="Simple return (%)", ylabel="Log return (%)")
    ax[0].legend()
    small = np.linspace(-0.2, 0.2, 300)
    ax[1].plot(100 * small, 100 * (small - np.log1p(small)))
    ax[1].set(xlabel="Simple return (%)", ylabel="Simple minus log (pp)")
    save(fig, 2)

    fig, ax = canvas()
    for axis, maximum in zip(ax, [0.5, 0.95]):
        loss = np.linspace(0, maximum, 400)
        axis.plot(100 * loss, 100 * loss / (1 - loss))
        axis.set(xlabel="Loss (%)", ylabel="Recovery gain (%)")
    for loss in [0.5, 0.75, 0.9]:
        gain = loss / (1-loss)
        ax[1].plot(100*loss, 100*gain, "o", color=ORANGE)
        ax[1].annotate(f"{100*loss:.0f}% / {100*gain:.0f}%",
                        (100*loss, 100*gain), xytext=(-65, 10),
                        textcoords="offset points", fontsize=7)
    save(fig, 3)

    fig, ax = canvas()
    bets = rng.choice([0.5, 1.5], (10000, 101))
    paths = np.cumprod(bets, axis=1)
    ax[0].plot(paths.mean(axis=0), label="Monte Carlo mean")
    ax[0].plot(np.median(paths, axis=0), label="Monte Carlo median")
    ax[0].axhline(1, color=ORANGE, label="Theoretical mean")
    periods = np.arange(1, paths.shape[1]+1)
    wins = stats.binom.ppf(0.5, periods, 0.5)
    median = np.exp(wins*np.log(1.5)+(periods-wins)*np.log(0.5))
    ax[0].plot(periods-1, median, color=CYAN, ls="--",
                label="Theoretical lower median")
    ax[0].set(xlabel="IID bets", ylabel="Wealth (initial = 1)", yscale="log")
    ax[0].legend(fontsize=7)
    ax[1].hist(np.log(paths[:, -1]), bins=50, density=True)
    ax[1].set(xlabel="Terminal log wealth", ylabel="Density")
    save(fig, 4)

    fig, ax = canvas()
    spread = np.linspace(0, 0.4, 200)
    growth = 0.5 * np.log1p(0.01 + spread)
    growth += 0.5 * np.log1p(0.01 - spread)
    ax[0].plot(100 * spread, 100 * np.expm1(growth), label="Exact geometric")
    ax[0].axhline(1, color=ORANGE, label="Fixed arithmetic mean")
    ax[0].set(xlabel="Two-state SD (%)", ylabel="Per-period return (%)")
    ax[0].legend()
    ax[1].plot(100 * spread, 100 * growth, label="Exact mean log")
    ax[1].plot(100 * spread, 100 * (0.01 - spread ** 2 / 2),
               label="Small-return approximation")
    ax[1].set(xlabel="Two-state SD (%)", ylabel="Log growth (%)")
    ax[1].legend()
    save(fig, 5)

    fig, ax = canvas()
    for axis, moves, title in zip(ax,
                                  [np.full(40, 0.01),
                                   np.tile([0.1, -0.1], 20)],
                                  ["Trending", "Alternating"]):
        axis.plot(wealth(moves, 1), label="Underlying")
        axis.plot(absorbing_leverage(moves, 2), label="Daily reset 2x")
        axis.set(xlabel="Synthetic period", ylabel="Wealth (initial = 1)",
                 title=title)
        axis.legend()
    save(fig, 6)

    fig, axes = plt.subplots(2, 1, figsize=(7.1, 4), sharex=True,
                             layout="constrained")
    levels = prices[bench].dropna()
    axes[0].plot(levels.index, 100 * levels / levels.iloc[0])
    axes[0].set_ylabel("Wealth index (100 at start)")
    dd = 100 * (levels / levels.cummax() - 1)
    axes[1].fill_between(dd.index, dd, 0, color=BLUE)
    axes[1].set_ylabel("Drawdown (%)")
    axes[1].set_xlabel("Provider EOD date")
    for i, episode in enumerate(results["extensions"]["drawdown_episodes"][:3]):
        date = levels.index[levels.index.get_loc(episode["trough"])]
        depth = -100*episode["magnitude"]
        axes[1].annotate(f"{date.year}: {depth:.1f}%", (date, depth),
                         xytext=(10, 20+i*8), textcoords="offset points",
                         arrowprops={"arrowstyle": "-", "color": NAVY},
                         fontsize=7)
    save(fig, 7)

    fig, ax = canvas()
    for axis, maximum in zip(ax, [3, 8]):
        grid = np.linspace(-maximum, maximum, 1000)
        axis.plot(grid, stats.norm.pdf(grid), label="Normal")
        scale = np.sqrt(3 / 5)
        axis.plot(grid, stats.t.pdf(grid / scale, 5) / scale,
                  label="Standardised t(5)")
        axis.set(xlabel="Return (SD units)", ylabel="Density")
        if maximum == 8:
            axis.set_yscale("log")
            axis.set_ylim(1e-7, 1)
        axis.legend()
    save(fig, 8)

    fig, ax = canvas()
    dt, mu, sigma = 1 / 252, 0.08, 0.2
    shocks = rng.standard_normal((20000, 252))
    increments = (mu - sigma ** 2 / 2) * dt + sigma * np.sqrt(dt) * shocks
    gbm = 100 * np.exp(np.cumsum(increments, axis=1))
    terminal = gbm[:, -1]
    expected = 100 * np.exp(mu)
    standard_error = terminal.std(ddof=1) / np.sqrt(len(terminal))
    if abs(terminal.mean() - expected) > 5 * standard_error:
        raise AssertionError("GBM mean outside predeclared 5-SE tolerance")
    (ROOT / "outputs/gbm_validation.json").write_text(json.dumps({
        "n": len(terminal), "mean": float(terminal.mean()),
        "theoretical_mean": float(expected), "mc_se": float(standard_error),
        "median": float(np.median(terminal)),
        "theoretical_median": float(100 * np.exp(mu - sigma ** 2 / 2)),
    }, indent=2) + "\n")
    ax[0].plot(np.arange(1, 253) / 252, gbm[:20].T, lw=0.6)
    ax[0].set(xlabel="Years", ylabel="Synthetic wealth (initial = 100)")
    ax[1].hist(terminal, bins=70, density=True)
    ax[1].axvline(expected, color=ORANGE, label="Theoretical mean")
    ax[1].axvline(100 * np.exp(mu - sigma ** 2 / 2), color=CYAN,
                  label="Theoretical median")
    ax[1].set(xlabel="Terminal wealth", ylabel="Density")
    ax[1].legend()
    save(fig, 9)

    fig, ax = canvas()
    for n in [252, 1260, 5040]:
        means = rng.normal(0.0003, 0.01 / np.sqrt(n), 10000)
        ax[0].hist(100 * means, bins=70, density=True, histtype="step",
                    label=f"n={n} ({n/252:g} years)")
    ax[0].axvline(0.03, color=ORANGE)
    ax[0].set(xlabel="Estimated daily mean (%)", ylabel="Density")
    ax[0].legend()
    ngrid = np.arange(50, 6000)
    ax[1].plot(ngrid, 100 * 1.96 * 0.01 / np.sqrt(ngrid))
    ax[1].set(xlabel="IID observations", ylabel="95% half-width (pp)")
    save(fig, 10)

    fig, axes = plt.subplots(2, 2, figsize=(7.1, 4.5),
                             layout="constrained")
    axes[0, 0].plot(levels.index, 100 * levels / levels.iloc[0])
    axes[0, 0].set_ylabel("Adjusted-close index (100)")
    axes[0, 1].plot(log.index, 100 * log, lw=0.5)
    axes[0, 1].set_ylabel("Log return (%)")
    axes[1, 0].plot(log.index, 100 * log.rolling(60).std() * np.sqrt(ann))
    axes[1, 0].set_ylabel("60-observation ann. SD (%)")
    axes[1, 1].hist(100 * x, bins=80, density=True)
    axes[1, 1].set(xlabel="Log return (%)", ylabel="Density")
    save(fig, 11)

    fig, ax = canvas()
    grid = np.linspace(-6, 6, 1000)
    nu, loc, scale = results["distribution"]["student"]
    for axis, limit in zip(ax, [1.5, 6]):
        axis.hist(100 * x, bins=100, density=True, alpha=0.25)
        axis.plot(grid, stats.norm.pdf(grid, 100 * x.mean(),
                                       100 * x.std(ddof=1)), label="Normal")
        axis.plot(grid, stats.t.pdf(grid, nu, 100 * loc, 100 * scale),
                  label="Fitted t")
        for bandwidth in [0.15, 0.3]:
            density = stats.gaussian_kde(100 * x, bw_method=bandwidth)
            axis.plot(grid, density(grid), lw=0.7,
                      label=f"KDE bandwidth {bandwidth}")
        axis.set(xlim=(-limit, limit), xlabel="Log return (%)",
                 ylabel="Density per percentage point")
    ax[0].legend(fontsize=7)
    save(fig, 12)

    fig, ax = canvas(1)
    qq(ax[0], x)
    save(fig, 13)

    fig, ax = canvas()
    for axis, sign, title in zip(
            ax, [-1, 1], ["Negative tail", "Positive tail"]):
        tail = np.sort(sign * z[sign * z > 0])
        ccdf = (np.arange(len(tail), 0, -1)) / len(z)
        axis.loglog(tail, ccdf, ".", ms=2, label="Empirical unconditional")
        positive = np.linspace(0.1, max(tail), 300)
        axis.loglog(positive, stats.norm.sf(positive), label="Normal")
        axis.set(xlabel="Tail magnitude (sample SD)",
                 ylabel="Unconditional exceedance", ylim=(0.3 / len(z), 1),
                 title=title)
        axis.legend()
    save(fig, 14)

    fig, ax = canvas(3)
    for axis, key, title in zip(ax, ["acf", "abs_acf", "sq_acf"],
                                ["Log returns", "Absolute log returns",
                                 "Squared log returns"]):
        values = results["dependence"][key][1:]
        axis.bar(np.arange(1, len(values) + 1), values)
        band = 1.96 / np.sqrt(len(x))
        axis.axhline(band, color=ORANGE, ls="--", lw=0.8)
        axis.axhline(-band, color=ORANGE, ls="--", lw=0.8)
        axis.set(xlabel="Observation lag", ylabel="Sample ACF", title=title)
    values = np.concatenate([np.asarray(results["dependence"][key][1:])
                             for key in ["acf", "abs_acf", "sq_acf"]])
    for axis in ax:
        axis.set_ylim(min(-0.05, values.min()-0.03), values.max()+0.03)
    save(fig, 15)

    import pandas as pd
    shuffled = pd.Series(rng.permutation(x), index=log.index)
    fig, axes = plt.subplots(2, 1, figsize=(7.1, 3.8), sharex=True,
                             layout="constrained")
    axes[0].plot(log.index, 100 * log, lw=0.5, label="Original")
    axes[0].plot(shuffled.index, 100 * shuffled, lw=0.4, alpha=0.5,
                  label="One shuffle")
    axes[0].set_ylabel("Log return (%)")
    axes[0].legend()
    for s, name in [(log, "Original"), (shuffled, "One shuffle")]:
        axes[1].plot(s.index, 100 * s.rolling(60).std() * np.sqrt(ann),
                     label=name)
    axes[1].set_ylabel("60-observation ann. SD (%)")
    axes[1].legend()
    save(fig, 16)

    fig, ax = canvas(1)
    lags = np.arange(1, 61)
    refs = np.array([acf(np.abs(rng.permutation(x)), nlags=60,
                         fft=True)[1:] for _ in range(200)])
    lo, hi = np.quantile(refs, [0.025, 0.975], axis=0)
    ax[0].fill_between(lags, lo, hi, color=CYAN, alpha=0.5,
                       label="Pointwise 95% shuffle reference")
    ax[0].plot(lags, acf(np.abs(x), nlags=60, fft=True)[1:],
                label="Absolute-return ACF")
    ax[0].set(xlabel="Observation lag", ylabel="Sample ACF")
    ax[0].legend()
    save(fig, 17)

    fig, ax = canvas(1)
    rows = results["asymmetry"]
    bins = np.arange(len(rows))
    for name, shift, color in [("negative", -0.18, NAVY),
                               ("positive", 0.18, CYAN)]:
        means = [100 * r[name]["mean"] for r in rows]
        errors = [196 * r[name]["se_iid"] for r in rows]
        bars = ax[0].bar(bins + shift, means, width=0.34, yerr=errors,
                         color=color, label=name)
        for bar, row in zip(bars, rows):
            ax[0].annotate(f"n={row[name]['n']}",
                           (bar.get_x() + bar.get_width() / 2,
                            bar.get_height()), xytext=(0, 13),
                           textcoords="offset points", ha="center",
                           fontsize=7)
    ax[0].set(xticks=bins, xticklabels=["0–1", "1–2", "2+"],
               xlabel="Shock magnitude / lagged 60-observation SD",
               ylabel="Next absolute log return (%)")
    ax[0].margins(y=0.4)
    ax[0].legend()
    save(fig, 18)

    fig, ax = canvas(3)
    horizon_limits = []
    for axis, (name, rule) in zip(ax, [("Daily", None),
                                       ("Weekly", "W-FRI"),
                                       ("Monthly", "ME")]):
        values = log if rule is None else log.resample(rule).sum()
        if rule:
            values = values.iloc[1:]
        standard = (values-values.mean())/values.std(ddof=1)
        horizon_limits.append(float(np.abs(standard).max()))
        qq(axis, values)
        axis.set_title(f"{name}, n={len(values)}")
    limit = max(horizon_limits)*1.05
    for axis in ax:
        axis.set(xlim=(-4, 4), ylim=(-limit, limit))
    save(fig, 19)

    fig, ax = canvas()
    hs = np.array([1, 5, 21, 63])
    sds, counts = [], []
    for h in hs:
        groups = x[:len(x) // h * h].reshape(-1, h).sum(axis=1)
        sds.append(100 * groups.std(ddof=1))
        counts.append(len(groups))
    ax[0].plot(hs, sds, "o-", label="Non-overlapping sums")
    ax[0].plot(hs, 100 * x.std(ddof=1) * np.sqrt(hs), label="Square-root rule")
    ax[0].set(xlabel="Observations per block", ylabel="Log-return SD (%)")
    ax[0].legend()
    ax[1].plot(hs, np.array(sds) ** 2 /
               (100 * x.std(ddof=1)) ** 2 / hs, "o-")
    ax[1].axhline(1, color=ORANGE)
    for h, count in zip(hs, counts):
        ax[1].annotate(f"n={count}", (h, np.array(sds)[list(hs).index(h)]
                       ** 2 / (100*x.std(ddof=1))**2 / h),
                       xytext=(0, 7), textcoords="offset points", fontsize=7)
    ax[1].set(xlabel="Observations per block", ylabel="Variance ratio")
    save(fig, 20)

    fig, ax = canvas()
    for axis, sign, title in zip(
            ax, [-1, 1], ["Negative tail", "Positive tail"]):
        tails = sign * x[sign * x > 0]
        ks = np.arange(10, min(250, len(tails) // 4))
        estimates = np.array([hill(tails, int(k)) for k in ks])
        axis.plot(ks, estimates)
        error = 1.96*estimates/np.sqrt(ks)
        axis.fill_between(ks, np.maximum(0, estimates-error), estimates+error,
                          color=CYAN, alpha=0.2,
                          label="IID Pareto reference")
        axis.axhline(3, color=ORANGE, ls="--", label="Reference 3")
        axis.set(xlabel="Largest observations retained (k)",
                 ylabel="Hill tail-index estimate", title=title)
        axis.legend()
    save(fig, 21)

    fig, ax = canvas()
    for asset in [bench, comparison]:
        axis_x = np.log1p(common[asset])
        ax[0].plot(axis_x.index, 100 * axis_x.rolling(60).std()
                    * np.sqrt(ann), label=asset)
    ax[0].set_ylabel("60-observation ann. SD (%)")
    ax[0].legend()
    ax[1].plot(common.index, common[bench].rolling(60).corr(common[comparison]))
    ax[1].set_ylabel("Rolling equity/bond correlation")
    save(fig, 22)

    fig, ax = canvas()
    ax[0].scatter(100 * common[bench], 100 * common[comparison], s=3, alpha=0.3)
    thresholds = common[[bench, comparison]].quantile(0.05) * 100
    ax[0].axvline(thresholds[bench], color=ORANGE)
    ax[0].axhline(thresholds[comparison], color=ORANGE)
    ax[0].set(xlabel=f"{bench} simple return (%)",
               ylabel=f"{comparison} simple return (%)")
    for name, dates in cfg["stress_windows"].items():
        select = common.loc[dates[0]:dates[1]]
        if len(select):
            ax[1].scatter(100 * select[bench], 100 * select[comparison],
                           s=8, alpha=0.5, label=name)
    ax[1].set(xlabel=f"{bench} simple return (%)",
               ylabel=f"{comparison} simple return (%)")
    ax[1].legend()
    save(fig, 23)

    fig, ax = canvas(1, 3.6)
    for i, (name, group) in enumerate(forecasts.groupby("model")):
        ax[0].plot(group.Date, 100 * np.sqrt(ann * group.variance),
                    label=name, alpha=0.85,
                    linestyle=["-", "--", "-.", ":", "-", "--"][i])
    scales = forecasts.pivot(index="Date", columns="model", values="variance")
    disagreement = np.sqrt(scales.max(axis=1)/scales.min(axis=1))
    peak = disagreement.idxmax()
    ax[0].axvline(peak, color=ORANGE, ls=":", lw=0.8)
    ax[0].set_title(f"Largest model SD ratio: {disagreement.max():.2f} "
                    f"on {peak.date()}", fontsize=9)
    ax[0].set(ylabel="Forecast annualised SD (%)", xlabel="Target EOD date")
    ax[0].legend(ncol=2)
    save(fig, 24)

    fig, ax = canvas()
    residual = forecasts.loc[forecasts.model == "GARCH t", "standardised"]
    qq(ax[0], residual, standardise=False)
    ax[0].set_title("t-GARCH residuals versus normal")
    ax[1].bar(np.arange(1, 21), acf(np.abs(residual), nlags=20,
                                   fft=True)[1:])
    ax[1].set(xlabel="Observation lag", ylabel="Absolute-residual ACF")
    save(fig, 25)

    fig, ax = canvas(1)
    train = log.loc[log.index < cfg["holdout_start"]]
    losses = -np.expm1(train)
    var, es = historical_risk(losses, 0.99)
    ax[0].hist(100 * losses, bins=100, density=True)
    ax[0].axvline(100 * var, color=ORANGE, label="Historical 99% VaR")
    ax[0].axvline(100 * es, color=CYAN, label="Historical 99% ES")
    ax[0].set(xlabel="One-period simple loss (%)", ylabel="Density")
    ax[0].set_yscale("log")
    ax[0].set_xlim(0, 105*losses.max())
    ax[0].legend()
    save(fig, 26)

    fig, ax = canvas()
    normal = rng.normal(size=2520)
    crash = rng.normal(size=2520) - 9 * (rng.random(2520) < 0.015)
    strategies = {}
    for name, raw in [("Symmetric", normal), ("Crash mixture", crash)]:
        moves = 0.0004 + 0.01 * (raw - raw.mean()) / raw.std(ddof=1)
        strategies[name] = performance(moves)
        ax[0].plot(wealth(moves, 1), label=name)
        ax[1].plot(100 * drawdown(moves), label=name)
    ax[0].set(xlabel="Synthetic observation", ylabel="Wealth (initial = 1)")
    ax[1].set(xlabel="Synthetic observation", ylabel="Drawdown (%)")
    ax[0].legend()
    save(fig, 27)
    (ROOT / "outputs/strategy_results.json").write_text(
        json.dumps(strategies, indent=2) + "\n")
    from ..build_examples import table
    table("strategies", ["Synthetic strategy", "Sharpe", "Sortino",
                         "CAGR (\\%)", "Max. DD (\\%)"],
          [[name, f"{v['sharpe']:.3f}", f"{v['sortino']:.3f}",
            f"{100*v['cagr']:.2f}", f"{100*v['max_drawdown']:.2f}"]
           for name, v in strategies.items()])

    fig, ax = canvas()
    p, b, trials, periods = 0.55, 1.0, 5000, 500
    fractions = np.linspace(0, 0.5, 501)
    growth = p * np.log1p(b * fractions) + (1 - p) * np.log1p(-fractions)
    ax[0].plot(fractions, 100 * growth)
    ax[0].axvline(0.1, color=ORANGE, label="Full Kelly = 0.10")
    ax[0].set(xlabel="Wealth fraction at risk",
               ylabel="Expected log growth (%)")
    ax[0].legend()
    wins = rng.random((trials, periods)) < p
    rows = []
    terminal_samples = []
    for fraction in [0.05, 0.1, 0.25]:
        path = np.cumprod(np.where(wins, 1 + fraction, 1 - fraction), axis=1)
        peak = np.maximum.accumulate(np.c_[np.ones(trials), path], axis=1)
        mdd = 1 - (np.c_[np.ones(trials), path] / peak).min(axis=1)
        ruined = (path <= 0.1).any(axis=1)
        # Stop at the threshold and retain liquidation wealth; never restart.
        first = np.argmax(path <= 0.1, axis=1)
        terminal = path[:, -1].copy()
        terminal[ruined] = path[np.flatnonzero(ruined), first[ruined]]
        surviving = np.log(terminal)
        terminal_samples.append(surviving)
        rows.append([f"{fraction:.2f}", f"{np.median(terminal):.2f}",
                     f"{100*np.median(mdd):.2f}",
                     f"{100*ruined.mean():.2f}"])
    ax[1].hist(terminal_samples, bins=60, histtype="step", density=True,
                linewidth=1.3, color=[NAVY, BLUE, ORANGE],
                label=["f=0.05", "f=0.10", "f=0.25"])
    ax[1].set(xlabel="Terminal log wealth (initial = 1)", ylabel="Density")
    ax[1].legend()
    save(fig, 28)
    table("kelly", ["Fraction", "Median terminal wealth",
                    "Median max. DD (\\%)", "Barrier hits (\\%)"], rows)
