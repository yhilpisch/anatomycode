"""Comparative evidence and economic experiments from the frozen contract."""
import json

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq
from scipy.special import xlogy, xlog1py
from statsmodels.tsa.stattools import acf

from .config import ROOT
from .returns import compute_returns, drawdown
from .risk import conditional_simple_risk, historical_risk, normal_risk


def bootstrap_mean(values, block: int, repetitions: int=1000, seed: int=42):
    values = np.asarray(values, dtype=float)
    if not len(values) or not np.isfinite(values).all() or block < 1:
        raise ValueError("Need finite values and a positive block")
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, len(values),
                          (repetitions, int(np.ceil(len(values) / block))))
    indices = (starts[..., None] + np.arange(block)) % len(values)
    sample = values[indices.reshape(repetitions, -1)[:, :len(values)]]
    return np.quantile(sample.mean(axis=1), [0.025, 0.975]).tolist()


def first_passage(levels, threshold: float=0.05, maximum: int=252,
                  coordinate: str="simple"):
    """Two separate barriers with right censoring, not competing risks."""
    values = np.asarray(levels, dtype=float)
    if (values <= 0).any() or not np.isfinite(values).all():
        raise ValueError("Passage requires finite positive wealth levels")
    if not 0 < threshold < 1 or maximum < 1:
        raise ValueError("Invalid threshold or horizon")
    if coordinate not in ["simple", "log"]:
        raise ValueError("Passage coordinate must be simple or log")
    answer = {}
    for sign, name in [(1, "gain"), (-1, "loss")]:
        times, events = [], []
        for origin in range(len(values) - 1):
            followup = min(maximum, len(values) - origin - 1)
            changes = values[origin + 1:origin + followup + 1]
            ratio = changes / values[origin]
            changes = ratio - 1 if coordinate == "simple" else np.log(ratio)
            hits = np.flatnonzero(sign * changes >= threshold)
            events.append(bool(len(hits)))
            times.append(int(hits[0] + 1) if len(hits) else followup)
        times, events = np.asarray(times), np.asarray(events)
        at_risk, probability, survival = [], [], 1.0
        for h in range(1, maximum + 1):
            n = int((times >= h).sum())
            d = int(((times == h) & events).sum())
            if n:
                survival *= 1 - d / n
            at_risk.append(n)
            probability.append(1 - survival)
        answer[name] = {"time": times.tolist(), "event": events.tolist(),
                        "origins": len(times), "events": int(events.sum()),
                        "censored": int((~events).sum()),
                        "at_risk": at_risk, "cdf": probability}
    return answer


def coverage_tests(hits, probability: float):
    """Kupiec/Christoffersen asymptotic references with explicit boundaries."""
    hits = np.asarray(hits, dtype=int)
    if not len(hits) or not np.isin(hits, [0, 1]).all():
        raise ValueError("Need binary hits")
    if not 0 < probability < 1:
        raise ValueError("Need nominal probability in (0, 1)")

    def likelihood(successes, total, p):
        return float(xlogy(successes, p) + xlog1py(total - successes, -p))

    n, k = len(hits), int(hits.sum())
    uc = max(0.0, 2 * (likelihood(k, n, k / n)
                      - likelihood(k, n, probability)))
    transitions = np.zeros((2, 2), dtype=int)
    for previous, current in zip(hits[:-1], hits[1:]):
        transitions[previous, current] += 1
    rows = transitions.sum(axis=1)
    positions = np.flatnonzero(hits)
    durations = np.diff(positions)
    result = {"n": n, "hits": k, "uc_lr": uc,
              "uc_p": float(stats.chi2.sf(uc, 1)), "uc_df": 1,
              "transitions": transitions.tolist(),
              "adjacent_hits": int(transitions[1, 1]),
              "duration_median": float(np.median(durations))
              if len(durations) else None,
              "duration_count": len(durations),
              "last_censored_wait": int(n - 1 - positions[-1])
              if len(positions) else n,
              "ind_lr": None, "ind_p": None, "cc_lr": None, "cc_p": None,
              "ind_status": "not identified: an origin state is absent"}
    if (rows > 0).all():
        p01, p11 = transitions[:, 1] / rows
        pooled = transitions[:, 1].sum() / rows.sum()
        alternative = sum(likelihood(int(transitions[i, 1]), int(rows[i]), p)
                          for i, p in enumerate([p01, p11]))
        null = likelihood(int(transitions[:, 1].sum()), int(rows.sum()), pooled)
        lr = max(0.0, 2 * (alternative - null))
        result.update(ind_lr=lr, ind_p=float(stats.chi2.sf(lr, 1)),
                      cc_lr=uc + lr, cc_p=float(stats.chi2.sf(uc + lr, 2)),
                      ind_status="asymptotic reference; sparse counts")
    return result


def crra_ce(wealth, gamma: float, probabilities=None) -> float:
    wealth = np.asarray(wealth, dtype=float)
    if not np.isfinite(wealth).all() or (wealth <= 0).any():
        raise ValueError("CRRA certainty equivalents require positive wealth")
    p = np.ones(len(wealth)) / len(wealth) if probabilities is None else \
        np.asarray(probabilities, dtype=float)
    if (p < 0).any() or not np.isclose(p.sum(), 1):
        raise ValueError("Invalid probabilities")
    if gamma == 1:
        return float(np.exp(p @ np.log(wealth)))
    return float((p @ wealth ** (1 - gamma)) ** (1 / (1 - gamma)))


def excess_growth(weights, covariance) -> float:
    w, cov = np.asarray(weights), np.asarray(covariance)
    if (w < 0).any() or not np.isclose(w.sum(), 1):
        raise ValueError("Need long-only weights summing to one")
    return float(0.5 * (w @ np.diag(cov) - w @ cov @ w))


def rebalance(simple: pd.DataFrame, frequency: str, cost: float=0):
    """Fully invested target weights with exact self-financing turnover costs.

    One-way rate applies to the sum of absolute bought/sold notionals.
    Initial purchase and terminal liquidation costs are excluded consistently.
    """
    if frequency not in ["hold", "daily", "monthly"] or not 0 <= cost < 1:
        raise ValueError("Invalid rebalancing contract")
    if not np.isfinite(simple.to_numpy()).all() or (simple <= -1).any().any():
        raise ValueError("Need finite admissible simple returns")
    target = np.ones(simple.shape[1]) / simple.shape[1]
    holdings = target.copy()
    balances, turnovers = [1.0], []
    periods = simple.index.to_period("M")
    for t, returns in enumerate(simple.to_numpy()):
        holdings *= 1 + returns
        before = holdings.sum()
        at_month_end = t < len(simple) - 1 and periods[t] != periods[t + 1]
        trade = t < len(simple) - 1 and (frequency == "daily" or
                                       frequency == "monthly" and at_month_end)
        if trade:
            if cost:
                after = brentq(lambda value: value + cost * np.sum(
                    np.abs(target * value - holdings)) - before, 0, before)
            else:
                after = before
            traded = np.sum(np.abs(target * after - holdings))
            turnovers.append(traded / before)
            holdings = target * after
        else:
            turnovers.append(0.0)
        balances.append(float(holdings.sum()))
    return np.asarray(balances), np.asarray(turnovers)


def adjusted_sessions(cfg):
    """Compatible vendor-adjusted OHLC; remove adjustment-factor changes.

    A current factor A/C is applied to raw opens. Differences in that factor
    between days can allocate a dividend adjustment to the overnight leg.
    The clean comparison excludes factor-change days rather than claiming
    that every adjusted gap is a tradable overnight return.
    """
    path = (ROOT / cfg["data_path"]).parent / "native"
    path = path / f"{cfg['benchmark']}.csv"
    bars = pd.read_csv(path, index_col=0, parse_dates=True)
    required = ["open", "close", "adjusted_close"]
    if not set(required).issubset(bars.columns):
        return None
    bars = bars.loc[cfg["start"]:cfg["end"]]
    if not np.isfinite(bars[required]).all().all() or \
            (bars[required] <= 0).any().any():
        return None
    factor = bars.adjusted_close / bars.close
    opening = bars.open * factor
    cc = np.log(bars.adjusted_close / bars.adjusted_close.shift(1))
    overnight = np.log(opening / bars.adjusted_close.shift(1))
    intraday = np.log(bars.adjusted_close / opening)
    mask = np.isclose(factor / factor.shift(1), 1, rtol=2e-6, atol=0)
    sessions = pd.DataFrame({"close_to_close": cc, "overnight": overnight,
                             "intraday": intraday, "clean": mask}).iloc[1:]
    if not np.allclose(sessions.close_to_close,
                       sessions.overnight + sessions.intraday, atol=2e-14):
        raise AssertionError("Session identity failed")
    return sessions


def drawdown_episodes(levels):
    values = np.asarray(levels, dtype=float)
    dates = levels.index
    episodes, peak, t = [], 0, 1
    while t < len(values):
        if values[t] >= values[peak]:
            peak, t = t, t + 1
            continue
        end = t
        while end < len(values) and values[end] < values[peak]:
            end += 1
        trough = t + int(np.argmin(values[t:end]))
        episodes.append({"peak": str(dates[peak].date()),
                         "trough": str(dates[trough].date()),
                         "recovery": str(dates[end].date()) if
                         end < len(values) else None,
                         "magnitude": float(1 - values[trough] / values[peak]),
                         "underwater_observations": end - peak
                         if end < len(values) else len(values) - peak - 1,
                         "censored": bool(end == len(values))})
        peak, t = end, end + 1
    return sorted(episodes, key=lambda row: row["magnitude"], reverse=True)


def extended_evidence(prices, common, log, forecasts, results, cfg):
    """Build every added investigation from actual inputs or declared models."""
    from .build_examples import native_series
    settings, answer = cfg["research"], {}
    dashboard = {}
    for asset in common.columns:
        simple = common[asset]
        r = np.log1p(simple)
        z = (r - r.mean()) / r.std(ddof=1)
        powers = acf(np.abs(r), nlags=10, fft=True)
        scale = r.rolling(60).std().shift(1)
        shock = r / scale
        future = r.shift(-1).abs()
        signed = []
        for sign in [-1, 1]:
            values = future[(sign * shock >= 1) & (sign * shock < 2)].dropna()
            signed.append({"n": len(values),
                           "mean_pct": float(100*values.mean())})
        monthly = r.resample("ME").sum().iloc[1:]
        dashboard[asset] = {
            "n": len(r), "mean_pct": float(100 * simple.mean()),
            "sd_pct": float(100 * simple.std(ddof=1)),
            "skew": float(stats.skew(r, bias=False)),
            "excess": float(stats.kurtosis(r, bias=False)),
            "central_half": float((np.abs(z) <= 0.5).mean()),
            "tail3": float((np.abs(z) > 3).mean()),
            "tail5": float((np.abs(z) > 5).mean()),
            "acf1": float(acf(r, nlags=1, fft=True)[1]),
            "abs_acf1": float(powers[1]), "abs_acf10": float(powers[10]),
            "monthly_n": len(monthly),
            "monthly_excess": float(stats.kurtosis(monthly, bias=False)),
            "max_drawdown": float(-drawdown(simple).min()),
            "signed_response": signed,
        }
    answer["dashboard"] = dashboard
    btc = native_series(cfg, "BTC-USD").loc[cfg["common_start"]:]
    btc = np.log(btc / btc.shift(1)).dropna()
    bz = (btc - btc.mean()) / btc.std(ddof=1)
    answer["native_btc"] = {
        "n": len(btc), "first": str(btc.index[0].date()),
        "last": str(btc.index[-1].date()),
        "daily_sd_pct": float(100 * btc.std(ddof=1)),
        "annual_sd_pct": float(100 * btc.std(ddof=1) * np.sqrt(365)),
        "excess": float(stats.kurtosis(btc, bias=False)),
        "tail3": float((np.abs(bz) > 3).mean()),
        "tail5": float((np.abs(bz) > 5).mean()),
    }
    z = (log - log.mean()) / log.std(ddof=1)
    df = results["distribution"]["student"][0]
    if df <= 2:
        raise ValueError("Unit-variance marginal t comparison needs df > 2")
    answer["central_mass"] = {
        str(a): {"empirical": float((np.abs(z) <= a).mean()),
                 "normal": float(2 * stats.norm.cdf(a) - 1),
                 "unit_t": float(2 * stats.t.cdf(a * np.sqrt(df / (df-2)),
                                                df) - 1)}
        for a in [0.25, 0.5, 1]}
    edges = [0, 0.25, 0.5, 1, 2, 3, np.inf]
    bins = []
    for lower, upper in zip(edges[:-1], edges[1:]):
        bins.append({"lower": lower, "upper": upper if np.isfinite(upper)
                     else None,
                     "empirical": float((((np.abs(z) >= lower)
                                          if lower == 0 else
                                          (np.abs(z) > lower)) &
                                         (np.abs(z) <= upper)).mean()),
                     "normal": float(2 * (stats.norm.cdf(upper)
                                           - stats.norm.cdf(lower))),
                     "unit_t": float(2 * (stats.t.cdf(upper * np.sqrt(
                         df / (df-2)), df) - stats.t.cdf(lower * np.sqrt(
                             df / (df-2)), df)))})
    answer["mass_bins"] = bins
    answer["waiting_years"] = {
        str(k): float(1 / (cfg["annualisation"] * 2 * stats.norm.sf(k)))
        for k in [3, 4, 5]}
    long_acfs = {}
    for asset in [cfg["benchmark"], "GLD", "BTC-USD"]:
        r = np.log1p(common[asset]).to_numpy()
        long_acfs[asset] = {str(q): acf(np.abs(r) ** q,
                            nlags=settings["long_lags"], fft=True).tolist()
                            for q in settings["powers"]}
        long_acfs[asset]["half1"] = acf(np.abs(r[:len(r)//2]),
            nlags=settings["long_lags"], fft=True).tolist()
        long_acfs[asset]["half2"] = acf(np.abs(r[len(r)//2:]),
            nlags=settings["long_lags"], fft=True).tolist()
    answer["long_acfs"] = long_acfs
    offsets, empirical_profit = {}, []
    x = log.to_numpy()
    for horizon in settings["horizons"]:
        ratios = []
        for offset in range(horizon):
            count = (len(x) - offset) // horizon
            if count < 5:
                continue
            sums = x[offset:offset + count*horizon].reshape(-1, horizon).sum(1)
            ratios.append(float(sums.var(ddof=1) / (horizon*x.var(ddof=1))))
            if offset == 0:
                successes = int((sums > 0).sum())
                empirical_profit.append({"horizon": horizon, "n": count,
                                         "profits": successes,
                                         "frequency": successes/count})
        offsets[str(horizon)] = {"min": min(ratios), "max": max(ratios),
                                  "offset_zero": ratios[0]}
    answer["offsets"], answer["empirical_profit"] = offsets, empirical_profit
    sessions = adjusted_sessions(cfg)
    answer["sessions"] = None
    if sessions is not None:
        sessions.to_csv(ROOT / "outputs/sessions.csv")
        clean = sessions.loc[sessions.clean, ["overnight", "intraday"]]
        answer["sessions"] = {
            "n": len(sessions), "clean_n": len(clean),
            "excluded": int((~sessions.clean).sum()),
            "max_identity_error": float(np.max(np.abs(
                sessions.close_to_close - sessions.overnight
                - sessions.intraday))),
            "mean_pct": (100 * clean.mean()).to_dict(),
            "variance_pct2": (10000 * clean.var(ddof=1)).to_dict(),
            "covariance_pct2": float(10000 * clean.cov().iloc[0, 1]),
            "excess": {k: float(stats.kurtosis(clean[k], bias=False))
                       for k in clean},
            "absolute_acf1": {k: float(acf(np.abs(clean[k]), nlags=1)[1])
                              for k in clean},
        }
    answer["passage"] = first_passage(prices[cfg["benchmark"]],
        settings["passage_threshold"], settings["passage_horizon"])
    answer["drawdown_episodes"] = drawdown_episodes(prices[cfg["benchmark"]])
    score_intervals = []
    for metric in ["qlike", "log_score"]:
        panel = forecasts.pivot(index="Date", columns="model", values=metric)
        for name in panel.columns:
            if name == "Historical":
                continue
            improvement = panel.Historical - panel[name] if metric == "qlike" \
                else panel[name] - panel.Historical
            for block in cfg["bootstrap_blocks"]:
                interval = bootstrap_mean(improvement, block,
                    cfg["bootstrap_repetitions"], cfg["seed"] + block)
                score_intervals.append({"metric": metric, "model": name,
                                        "block": block,
                                        "mean": float(improvement.mean()),
                                        "interval": interval})
    answer["score_intervals"] = score_intervals
    residuals = {}
    for name, group in forecasts.groupby("model"):
        pit = group.pit.to_numpy()
        statistic, p = stats.kstest(pit, "uniform")
        residuals[name] = {"pit_ks": float(statistic), "pit_ks_p": float(p),
                           "pit_acf1": float(acf(pit, nlags=1)[1]),
                           "z_excess": float(stats.kurtosis(
                               group.standardised, bias=False)),
                           "abs_acf1": float(acf(np.abs(group.standardised),
                                                 nlags=1)[1])}
    answer["residuals"] = residuals
    answer["raw_holdout_excess"] = float(stats.kurtosis(
        forecasts.loc[forecasts.model == "Historical", "log_return"],
        bias=False))
    risk_frame, tests = backtest_risk(forecasts, prices, cfg)
    risk_frame.to_csv(ROOT / "outputs/risk_forecasts.csv", index=False)
    answer["backtests"] = tests
    sigma = np.asarray(settings["mixture_sigmas"])
    answer["mixture"] = {"sd": float(np.sqrt(np.mean(sigma**2))),
                          "excess": float(3*np.mean(sigma**4)
                                          / np.mean(sigma**2)**2 - 3)}
    rng = np.random.default_rng(cfg["seed"] + 310)
    n = settings["mixture_observations"]
    shocks = rng.standard_normal(n)
    iid_state = rng.integers(0, 2, n)
    persistent = np.empty(n, dtype=int)
    persistent[0] = rng.integers(0, 2)
    flips = rng.random(n) > 0.98
    for i in range(1, n):
        persistent[i] = 1 - persistent[i-1] if flips[i] else persistent[i-1]
    iid, clustered = shocks * sigma[iid_state], shocks * sigma[persistent]
    np.savez(ROOT / "outputs/mixture.npz", iid=iid, clustered=clustered)
    answer["mixture"].update(
        iid_excess=float(stats.kurtosis(iid, bias=False)),
        persistent_excess=float(stats.kurtosis(clustered, bias=False)),
        iid_abs_acf1=float(acf(np.abs(iid), nlags=1)[1]),
        persistent_abs_acf1=float(acf(np.abs(clustered), nlags=1)[1]),
        high_state_frequency=float(persistent.mean()))
    answer["certainty_equivalents"] = {
        str(gamma): {"narrow": crra_ce([80, 120], gamma),
                     "wide": crra_ce([40, 160], gamma)}
        for gamma in settings["crra_gammas"]}
    portfolio = common[settings["portfolio_assets"]]
    portfolio_rows, paths = [], {}
    rates = [v/10000 for v in settings["trading_cost_bps"]]
    for frequency, costs in [("hold", [0]), ("daily", rates),
                              ("monthly", rates)]:
        for cost in costs:
            path, turnover = rebalance(portfolio, frequency, cost)
            name = f"{frequency} {10000*cost:.0f} bp"
            paths[name] = path
            years = len(portfolio) / cfg["annualisation"]
            portfolio_rows.append({"name": name,
                "cagr_pct": float(100*(path[-1] ** (1 / years) - 1)),
                "max_dd_pct": float(100 * (1 -
                    (path / np.maximum.accumulate(path)).min())),
                "annual_turnover": float(turnover.sum() / years)})
    np.savez(ROOT / "outputs/portfolio_paths.npz", **paths)
    answer["portfolios"] = portfolio_rows
    answer["measures"] = measure_experiment(cfg["seed"])
    return answer


def backtest_risk(forecasts, prices, cfg):
    simple = compute_returns(prices)[cfg["benchmark"]].dropna()
    train = simple.loc[simple.index < cfg["holdout_start"]]
    records, tests = [], []
    for confidence in cfg["research"]["confidence_levels"]:
        for method in ["Historical", "Normal", "IID t", "EWMA",
                       "GARCH normal", "GARCH t", "GJR t"]:
            source_name = method if method not in ["Normal"] else "Historical"
            group = forecasts.loc[forecasts.model == source_name]
            losses = -np.expm1(group.log_return.to_numpy())
            if method in ["Historical", "Normal"]:
                var, es = historical_risk(-train, confidence) if \
                    method == "Historical" else normal_risk(
                        -train.mean(), train.std(ddof=1), confidence)
                var, es = np.full(len(group), var), np.full(len(group), es)
            elif method in ["IID t", "GARCH t", "GJR t"]:
                var, es = conditional_simple_risk(group["mean"].to_numpy(),
                    group.variance.to_numpy(), group.nu.to_numpy(), confidence)
            else:
                mean = group["mean"].to_numpy()
                variance = group.variance.to_numpy()
                cutoff = mean + np.sqrt(variance) * stats.norm.ppf(1-confidence)
                var = -np.expm1(cutoff)
                es = 1 - np.exp(mean + variance/2) * stats.norm.cdf(
                    (cutoff-mean-variance)/np.sqrt(variance)) / (1-confidence)
            hits = losses > var
            if (es <= 0).any():
                raise ValueError("FZ0 score here requires positive loss ES")
            fz = np.log(es) + var/es + hits*(losses-var)/((1-confidence)*es) - 1
            tests.append({"method": method, "confidence": confidence,
                          "mean_fz0": float(fz.mean()),
                          **coverage_tests(hits, 1-confidence)})
            for date, loss, v, e, hit in zip(group.Date, losses, var, es, hits):
                records.append({"Date": date, "method": method,
                                "confidence": confidence, "loss": loss,
                                "var": v, "es": e, "hit": bool(hit)})
    return pd.DataFrame(records), tests


def measure_experiment(seed: int):
    rng = np.random.default_rng(seed + 900)
    shocks = rng.standard_normal(200000)
    physical_mu, rate, dividend, sigma, horizon = 0.08, 0.03, 0.01, 0.2, 1
    physical = 100 * np.exp((physical_mu-sigma**2/2)*horizon
                            + sigma*np.sqrt(horizon)*shocks)
    neutral = 100 * np.exp((rate-dividend-sigma**2/2)*horizon
                           + sigma*np.sqrt(horizon)*shocks)
    discounted = np.exp(-rate*horizon)*np.maximum(neutral-100, 0)
    d1 = (rate-dividend+sigma**2/2)*np.sqrt(horizon)/sigma
    d2 = d1 - sigma*np.sqrt(horizon)
    analytical = 100*np.exp(-dividend*horizon)*stats.norm.cdf(d1)
    analytical -= 100*np.exp(-rate*horizon)*stats.norm.cdf(d2)
    se = discounted.std(ddof=1) / np.sqrt(len(discounted))
    if abs(discounted.mean()-analytical) > 5*se:
        raise AssertionError("Risk-neutral Monte Carlo fails analytical check")
    np.savez(ROOT / "outputs/measure_paths.npz", physical=physical,
             neutral=neutral)
    return {"physical_mean": float(physical.mean()),
            "neutral_mean": float(neutral.mean()),
            "call_mc": float(discounted.mean()), "call_se": float(se),
            "call_analytical": float(analytical), "n": len(physical),
            "physical_mu": physical_mu, "risk_free": rate,
            "dividend": dividend, "sigma": sigma, "horizon": horizon}


def profit_probability(mu: float, sigma: float, horizon):
    """GBM strict-event profit probability; the time-zero event is false."""
    horizon = np.asarray(horizon, dtype=float)
    if sigma <= 0 or not np.isfinite(horizon).all() or (horizon < 0).any():
        raise ValueError("Need positive volatility and nonnegative horizons")
    probability = stats.norm.cdf((mu-sigma**2/2)*np.sqrt(horizon)/sigma)
    return np.where(horizon == 0, 0.0, probability)
