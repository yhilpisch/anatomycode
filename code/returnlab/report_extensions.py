"""LaTeX variables and tables for the expanded investigations."""
import numpy as np


def extension_variables(results):
    e = results["extensions"]
    dep = results["dependence"]
    settings = results["provenance"]["config"]["research"]
    answer = {
        "PassageHorizon": settings["passage_horizon"],
        "PassageThresholdPct": f"{100*settings['passage_threshold']:g}",
        "LongLags": settings["long_lags"],
        "MixtureN": settings["mixture_observations"],
        "MixtureLowSD": f"{100*min(settings['mixture_sigmas']):g}",
        "MixtureHighSD": f"{100*max(settings['mixture_sigmas']):g}",
        "JBStat": f"{dep['jb_stat']:.1f}",
        "LBStat": f"{dep['ljung_box_stat']:.1f}",
        "ARCHStat": f"{dep['arch_lm_stat']:.1f}",
        "TestLags": dep["ljung_box_df"],
        "MixtureSD": f"{100*e['mixture']['sd']:.3f}",
        "MixtureExcess": f"{e['mixture']['excess']:.4f}",
        "MixtureIIDACF": f"{e['mixture']['iid_abs_acf1']:.3f}",
        "MixturePersistentACF": f"{e['mixture']['persistent_abs_acf1']:.3f}",
        "NativeBTCN": e["native_btc"]["n"],
        "NativeBTCSD": f"{e['native_btc']['daily_sd_pct']:.3f}",
        "NativeBTCKurtosis": f"{e['native_btc']['excess']:.2f}",
        "RawHoldoutKurtosis": f"{e['raw_holdout_excess']:.2f}",
        "ResidualTKurtosis": f"{e['residuals']['GARCH t']['z_excess']:.2f}",
        "QCall": f"{e['measures']['call_analytical']:.4f}",
        "QCallMC": f"{e['measures']['call_mc']:.4f}",
        "QCallSE": f"{e['measures']['call_se']:.4f}",
        "PhysicalMean": f"{e['measures']['physical_mean']:.2f}",
        "NeutralMean": f"{e['measures']['neutral_mean']:.2f}",
    }
    for k, v in e["waiting_years"].items():
        answer[f"Waiting{k}"] = f"{v:,.2f}"
    sessions = e["sessions"]
    if sessions:
        answer.update(SessionN=sessions["n"], SessionClean=sessions["clean_n"],
                      SessionExcluded=sessions["excluded"],
                      SessionIdentity=f"{sessions['max_identity_error']:.2g}")
    for name in ["gain", "loss"]:
        passage = e["passage"][name]
        key = name.capitalize()
        answer[f"Passage{key}N"] = passage["origins"]
        answer[f"Passage{key}Censored"] = passage["censored"]
        answer[f"Passage{key}Pct"] = f"{100*passage['cdf'][-1]:.2f}"
    for c in [0.95, 0.99]:
        row = next(v for v in e["backtests"] if v["method"] == "GARCH t"
                   and v["confidence"] == c)
        key = int(100*c)
        answer[f"T{key}BreachRate"] = f"{100*row['hits']/row['n']:.2f}"
        answer[f"T{key}Adjacent"] = row["adjacent_hits"]
    return answer


def extension_tables(results, cfg):
    from .build_examples import table, pvalue, tex_escape
    e = results["extensions"]
    dep = results["dependence"]
    table("test_statistics", ["Diagnostic", "Statistic", "df", "$p$"], [
        [name, f"{dep[key]:.2f}", df, pvalue(dep[p])]
        for name, key, df, p in [
            ["Jarque--Bera", "jb_stat", 2, "jb_p"],
            ["Ljung--Box", "ljung_box_stat", dep["ljung_box_df"],
             "ljung_box_p"],
            ["ARCH LM", "arch_lm_stat", dep["arch_lm_df"], "arch_lm_p"]]])
    table("constant_returns", ["Daily return (\\%)", "SD (\\%)",
                               "Annual return (\\%)", "Max. DD (\\%)"],
          [[f"{100*r:.1f}", "0", f"{100*((1+r)**252-1):.2f}",
            f"{100*(1-(1+r)**252) if r<0 else 0:.2f}"]
           for r in [0.001, 0, -0.001]])
    table("central_mass", ["$a$", "Empirical (\\%)", "Normal (\\%)",
                           "Unit-variance t (\\%)"],
          [[k] + [f"{100*v[name]:.2f}" for name in
                   ["empirical", "normal", "unit_t"]]
           for k, v in e["central_mass"].items()])
    table("dashboard_margins", ["Asset", "$n$", "SD (\\%)", "Excess",
                                "$|z|\\le0.5$ (\\%)", "$|z|>3$ (\\%)",
                                "$|z|>5$ (\\%)"],
          [[tex_escape(k), v["n"], f"{v['sd_pct']:.2f}", f"{v['excess']:.2f}"]
           + [f"{100*v[x]:.2f}" for x in ["central_half", "tail3", "tail5"]]
           for k, v in e["dashboard"].items()])
    table("dashboard_dependence", ["Asset", "$\\rho_r(1)$",
          "$\\rho_{|r|}(1)$", "$\\rho_{|r|}(10)$", "Monthly excess",
          "Max. DD (\\%)"],
          [[tex_escape(k)] + [f"{v[x]:.3f}" for x in
            ["acf1", "abs_acf1", "abs_acf10"]]
           + [f"{v['monthly_excess']:.2f}", f"{100*v['max_drawdown']:.2f}"]
           for k, v in e["dashboard"].items()])
    table("signed_dashboard", ["Asset", "$n_-$", "$n_+$",
          "After $-$ (\\%)", "After $+$ (\\%)", "Difference (pp)"],
          [[tex_escape(k), v["signed_response"][0]["n"],
            v["signed_response"][1]["n"],
            f"{v['signed_response'][0]['mean_pct']:.3f}",
            f"{v['signed_response'][1]['mean_pct']:.3f}",
            format(v["signed_response"][0]["mean_pct"]
                   - v["signed_response"][1]["mean_pct"], ".3f")]
           for k, v in e["dashboard"].items()])
    table("offset_sensitivity",
          ["Horizon", "Offset-zero ratio", "Min.", "Max."],
          [[k] + [f"{v[x]:.3f}" for x in ["offset_zero", "min", "max"]]
           for k, v in e["offsets"].items()])
    table("profit_horizons", ["Observations", "$n$", "Positive sums",
                              "Profit frequency (\\%)"],
          [[v["horizon"], v["n"], v["profits"], f"{100*v['frequency']:.2f}"]
           for v in e["empirical_profit"]])
    table("score_intervals", ["Model", "Block", "QLIKE improvement",
                              "Log-score improvement"],
          [[name, block] + [
              f"{row['mean']:.4f} [{row['interval'][0]:.4f}, "
              f"{row['interval'][1]:.4f}]"
              for metric in ["qlike", "log_score"]
              for row in e["score_intervals"] if row["model"] == name
              and row["block"] == block and row["metric"] == metric]
           for name in sorted({r["model"] for r in e["score_intervals"]})
           for block in cfg["bootstrap_blocks"]])
    audit_rows = []
    for v in results["model_audit"]:
        if v["model"] == "IID t":
            continue
        audit_rows.append([v["forecast_start"][:4], v["model"],
            f"{v['omega_percent2']:.4f}", f"{v['alpha']:.3f}",
            f"{v['beta']:.3f}", f"{v['gamma']:.3f}",
            "--" if v["nu"] is None else f"{v['nu']:.2f}",
            f"{v['successful_starts']}/{v['attempted_starts']}"])
    table("parameters", ["Year", "Model", "$\\omega$", "$\\alpha$",
          "$\\beta$", "$\\gamma$", "$\\nu$", "Starts"], audit_rows)
    table("residuals", ["Model", "PIT KS", "PIT ACF(1)", "Residual excess",
                        "$|z|$ ACF(1)"],
          [[name, f"{v['pit_ks']:.3f}", f"{v['pit_acf1']:.3f}",
            f"{v['z_excess']:.2f}", f"{v['abs_acf1']:.3f}"]
           for name, v in e["residuals"].items()])
    table("coverage", ["Method", "$c$", "Hits", "UC LR", "UC $p$",
                       "Ind. LR", "Ind. $p$", "CC $p$"],
          [[v["method"], f"{100*v['confidence']:.0f}\\%", v["hits"],
            f"{v['uc_lr']:.2f}", pvalue(v["uc_p"])] + [
            "--" if v[k] is None else (pvalue(v[k]) if k.endswith("p")
                                       else f"{v[k]:.2f}")
            for k in ["ind_lr", "ind_p", "cc_p"]] for v in e["backtests"]])
    table("breach_duration", ["Method", "$c$", "Adjacent hits",
          "Completed waits", "Median wait", "FZ0 score"],
          [[v["method"], f"{100*v['confidence']:.0f}\\%",
            v["adjacent_hits"], v["duration_count"],
            "--" if v["duration_median"] is None else
            f"{v['duration_median']:.1f}", f"{v['mean_fz0']:.3f}"]
           for v in e["backtests"]])
    table("certainty_equivalents",
          ["$\\gamma$", "Narrow gamble", "Wide gamble"],
          [[k, f"{v['narrow']:.2f}", f"{v['wide']:.2f}"]
           for k, v in e["certainty_equivalents"].items()])
    table("portfolios", ["Policy/cost", "CAGR (\\%)", "Max. DD (\\%)",
                         "Annual turnover"],
          [[v["name"], f"{v['cagr_pct']:.2f}", f"{v['max_dd_pct']:.2f}",
            f"{v['annual_turnover']:.2f}"] for v in e["portfolios"]])
    table("drawdown_episodes", ["Peak", "Trough", "Recovery", "Depth (\\%)",
                                "Periods underwater"],
          [[v["peak"], v["trough"], v["recovery"] or "Censored",
            f"{100*v['magnitude']:.2f}", v["underwater_observations"]]
           for v in e["drawdown_episodes"][:4]])
    if e["sessions"]:
        v = e["sessions"]
        table("sessions", ["Component", "Mean (\\%)", "Variance (pp$^2$)",
                           "Excess kurt.", "$|r|$ ACF(1)"],
              [[name, f"{v['mean_pct'][name]:.4f}",
                f"{v['variance_pct2'][name]:.4f}",
                f"{v['excess'][name]:.2f}",
                f"{v['absolute_acf1'][name]:.3f}"]
               for name in ["overnight", "intraday"]])
