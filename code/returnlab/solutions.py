"""Numerical solutions with empirical answers from the canonical data."""
import json

import numpy as np
from scipy import stats
from statsmodels.tsa.stattools import acf

from .config import ROOT, read_config
from .data import load_prices
from .diagnostics import hill
from .returns import (
    aggregate, base_return, compute_returns, drawdown, money_weighted,
    portfolio_return, recovery, time_weighted, wealth,
)
from .risk import historical_risk


def solve():
    cfg = read_config()
    results = json.loads((ROOT / "outputs/results.json").read_text())
    rng = np.random.default_rng(42)
    answers = {}
    answers["01"] = recovery([0.1, 0.5, 0.9]).tolist()
    total = (98 + 3) / 100 - 1
    answers["02"] = {"price": 98 / 100 - 1, "local_total": total,
                      "base_total": float(base_return(total, -0.05))}
    answers["03"] = [
        {"mean": float(np.mean(x)),
         "geometric": float(np.expm1(np.log1p(x).mean())),
         "wealth": float(wealth(x)[-1])}
        for x in [[-0.5, 1], [0.25, 0.25]]]
    moves = np.array([[0.2, -0.2], [-0.2, 0.2]])
    portfolio = portfolio_return(moves, [0.5, 0.5])
    answers["04"] = {
        "portfolio_log": float(np.log1p(portfolio[0])),
        "weighted_asset_log": float(np.log1p(moves[0]).mean()),
        "rebalanced_wealth": float(wealth(portfolio)[-1]),
        "buy_hold_wealth": float(sum(wealth(moves[:, i], 50)[-1]
                                     for i in range(2)))}
    n = 21
    correlated = n * 0.0001 + 2 * sum(
        (n - k) * 0.0001 * 0.2 ** k for k in range(1, n))
    answers["05"] = {"variance": correlated, "iid": n * 0.0001}
    def withdrawal_path(returns):
        balance = 100.0
        for value in returns:
            balance = balance * (1 + value) - 10
        return balance

    answers["06"] = {
        "max_drawdown": float(-drawdown([-0.5, 1]).min()),
        "forward_withdrawals": withdrawal_path([0.2, -0.2]),
        "reverse_withdrawals": withdrawal_path([-0.2, 0.2])}
    answers["07"] = {
        "time_weighted": float(time_weighted([110, 189], [100, 210, 189])),
        "money_weighted": money_weighted([-100, -100, 189], [0, 1, 2])}
    estimates = rng.normal(0.0003, 0.01, (5000, 252)).mean(axis=1)
    answers["08"] = {"mc_sd": float(estimates.std(ddof=1)),
                      "analytical_se": float(0.01 / np.sqrt(252))}
    t = rng.standard_t(5, 200000) * np.sqrt(3 / 5)
    answers["09"] = {"variance": float(t.var(ddof=1)),
                      "excess_kurtosis": float(stats.kurtosis(t, bias=False))}
    p = load_prices(cfg)[[cfg["benchmark"]]]
    simple = compute_returns(p).iloc[1:, 0]
    log = np.log1p(simple)
    reconstruction_error = np.max(np.abs(
        wealth(simple, 1) - p.iloc[:, 0].values / p.iloc[0, 0]))
    errors = {}
    for rule in ["W-FRI", "ME"]:
        actual = aggregate(p, rule).iloc[:, 0]
        expected = ((1 + simple).resample(rule).prod() - 1).iloc[1:]
        errors[rule] = float(np.max(np.abs(actual - expected)))
    answers["10"] = {"wealth_max_error": float(reconstruction_error),
                      "aggregation_max_errors": errors}
    shuffled = rng.permutation(log)
    answers["11"] = {"mean_difference": float(log.mean() - shuffled.mean()),
                      "original_abs_acf1": float(acf(np.abs(log), nlags=1)[1]),
                      "shuffled_abs_acf1": float(acf(np.abs(shuffled),
                                                     nlags=1)[1])}
    blocks = log.values[:len(log) // 21 * 21].reshape(-1, 21).sum(axis=1)
    answers["12"] = {"n": len(blocks), "dropped": len(log) % 21,
                      "variance_ratio": float(blocks.var(ddof=1)
                                              / (21 * log.var(ddof=1)))}
    tails = -log[log < 0]
    answers["13"] = {str(k): hill(tails, k) for k in [20, 50, 100]}
    assert all(a["estimation_end"] < a["forecast_start"]
               for a in results["model_audit"])
    answers["14"] = results["model_scores"]
    answers["15"] = {"atom_var_es": historical_risk([0, 1, 2, 3], 0.625),
                      "holdout_risk": results["risk"]}
    g = lambda f: 0.51 * np.log1p(f) + 0.49 * np.log1p(-f)
    answers["16"] = {"fractions": [2 * p - 1 for p in [0.51, 0.55, 0.6]],
                      "true_growth_full_estimated": float(g(0.1)),
                      "true_growth_half_estimated": float(g(0.05))}
    from .extensions import (
        adjusted_sessions, coverage_tests, crra_ce, excess_growth,
        first_passage, profit_probability, rebalance,
    )
    answers["17"] = profit_probability(0.04, 0.4, [0, 1, 10, 30]).tolist()
    answers["18"] = {str(rho): excess_growth(
        [0.5, 0.5], 0.04*np.array([[1, rho], [rho, 1]]))
        for rho in [-1, 0, 1]}
    answers["19"] = {str(gamma): [crra_ce([80, 120], gamma),
                                crra_ce([40, 160], gamma)]
                     for gamma in [0, 1, 2, 5]}
    sessions = adjusted_sessions(cfg)
    clean = sessions.loc[sessions.clean]
    component = clean.overnight.var(ddof=1) + clean.intraday.var(ddof=1)
    component += 2*clean[["overnight", "intraday"]].cov().iloc[0, 1]
    answers["20"] = {
        "identity_max_error": float(np.max(np.abs(sessions.close_to_close
                                     - sessions.overnight-sessions.intraday))),
        "variance_identity_error": float(clean.close_to_close.var(ddof=1)
                                         - component)}
    passage = first_passage([100, 106, 94, 100], maximum=3)
    answers["21"] = {k: {name: v[name] for name in
                         ["events", "censored", "time"]}
                     for k, v in passage.items()}
    answers["22"] = [coverage_tests(sequence, 0.05) for sequence in
                     [[0, 0, 1, 1, 0, 0], [0, 1, 0, 1, 0, 0], [0]*6]]
    import pandas as pd
    demo = pd.DataFrame([[0.2, -0.2], [-0.2, 0.2]],
                        index=pd.bdate_range("2024-01-01", periods=2))
    path, turnover = rebalance(demo, "daily", cost=0.01)
    answers["23"] = {"wealth": path.tolist(), "turnover": turnover.tolist(),
                     "first_cost_reconciliation": float(path[1]
                                                        - (1-0.01*turnover[0]))}
    answers["24"] = results["extensions"]["mixture"]
    (ROOT / "outputs/solutions.json").write_text(
        json.dumps(answers, indent=2, allow_nan=False) + "\n")
    print(json.dumps(answers, indent=2, allow_nan=False))
    return answers


if __name__ == "__main__":
    solve()
