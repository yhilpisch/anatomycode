"""Focused robustness checks for the publication revision."""
import numpy as np
import pandas as pd

from .config import ROOT
from .extensions import bootstrap_mean, first_passage
from .models import fit_garch
from .risk import historical_risk, performance
from .returns import wealth, drawdown


def paired_contrasts(forecasts, cfg):
    """Positive means model A improves on model B, on identical targets."""
    pairs = [("GJR t", "GARCH t"), ("GARCH t", "GARCH normal"),
             ("GARCH normal", "EWMA")]
    rows = []
    for metric in ["qlike", "log_score"]:
        panel = forecasts.pivot(index="Date", columns="model", values=metric)
        for a, b in pairs:
            delta = panel[b] - panel[a] if metric == "qlike" \
                else panel[a] - panel[b]
            if delta.isna().any():
                raise ValueError("Direct comparisons require aligned targets")
            for block in cfg["bootstrap_blocks"]:
                rows.append({"a": a, "b": b, "metric": metric,
                             "block": block, "n": len(delta),
                             "mean": float(delta.mean()),
                             "interval": bootstrap_mean(delta, block,
                                 cfg["bootstrap_repetitions"],
                                 cfg["seed"] + block)})
    return rows


def ordered_returns(values, seed: int=42):
    """Reorder observations into counterfactual central sign blocks."""
    values = np.asarray(values, dtype=float)
    if (not len(values) or not np.isfinite(values).all()
            or (values <= -1).any()):
        raise ValueError("Need finite admissible returns")
    rng = np.random.default_rng(seed)
    random = rng.permutation(values)
    result = {"Random order": random}
    for name, selected in [("Negative block", random < 0),
                           ("Positive block", random > 0)]:
        block, other = random[selected], random[~selected]
        middle = len(other) // 2
        result[name] = np.r_[other[:middle], block, other[middle:]]
    return pd.DataFrame(result)


def publication_evidence(prices, common, log, forecasts, results, cfg):
    settings = cfg["research"]
    answer = {"contrasts": paired_contrasts(forecasts, cfg)}
    answer["log_passage"] = first_passage(prices[cfg["benchmark"]],
        settings["log_passage_threshold"], settings["passage_horizon"], "log")
    n = settings["ordering_observations"]
    sample = common[cfg["benchmark"]].iloc[:n]
    if len(sample) != n:
        raise ValueError("Insufficient observations for declared order window")
    ordered = ordered_returns(sample, cfg["seed"])
    ordered.to_csv(ROOT / "outputs/ordering_returns.csv", index=False)
    answer["ordering"] = {
        "n": n, "start": str(sample.index[0].date()),
        "end": str(sample.index[-1].date()), "metrics": {
            name: {**performance(ordered[name], cfg["annualisation"]),
                   "var": historical_risk(-ordered[name], 0.95)[0],
                   "es": historical_risk(-ordered[name], 0.95)[1]}
            for name in ordered}}
    audits = []
    for base in results["model_audit"]:
        if base["model"] != "GJR t":
            continue
        history = log.loc[log.index < pd.Timestamp(base["forecast_start"])]
        cutoff = history.index[-1] - pd.DateOffset(
            years=settings["gjr_recent_years"])
        recent = history.loc[history.index >= cutoff]
        for window, data in [("Expanding", history), ("Recent", recent)]:
            for factor in settings["gjr_initial_multipliers"]:
                try:
                    fit = base if window == "Expanding" and factor == 1 \
                        else fit_garch(data, True, True, factor)
                    audit = {"success": True, "fit": fit}
                except RuntimeError as error:
                    audit = {"success": False, "error": str(error)}
                audits.append({"forecast_start": base["forecast_start"],
                               "estimation_end": str(data.index[-1].date()),
                               "estimation_start": str(data.index[0].date()),
                               "window": window, "initial_multiplier": factor,
                               **audit})
    answer["gjr_sensitivity"] = audits
    return answer


def publication_variables(results):
    p = results["publication"]
    cfg = results["provenance"]["config"]["research"]
    fits = [v["fit"] for v in p["gjr_sensitivity"] if v["success"]]
    expanding = [v["fit"]["alpha"] for v in p["gjr_sensitivity"]
                 if v["success"] and v["window"] == "Expanding"]
    recent = [v["fit"]["alpha"] for v in p["gjr_sensitivity"]
              if v["success"] and v["window"] == "Recent"]
    contrasts = [v for v in p["contrasts"] if v["a"] == "GJR t"]
    positive = all(v["interval"][0] > 0 for v in contrasts)
    answer = {
        "OrderN": p["ordering"]["n"], "OrderStart": p["ordering"]["start"],
        "OrderEnd": p["ordering"]["end"],
        "LogBarrier": f"{cfg['log_passage_threshold']:g}",
        "LogGainSimple": f"{100*np.expm1(cfg['log_passage_threshold']):.3f}",
        "LogLossSimple": f"{100*np.expm1(-cfg['log_passage_threshold']):.3f}",
        "GJRBoundaryTolerance": f"{cfg['gjr_boundary_tolerance']:g}",
        "GJRBoundaryCount": sum(f["alpha"] <= cfg["gjr_boundary_tolerance"]
                                for f in fits),
        "GJRSensitivityN": len(p["gjr_sensitivity"]),
        "GJRSensitivitySuccess": len(fits),
        "GJRRecentYears": cfg["gjr_recent_years"],
        "GJRExpandingMaxAlpha": f"{max(expanding):.2g}",
        "GJRRecentMaxAlpha": f"{max(recent):.3f}" if recent else "unavailable",
        "DirectGJRConclusion": (
            "GJR t improves on GARCH t on both criteria with positive "
            "pointwise intervals at every tested block length."
            if positive else "The GJR t versus GARCH t intervals do not "
            "uniformly establish improvement across criteria and "
            "block lengths."),
    }
    return answer


def publication_tables(results):
    from .build_examples import table
    p = results["publication"]
    rows = []
    contrasts = p["contrasts"]
    for a, b in [("GJR t", "GARCH t"), ("GARCH t", "GARCH normal"),
                 ("GARCH normal", "EWMA")]:
        for block in sorted({v["block"] for v in contrasts}):
            row = [a + " vs " + b, block]
            for metric in ["qlike", "log_score"]:
                v = next(v for v in contrasts if v["a"] == a and v["b"] == b
                         and v["block"] == block and v["metric"] == metric)
                lo, hi = v["interval"]
                row.append(f"{v['mean']:.4f} [{lo:.4f}, {hi:.4f}]")
            rows.append(row)
    table("direct_scores", ["A vs B", "Block", "QLIKE improvement",
                            "Log-score improvement"], rows)
    table("ordering", ["Order", "Sharpe", "Sortino", "VaR (\\%)",
                       "ES (\\%)", "CAGR (\\%)", "Max. DD (\\%)"], [
        [name, f"{v['sharpe']:.3f}", f"{v['sortino']:.3f}"]
        + [f"{100*v[k]:.2f}" for k in ["var", "es", "cagr", "max_drawdown"]]
        for name, v in p["ordering"]["metrics"].items()])
    rows = []
    for mode, source in [("Simple", results["extensions"]["passage"]),
                         ("Log", p["log_passage"])]:
        for name, v in source.items():
            rows.append([mode, name, v["events"], v["censored"],
                         f"{100*v['cdf'][-1]:.2f}"])
    table("passage_sensitivity", ["Barrier coordinate", "Direction",
          "Hits", "Censored", "Passage by cap (\\%)"], rows)
    rows = []
    for base in results["model_audit"]:
        if base["model"] != "GJR t":
            continue
        trials = [v for v in p["gjr_sensitivity"]
                  if v["forecast_start"] == base["forecast_start"]]
        fits = [v["fit"] for v in trials if v["success"]]
        span = lambda key: (f"[{min(f[key] for f in fits):.3g}, "
                            f"{max(f[key] for f in fits):.3g}]")
        rows.append([base["forecast_start"][:4], f"{base['alpha']:.3e}",
                     f"{base['gamma']:.6f}", span("alpha"), span("gamma"),
                     f"{len(fits)}/{len(trials)}"])
    table("gjr_boundary", ["Year", "Base $\\alpha$", "Base $\\gamma$",
          "$\\alpha$ sensitivity", "$\\gamma$ sensitivity", "Fits"], rows)


def publication_figure(results):
    from .figures.generate import canvas, save
    frame = pd.read_csv(ROOT / "outputs/ordering_returns.csv")
    fig, axes = canvas()
    for name in frame:
        axes[0].plot(wealth(frame[name], initial=1.0), label=name)
        axes[1].plot(100*drawdown(frame[name]), label=name)
    axes[0].set(xlabel="Counterfactual observation",
                ylabel="Wealth (initial=1)")
    axes[1].set(xlabel="Counterfactual observation", ylabel="Drawdown (%)")
    axes[0].legend()
    axes[1].legend()
    save(fig, 50)
