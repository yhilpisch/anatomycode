# Exercises: An Anatomy of the Financial Return

Returns are decimals unless explicitly stated. Distinguish an exact answer
from a model-dependent calculation or a sample-dependent finding. The numbered
solutions are implemented in `code/returnlab/solutions.py`; run
`PYTHONPATH=code python -m returnlab.solutions` from the project root.

1. **Recovery and convexity.** Derive the gain needed after a fractional loss.
   Evaluate losses of 10%, 50%, and 90%. Explain the limit at total loss and
   prove convexity on the admissible interval.
2. **Distributions and currency.** A local price moves from 100 to 98 and pays
   3 at period end. The local currency depreciates 5% in base-currency terms.
   Calculate local price, local total, and base-currency total returns. State
   the timing and quote conventions needed for the calculation.
3. **Two averages.** Compare `[-0.5, 1.0]` and `[0.25, 0.25]`. Calculate the
   arithmetic mean, geometric mean, and terminal wealth from initial 100.
   Explain why matching means does not match wealth.
4. **Portfolio coordinates.** Two assets return +20% and -20%. Compare the
   equal-weight portfolio log return with the equal-weight mean asset log
   return. Repeat over two periods with the asset returns reversed and compare
   daily rebalancing with buy-and-hold.
5. **Covariance and annualisation.** A stationary return has variance 0.0001
   and autocovariance `0.0001 * 0.2**k` at lag k. Calculate the variance of
   21 summed increments and compare with the zero-autocovariance benchmark.
6. **Initial drawdown and withdrawals.** Calculate maximum drawdown for an
   immediate 50% loss followed by recovery. Reorder +20% and -20% returns with
   withdrawals of 10 after each period from initial wealth 100. Explain why
   terminal wealth now changes.
7. **Time-weighted versus money-weighted.** Start with 100, earn 10%, deposit
   100, and then lose 10%. Calculate the linked return and the bracketed
   investor internal rate for two equal one-year periods. Discuss root
   ambiguity under more general cash flows.
8. **Precision of a drift estimate.** Simulate 5,000 independent estimates
   of a mean from 252 IID normal observations with mean 0.0003 and SD 0.01.
   Compare the standard deviation of estimates with its analytical value.
   Use a dedicated random generator seeded with 42.
9. **Moment matching.** Simulate variance-standardised Student-t innovations
   with five degrees of freedom. Compare their second moment and excess
   kurtosis with theoretical values. Explain why a sample fourth moment can
   be noisy and why the variance-standardising factor is necessary.
10. **Data integrity and aggregation.** Load the frozen configuration, rebuild
    benchmark wealth from gross returns, and compare weekly and monthly
    period-end returns with within-period gross products. Do not forward-fill.
11. **Margins versus order.** Compare benchmark log-return moments before and
    after one seeded permutation. Compare lag-one absolute-return ACFs. State
    what the permutation preserves and why it is not a model-free causal test.
12. **Scaling.** Estimate the variance ratio for non-overlapping 21-observation
    log-return sums. Report sample size, treatment of an incomplete final
    block, and the assumptions needed for a formal inference.
13. **Tail thresholds.** Estimate negative-tail Hill indices using 20, 50,
    and 100 extremes. Explain why agreement or disagreement at three thresholds
    cannot prove a universal tail exponent.
14. **Chronological forecasts.** Compare the stored historical, EWMA, Gaussian
    GARCH, and t-GARCH holdout scores. Check every refit's estimation end
    precedes its first target. Explain why density and variance rankings can
    differ and why average score ranking is not a significance test.
15. **Quantile atoms and risk.** For equally likely losses 0, 1, 2, 3 at
    confidence 62.5%, calculate VaR and integral-quantile ES. Compare them with
    the mean of all losses at or above the VaR. Inspect the historical and
    conditional model breach rates in the frozen holdout.
16. **Kelly under probability uncertainty.** Derive the optimal long-only
    fraction for even odds at probabilities 0.51, 0.55, and 0.60. Calculate
    actual expected log growth at a true probability of 0.51 when sizing from
    0.55. Compare half and full estimated Kelly and discuss survival rules.

17. **Probability of profit.** Derive the GBM profit probability for positive
    horizons. Compare physical drift 4% and volatility 40% at zero, one, ten,
    and thirty years. Explain the strict-event boundary and why a positive
    arithmetic drift can coexist with a decreasing probability of profit.
18. **Diversification growth.** Derive the equal-weight excess-growth rate
    for common constituent SD 20% and correlations -1, 0, and 1. State exactly
    what the comparison portfolio is and what it does not establish about
    cost-sensitive discrete rebalancing.
19. **Investor preferences.** Calculate CRRA certainty equivalents for
    equally likely `[80,120]` and `[40,160]` wealth at gamma 0, 1, 2, and 5.
    Explain the distinction between linear preferences and a pricing measure.
20. **Session accounting.** Verify the adjusted-open/close log identity on
    the frozen native bars. Then verify that clean-date close-to-close variance
    equals the two component variances plus twice their covariance. Explain
    the adjustment-change exclusions.
21. **First-passage censoring.** For prices `[100,106,94,100]` and a three-
    observation cap, compute separate first passage to +5% and -5%. Retain
    unsuccessful origins as censored; compare with a competing-barrier question.
22. **Coverage and PITs.** Inspect the target-wise PIT and coverage artifacts.
    Construct two binary hit sequences with equal counts but different ordering.
    Compare unconditional coverage, transition counts, and independence results.
    Explain the unavailable transition test when no hits occur.
23. **Turnover costs.** Reproduce the alternating two-asset return example
    with daily reset and a 1% one-way cost on total bought/sold notional.
    Reconcile the first post-cost wealth with pre-trade wealth and turnover.
24. **Mixture and persistence.** Derive the analytical excess kurtosis of
    the 50:50 zero-mean normal mixture with SDs 0.5% and 2%. Compare the stored
    seeded IID-state and persistent-state simulations. Which marginal law is
    shared, which finite-sample quantities differ, and which temporal feature
    cannot be attributed to the marginal mixture alone?
