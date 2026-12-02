"""One offline pipeline for results, article variables, tables and figures."""
import hashlib
import importlib.metadata
import json
import platform
import pprint
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.api import OLS

from .config import ROOT, read_config
from .data import fingerprint, load_prices, sha256
from .diagnostics import (
    block_bootstrap, dependence, describe_returns, hill, wilson,
)
from .models import evaluate
from .returns import aggregate, compute_returns, drawdown, wealth
from .risk import conditional_simple_risk, historical_risk, normal_risk

OUT = ROOT / "outputs"


def tex_escape(value) -> str:
    text = str(value)
    for old, new in [("&", r"\&"), ("%", r"\%"), ("_", r"\_"),
                     ("#", r"\#")]:
        text = text.replace(old, new)
    return text


def pvalue(value):
    return r"$<10^{-300}$" if value == 0 else f"{value:.3g}"


def table(name, headers, rows, spec=None):
    spec = spec or "l" * len(headers)
    lines = [rf"\begin{{tabular}}{{{spec}}}", r"\toprule",
             " & ".join(headers) + r" \\", r"\midrule"]
    lines += [" & ".join(str(x) for x in row) + r" \\" for row in rows]
    lines += [r"\bottomrule", r"\end{tabular}"]
    (OUT / f"{name}.tex").write_text("\n".join(lines) + "\n")


def native_series(cfg, asset):
    path = (ROOT / cfg["data_path"]).parent / "native" / f"{asset}.csv"
    if not path.exists():
        return None
    meta = json.loads(path.with_suffix(".meta.json").read_text())
    if sha256(path) != meta["sha256"]:
        raise ValueError(f"Native snapshot checksum mismatch: {asset}")
    native = pd.read_csv(path, index_col=0, parse_dates=True)
    return native[cfg["instruments"][asset]["field"]].loc[
        cfg["start"]:cfg["end"]]


def run_repl(name, commands):
    """Execute standalone commands and render actual Python repr outputs."""
    from IPython.core.interactiveshell import InteractiveShell
    shell = InteractiveShell()
    shell.user_ns["__name__"] = "__main__"
    lines = []
    for number, command in enumerate(commands, 1):
        parts = command.splitlines()
        lines.append(f"In [{number}]: {parts[0]}")
        lines.extend("   ...: " + p for p in parts[1:])
        from IPython.utils.capture import capture_output
        with capture_output():
            result = shell.run_cell(command, store_history=True)
        if result.error_before_exec or result.error_in_exec:
            raise RuntimeError(f"REPL execution failed: {name}")
        if result.result is not None:
            text = pprint.pformat(result.result, width=66, sort_dicts=False)
            lines.append(f"Out[{number}]: {text}")
        lines.append("")
    (OUT / f"repl_{name}.txt").write_text("\n".join(lines))


def build():
    OUT.mkdir(exist_ok=True)
    cfg = read_config()
    prices = load_prices(cfg)
    source = ROOT / cfg["data_path"]
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    if sha256(source) != manifest["sha256"]:
        raise ValueError("Snapshot differs from manifest; register new input")
    simple = compute_returns(prices)
    benchmark = cfg["benchmark"]
    x = np.log1p(simple[benchmark].dropna())
    a = cfg["annualisation"]
    common_prices = prices.loc[cfg["common_start"]:]
    common_simple = compute_returns(common_prices).dropna(how="any")
    if len(common_simple) < 252:
        raise ValueError("Insufficient complete observations for comparison")
    dep = dependence(x, cfg["acf_lags"])
    summary = {asset: describe_returns(common_simple[asset], a)
               for asset in cfg["assets"]}
    horizons = {}
    for label, rule in [("Daily", None), ("Weekly", "W-FRI"),
                        ("Monthly", "ME")]:
        returns = simple[benchmark].dropna() if rule is None else \
            aggregate(prices[[benchmark]], rule)[benchmark].dropna()
        horizons[label] = describe_returns(returns, a)
    z = (x - x.mean()) / x.std(ddof=1)
    tail_counts = {str(k): {"observed": int((np.abs(z) > k).sum()),
                           "normal_expected": float(len(z) * 2
                                                    * stats.norm.sf(k)),
                           "interval": wilson(int((np.abs(z) > k).sum()),
                                              len(z))}
                   for k in [2, 3, 4, 5]}
    bootstrap = {}
    for block in cfg["bootstrap_blocks"]:
        draws = block_bootstrap(x, block, cfg["bootstrap_repetitions"],
                                cfg["seed"] + block)
        bootstrap[str(block)] = np.quantile(draws, [0.025, 0.975],
                                            axis=0).tolist()
    hac = OLS(x.values, np.ones((len(x), 1))).fit(
        cov_type="HAC", cov_kwds={"maxlags": 20})
    distribution = {"normal": list(stats.norm.fit(x)),
                    "student": list(stats.t.fit(x))}
    forecasts, audit = evaluate(x, cfg["holdout_start"], cfg["ewma_lambda"])
    forecasts.to_csv(OUT / "forecasts.csv", index=False)
    model_scores = forecasts.groupby("model")[["qlike", "log_score"]].mean()
    train = simple.loc[simple.index < cfg["holdout_start"], benchmark]
    test = simple.loc[simple.index >= cfg["holdout_start"], benchmark]
    train, test = train.dropna(), test.dropna()
    risk = []
    for confidence in [0.95, 0.99]:
        for method in ["Historical", "Normal"]:
            v, es = historical_risk(-train, confidence) if \
                method == "Historical" else normal_risk(
                    -train.mean(), train.std(ddof=1), confidence)
            count = int((-test > v).sum())
            risk.append({"method": method, "confidence": confidence,
                         "var": v, "es": es, "count": count,
                         "n": len(test), "wilson": wilson(count, len(test))})
    for confidence in [0.95, 0.99]:
        selected = forecasts.loc[forecasts.model == "GARCH t"]
        var, es = conditional_simple_risk(
            selected["mean"].to_numpy(), selected.variance.to_numpy(),
            selected.nu.to_numpy(), confidence)
        losses = -np.expm1(selected.log_return.to_numpy())
        count = int((losses > var).sum())
        risk.append({"method": "Conditional t", "confidence": confidence,
                     "var": float(var.mean()), "es": float(es.mean()),
                     "count": count, "n": len(selected),
                     "wilson": wilson(count, len(selected))})
    regimes = []
    for name, dates in cfg["stress_windows"].items():
        sample = common_simple.loc[dates[0]:dates[1]]
        if len(sample) < 10:
            regimes.append({"window": name, "n": len(sample),
                            "correlation": None})
        else:
            regimes.append({"window": name, "n": len(sample),
                            "correlation": sample[benchmark].corr(
                                sample[cfg["comparison_asset"]]),
                            "vol_pct": 100 * sample[benchmark].std(ddof=1)
                            * np.sqrt(a)})
    pair = common_simple[[benchmark, cfg["comparison_asset"]]]
    thresholds = pair.quantile(0.05)
    joint_count = int(((pair < thresholds).all(axis=1)).sum())
    years = (prices.index[-1] - prices[benchmark].first_valid_index()).days
    years /= 365.25
    stats_main = describe_returns(simple[benchmark], a)
    dd = pd.Series(drawdown(simple[benchmark].dropna()),
                   index=prices[benchmark].dropna().index)
    trough = dd.idxmin()
    peak = prices.loc[:trough, benchmark].idxmax()
    recovered = prices.loc[trough:, benchmark]
    recovered = recovered.loc[recovered >= prices.loc[peak, benchmark]]
    recovery_date = recovered.index[0].date().isoformat() if \
        len(recovered) else "unrecovered at sample end"
    # Leverage association: lagged-volatility standardisation avoids peeking.
    prev_vol = x.rolling(60).std(ddof=1).shift(1)
    shocks = x / prev_vol
    future_proxy = x.shift(-1).abs()
    asymmetry = []
    for low, high in [(0, 1), (1, 2), (2, np.inf)]:
        row = {"bin": f"{low}--{high}"}
        for name, sign in [("negative", -1), ("positive", 1)]:
            mask = (sign * shocks >= low) & (sign * shocks < high)
            values = future_proxy[mask].dropna()
            row[name] = {"n": len(values), "mean": values.mean(),
                         "se_iid": values.std(ddof=1) / np.sqrt(len(values))}
        asymmetry.append(row)
    native = {}
    for asset in cfg["assets"]:
        levels = native_series(cfg, asset)
        if levels is not None:
            native[asset] = {"levels": len(levels),
                             "returns": len(levels) - 1,
                             "first": str(levels.index[0].date()),
                             "last": str(levels.index[-1].date()),
                             "weekend_levels": int((levels.index.dayofweek
                                                    >= 5).sum())}
    results = {
        "provenance": fingerprint(cfg), "retrieval_date":
        manifest["retrieval_date"], "native": native,
        "versions": {p: importlib.metadata.version(p) for p in
                     ["numpy", "pandas", "scipy", "matplotlib",
                      "statsmodels", "IPython"]},
        "python": platform.python_version(), "device": "CPU",
        "benchmark": stats_main, "summary": summary,
        "dependence": dep, "horizons": horizons, "tails": tail_counts,
        "bootstrap": bootstrap, "hac_mean_se": float(hac.bse[0]),
        "iid_mean_se": float(x.std(ddof=1) / np.sqrt(len(x))),
        "distribution": distribution, "model_audit": audit,
        "model_scores": model_scores.to_dict(orient="index"),
        "risk": risk, "regimes": regimes, "asymmetry": asymmetry,
        "joint_downside": {"count": joint_count, "n": len(pair),
                           "probability": joint_count / len(pair),
                           "wilson": wilson(joint_count, len(pair))},
        "drawdown": {"magnitude": float(-dd.min()), "peak": str(peak.date()),
                     "trough": str(trough.date()), "recovery": recovery_date},
        "cagr": float((prices[benchmark].iloc[-1]
                        / prices[benchmark].iloc[0]) ** (1 / years) - 1),
    }
    from .extensions import extended_evidence
    results["extensions"] = extended_evidence(
        prices, common_simple, x, forecasts, results, cfg)
    from .publication import publication_evidence, publication_variables
    from .publication import publication_tables, publication_figure
    results["publication"] = publication_evidence(
        prices, common_simple, x, forecasts, results, cfg)
    (OUT / "results.json").write_text(json.dumps(results, indent=2,
                                                  allow_nan=False) + "\n")
    variables = {
        "Benchmark": benchmark, "ComparisonAsset": cfg["comparison_asset"],
        "SampleStart": str(prices.index[0].date()),
        "SampleEnd": str(prices.index[-1].date()), "NLevels": len(prices),
        "NReturns": len(x), "CommonStart": str(common_prices.index[0].date()),
        "CommonEnd": str(common_prices.index[-1].date()),
        "NCommon": len(common_simple), "NAssets": len(cfg["assets"]),
        "RetrievalDate": manifest["retrieval_date"][:10],
        "HoldoutStart": str(test.index[0].date()), "NHoldout": len(test),
        "Annualisation": a, "Seed": cfg["seed"],
        "Mean": f"{stats_main['mean_pct']:.4f}",
        "Vol": f"{stats_main['annual_vol_pct']:.2f}",
        "Skew": f"{stats_main['skew']:.2f}",
        "Kurtosis": f"{stats_main['excess_kurtosis']:.2f}",
        "MaxDD": f"{100 * results['drawdown']['magnitude']:.2f}",
        "DDPeak": results["drawdown"]["peak"],
        "DDTrough": results["drawdown"]["trough"],
        "DDRecovery": recovery_date,
        "DDRecoveryText": ("recovery on " + recovery_date) if
        len(recovered) else "no recovery by the sample end",
        "CAGR": f"{100 * results['cagr']:.2f}",
        "ACFOne": f"{dep['acf'][1]:.3f}",
        "AbsACFOne": f"{dep['abs_acf'][1]:.3f}",
        "LBP": pvalue(dep["ljung_box_p"]),
        "ARCHP": pvalue(dep["arch_lm_p"]), "JBP": pvalue(dep["jb_p"]),
        "IIDSE": f"{100 * results['iid_mean_se']:.4f}",
        "HACSE": f"{100 * results['hac_mean_se']:.4f}",
        "StudentDF": f"{distribution['student'][0]:.2f}",
        "MeanQLIKEWinner": str(model_scores.qlike.idxmin()),
        "LogScoreWinner": str(model_scores.log_score.idxmax()),
        "JointCount": joint_count, "JointN": len(pair),
        "JointPct": f"{100 * joint_count / len(pair):.2f}",
        "EWMA": cfg["ewma_lambda"], "NRefits": len(audit),
        "SnapshotHash": sha256(source),
    }
    from .report_extensions import extension_variables, extension_tables
    variables.update(extension_variables(results))
    variables.update(publication_variables(results))
    for k in [3, 5]:
        variables[f"Tail{k}Count"] = tail_counts[str(k)]["observed"]
        expected = tail_counts[str(k)]["normal_expected"]
        variables[f"Tail{k}Normal"] = f"{expected:.4f}"
    lines = [rf"\expandafter\def\csname res{k}\endcsname"
             + "{" + tex_escape(v) + "}" for k, v in variables.items()]
    (OUT / "results.tex").write_text("\n".join(lines) + "\n")
    table("summary", ["Asset", "$n$", "Mean (\\%)", "SD (\\%)",
                      "Skew", "Excess kurt."],
          [[tex_escape(k), v["n"], f"{v['mean_pct']:.3f}",
            f"{v['std_pct']:.3f}", f"{v['skew']:.2f}",
            f"{v['excess_kurtosis']:.2f}"] for k, v in summary.items()])
    table("horizons", ["Horizon", "$n$", "SD (\\%)", "Skew", "Excess kurt."],
          [[k, v["n"], f"{v['std_pct']:.3f}", f"{v['skew']:.2f}",
            f"{v['excess_kurtosis']:.2f}"] for k, v in horizons.items()])
    table("tails", ["$|z|>$", "Count", "Normal expected", "Rate (\\%)"],
          [[k, v["observed"], f"{v['normal_expected']:.4f}",
            f"{100 * v['observed'] / len(x):.3f}"]
           for k, v in tail_counts.items()])
    table("models", ["Model", "Mean QLIKE", "Mean log score"],
          [[k, f"{v.qlike:.4f}", f"{v.log_score:.4f}"]
           for k, v in model_scores.iterrows()])
    table("risk", ["Method", "$c$", "VaR (\\%)", "ES (\\%)",
                   "Breaches", "95\\% rate interval"],
          [[r["method"], f"{100*r['confidence']:.0f}\\%",
            f"{100*r['var']:.2f}", f"{100*r['es']:.2f}",
            f"{r['count']}/{r['n']}",
            f"[{100*r['wilson'][0]:.2f}, {100*r['wilson'][1]:.2f}]\\%"]
           for r in risk])
    table("bootstrap", ["Block", "Mean interval (\\%)",
                        "SD interval (\\%)", "1\\% quantile interval (\\%)"],
          [[k] + [f"[{100*v[0][i]:.3f}, {100*v[1][i]:.3f}]"
                  for i in range(3)] for k, v in bootstrap.items()])
    table("regimes", ["Window", "$n$", "Equity/bond corr.",
                      "Equity ann. SD (\\%)"],
          [[tex_escape(r["window"]), r["n"],
            "Unavailable" if r["correlation"] is None else
            f"{r['correlation']:.3f}",
            "Unavailable" if r["correlation"] is None else
            f"{r['vol_pct']:.2f}"] for r in regimes])
    table("native", ["Series", "First date", "Last date", "Levels",
                     "Weekend levels"],
          [[tex_escape(k), v["first"], v["last"], v["levels"],
            v["weekend_levels"]] for k, v in native.items()])
    extension_tables(results, cfg)
    publication_tables(results)
    write_synthesis(results)
    run_repl("anchor", ["import numpy as np",
                        "R = np.array([-0.5, 1.0])",
                        "float(np.prod(1 + R) - 1)",
                        "float(R.mean())",
                        "float(np.expm1(np.log1p(R).mean()))"])
    run_repl("aggregation", ["import numpy as np",
                             "R = np.array([0.1, -0.05])",
                             "float(np.prod(1 + R) - 1)",
                             "float(np.log1p(R).sum())"])
    run_repl("portfolio", ["import numpy as np",
                           "R = np.array([0.2, -0.2])",
                           "float(R.mean())", "float(np.log1p(R).mean())"])
    run_repl("data", ["from returnlab.config import read_config",
                      "from returnlab.data import load_prices",
                      "from returnlab.returns import compute_returns",
                      "cfg = read_config()", "p = load_prices(cfg)",
                      "R = compute_returns(p)[cfg['benchmark']].dropna()",
                      "len(R)", "round(float(R.std(ddof=1)), 6)"])
    from .teaching import build_teaching
    build_teaching(run_repl)
    from .figures.generate import build_figures
    build_figures(prices, common_simple, x, forecasts, results, cfg)
    from .figures.extensions import extension_figures
    extension_figures(prices, common_simple, x, forecasts, results, cfg)
    publication_figure(results)
    # Hash all derived text and figures to detect stale/mixed-generation inputs.
    paths = sorted(OUT.glob("*.tex")) + sorted(OUT.glob("repl_*.txt"))
    paths += sorted((ROOT / "figures").glob("*.pdf"))
    paths += sorted(OUT.glob("*.csv"))
    paths += sorted(OUT.glob("*.npz"))
    paths += [OUT / name for name in ["results.json", "gbm_validation.json",
                                     "strategy_results.json"]]
    sources = sorted((ROOT / "code").rglob("*.py"))
    outputs = {str(p.relative_to(ROOT)): sha256(p) for p in paths}
    contract = {"snapshot_sha256": sha256(source),
                "config_sha256": sha256(ROOT / "config.json"),
                "outputs": outputs,
                "sources": {str(p.relative_to(ROOT)): sha256(p)
                            for p in sources}}
    (OUT / "build_manifest.json").write_text(json.dumps(contract, indent=2)
                                              + "\n")
    print(f"Built {len(outputs)} article inputs from {len(x)} returns.")


def write_synthesis(results):
    dep = results["dependence"]
    daily = results["horizons"]["Daily"]["excess_kurtosis"]
    monthly = results["horizons"]["Monthly"]["excess_kurtosis"]
    rows = [
        ["Non-normal margins", "Supported descriptively" if
         daily > 0 and dep["jb_p"] < 0.05 else "Mixed",
         "Quantiles and fitted-normal comparison"],
        ["Weak linear dependence", "Mixed" if dep["ljung_box_p"] < 0.05
         else "Not rejected at selected lags", "Small ACF is not independence"],
        ["Clustering", "Supported descriptively" if dep["abs_acf"][1] > 0
         and dep["arch_lm_p"] < 0.05 else "Mixed", "Conditional scale matters"],
        ["Signed-shock asymmetry", "Inconclusive causally",
         "Binned association lacks identification"],
        ["Horizon Gaussianity", "Directional support" if abs(monthly)
         < abs(daily) else "Mixed", "Smaller long-horizon samples"],
        ["Universal tail exponent", "Not established", "Threshold sensitivity"],
        ["Regimes/dependence", "Descriptive only", "Selected windows"],
    ]
    table("synthesis", ["Question", "Evidence status", "Implication"], rows,
          spec=r"p{0.25\linewidth}p{0.28\linewidth}p{0.34\linewidth}")


if __name__ == "__main__":
    build()
