# Solutions and interpretation

Execute `PYTHONPATH=code python -m returnlab.solutions` from the repository
root for the numerical answers. The script reads empirical outputs from the
same results contract as the article and writes `outputs/solutions.json`.
Numbers depending on the snapshot are deliberately not duplicated here.

1. Solving `(1-L)(1+g)=1` gives `g=L/(1-L)`. The second derivative is
   `2/(1-L)**3`, positive for losses below one. Total loss has no finite
   percentage recovery on the remaining zero capital.
2. Include the distribution before conversion: local gross total return is
   `(98+3)/100`. Multiply by the currency gross factor 0.95. Assume the
   distribution is paid and converted at period end; no interim reinvestment.
3. Both arithmetic means are 0.25. The loss/recovery pair has geometric mean
   zero and unchanged wealth. Constant +25% returns compound positively.
4. Portfolio simple return is the weighted sum; only then take its logarithm.
   Daily rebalancing maintains equal beginning weights and earns zero in both
   periods. Buy-and-hold leaves the same two-period loss in both assets.
5. Count every covariance pair: `n*gamma0 + 2*sum((n-k)*gamma[k])`.
   Positive serial covariance raises aggregate variance relative to `n*gamma0`.
6. Include the initial 100 in the running maximum. With end-period withdrawals,
   the forward order leaves 78 and the reverse order 74. Withdrawals do not
   commute with compounding; no-flow terminal wealth is unchanged by ordering.
7. The time-weighted return is `1.1*0.9-1`. The investor cash flows are
   `[-100,-100,189]` at years `[0,1,2]`. The bracketed root is annualised for
   those specified times, not the two-year linked time-weighted result.
8. The analytical standard error is `0.01/sqrt(252)`. Compare simulation error
   with a declared Monte Carlo tolerance rather than expecting exact equality.
9. Multiply t(5) draws by `sqrt(3/5)`. Population variance is one and excess
   kurtosis is six. A finite fourth moment does not guarantee low sampling
   variance of its estimator; higher moments control that precision.
10. For complete benchmark observations, gross products reconstruct normalised
    adjusted wealth. Match period endpoints and omit the first incomplete
    aggregate period. A dividend must not be added to an adjusted-close return.
11. A permutation preserves all marginal sample moments and no-flow terminal
    wealth. It changes lagged relationships, rolling scale, and drawdown.
    Formal permutation inference needs an exchangeability argument.
12. Drop the final incomplete block, sum log increments, and divide aggregate
    sample variance by `21` times one-increment sample variance. Non-overlapping
    blocks prevent overlap dependence; they do not eliminate market dependence.
13. Tail magnitudes must be positive. The threshold observation is the next
    order statistic below the retained extremes. Small thresholds can admit
    non-tail data; high thresholds can leave too few observations.
14. Score targets must be identical and information must precede its target.
    Density scores include innovation shape and location; QLIKE evaluates
    scale against a noisy common proxy. Score uncertainty remains to be tested.
15. VaR is two. ES is `8/3`, because only half the probability atom at two
    belongs in the upper 37.5% tail. The inclusive conditional mean is 2.5
    and is a different quantity. Breaches alone do not diagnose clustering.
16. For even odds, interior Kelly is `2*p-1`, clipped at zero for a long-only
    constraint. Sizing from an overestimated probability can make actual log
    growth negative even though actual arithmetic expected gains are positive.
    A smaller fraction reduces sensitivity but does not guarantee survival.

17. Standardise the normal log increment. At positive horizons the argument is
    `(mu-sigma**2/2)*sqrt(T)/sigma`; the strict profit event at zero is false.
    Negative log drift makes the positive-horizon probability decline.
18. Excess growth is half the difference between weighted individual variance
    and portfolio variance. Equal weights give `sigma**2*(1-rho)/4`; the comparator is weighted
    constituent log growth, not the best asset or a traded buy-and-hold account.
19. Gamma zero returns the mean, gamma one the geometric mean, and other gammas
    invert expected power utility. Positive risk aversion penalises the wider
    gamble. The risk-neutral pricing measure is a different concept.
20. Apply one day's adjusted-close/raw-close factor to its open. The log identity
    holds on every usable date. Reconcile variances on identical clean dates;
    factor-change dates can allocate adjustments to the overnight component.
21. Both separate barriers have two event origins and one censored origin in
    the example. The first origin reaches the gain after one observation and
    the loss after two; it must be allowed to contribute to both separate clocks.
22. Coverage depends on the count; independence depends on the transitions.
    Zero counts have a well-defined coverage likelihood via `0*log(0)=0`, but
    an absent origin state leaves its transition probability unidentified.
23. Post-cost holdings target the post-cost wealth, not the pre-cost wealth.
    The scalar self-financing equation includes the total actual traded
    notional. Costless daily resetting gives a different terminal account.
24. Apply conditional normal second/fourth moments and average over the states.
    Persistent state transitions change magnitude dependence without changing
    the stationary theoretical mixture marginal. Empirical state frequencies
    and sample moments need not match exactly at a finite sample size.
