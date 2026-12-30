"""The win-rate illusion: do popular chart entry signals add anything once exits are fixed?

Usage: python study.py prices.csv NAME [--start YYYY-MM-DD] [--end YYYY-MM-DD] [--perms 300]
prices.csv needs columns: date, open, high, low, close, Name (adjusted daily bars).

Method
  * A signal is read at the close of day t; the trade opens at the open of day t+1.
  * For every exit rule the outcome of EVERY possible (day, stock) entry is computed once.
  * Same-day control: the mean outcome of all stocks entered on that same day.
    edge = signal trades minus control, so market moves on the day cancel out.
  * Null: permute which stock owns which signal history. This keeps the number, dates and
    clustering of signals but breaks their link to the stock's own prices.
  * Family-wise p-value: largest |z| over all signals and exits, compared with the same
    maximum in each permutation.
"""
import argparse, itertools, json, os
import numpy as np, pandas as pd

TARGETS, STOPS, HOLDS = (.01, .02, .03, .05, .10), (.02, .05, .10, .20), (5, 20)
COST = .001  # round trip


def load(path):
    df = pd.read_csv(path, parse_dates=["date"])
    return {k: df.pivot(index="date", columns="Name", values=k).astype(float) for k in ("open", "high", "low", "close")}


def rsi(c, n):
    d, a = c.diff(), dict(alpha=1 / n, adjust=False, min_periods=n)
    return 100 - 100 / (1 + d.clip(lower=0).ewm(**a).mean() / (-d.clip(upper=0)).ewm(**a).mean())


def signals(c):
    r, r2, m, m200 = rsi(c, 14), rsi(c, 2), c.rolling(20).mean(), c.rolling(200).mean()
    return {
        "breakout_20d": c > c.shift(1).rolling(20).max(),
        "bull_flag": (c.shift(5) / c.shift(15) - 1 > .10) & (c.rolling(5).max() / c.rolling(5).min() - 1 < .05),
        "reclaim_ma20": (c.shift(1) < m.shift(1)) & (c > m),
        "oversold": r < 30,
        "oversold_bounce": (r.shift(1) < 30) & (c > c.shift(1)),
        "dip_in_uptrend": (r2 < 10) & (c > m200),
    }


def outcomes(P, tp, sl, hold):
    """Net return of entering every stock at the open after day t. Stop is checked before target;
    a gap through a level fills at the open. NaN if any bar needed is missing."""
    o, h, l, c = (P[k].to_numpy() for k in ("open", "high", "low", "close"))
    T, N = c.shape
    out, live = np.full((T, N), np.nan), np.zeros((T, N), bool)
    n = T - hold
    if n <= 0:
        return out
    e = o[1:n + 1]
    ok = np.isfinite(e)
    x, live = np.full((n, N), np.nan), ok.copy()
    for k in range(hold):
        O, H, L, C = (a[1 + k:n + 1 + k] for a in (o, h, l, c))
        live &= np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C)
        s = live & (L <= e * (1 - sl))
        x[s] = np.minimum(O, e * (1 - sl))[s]
        live &= ~s
        g = live & (H >= e * (1 + tp))
        x[g] = np.maximum(O, e * (1 + tp))[g]
        live &= ~g
        if k == hold - 1:
            x[live] = C[live]
    out[:n] = x / e - 1 - COST
    return out


def variance_shares(tab, col):
    p = tab.pivot(index="exit", columns="signal", values=col)
    g = p.to_numpy().mean()
    tot = ((p - g) ** 2).to_numpy().sum()
    return dict(exit=len(p.columns) * ((p.mean(axis=1) - g) ** 2).sum() / tot,
                signal=len(p) * ((p.mean(axis=0) - g) ** 2).sum() / tot)


def study(P, start=None, end=None, perms=300, seed=19):
    c = P["close"]
    keep = np.ones(len(c), bool)
    if start: keep &= c.index >= pd.Timestamp(start)
    if end: keep &= c.index <= pd.Timestamp(end)
    N, rng = c.shape[1], np.random.default_rng(seed)
    nz = {k: np.nonzero(v.to_numpy() & keep[:, None]) for k, v in signals(c).items()}
    order = [rng.permutation(N) for _ in range(perms)]
    rows, null = [], []
    for tp, sl, hold in itertools.product(TARGETS, STOPS, HOLDS):
        R = outcomes(P, tp, sl, hold)
        with np.errstate(invalid="ignore"):
            cnt = np.isfinite(R).sum(1, keepdims=True)
            ctl = np.where(cnt > 0, np.nansum(R, 1, keepdims=True) / np.maximum(cnt, 1), np.nan)
            W = np.where(np.isfinite(R), R > 0, np.nan)
            wctl = np.where(cnt > 0, np.nansum(W, 1, keepdims=True) / np.maximum(cnt, 1), np.nan)
        X = R - ctl
        ok = np.isfinite(X); X0 = np.where(ok, X, 0)
        for name, (ii, jj) in nz.items():
            m = ok[ii, jj]; r, x = R[ii, jj][m], X[ii, jj][m]
            nul = np.array([X0[ii, q[jj]].sum() / max(ok[ii, q[jj]].sum(), 1) for q in order])
            z = (x.mean() - nul.mean()) / nul.std(ddof=1)
            null.append((nul - nul.mean()) / nul.std(ddof=1))
            rows.append(dict(signal=name, exit=f"{tp:.0%}/{sl:.0%}/{hold}d", target=tp, stop=sl, hold=hold, trades=len(r),
                             win=100 * (r > 0).mean(), control_win=100 * wctl[ii, 0][m].mean(), avg=100 * r.mean(),
                             control_avg=100 * ctl[ii, 0][m].mean(), edge=100 * x.mean(), z=z,
                             p_raw=(1 + (np.abs(nul - nul.mean()) >= abs(x.mean() - nul.mean())).sum()) / (perms + 1)))
    tab, null = pd.DataFrame(rows), np.array(null)
    mx = np.abs(null).max(0)
    tab["p_family"] = [(1 + (mx >= abs(z)).sum()) / (perms + 1) for z in tab.z]
    s = dict(days=int(keep.sum()), stocks=N, configs=len(tab), perms=perms,
             win_variance=variance_shares(tab, "win"), avg_variance=variance_shares(tab, "avg"),
             corr_win_vs_control=float(tab.win.corr(tab.control_win)),
             mean_abs_win_gap=float((tab.win - tab.control_win).abs().mean()),
             spearman_win_vs_edge=float(tab.win.corr(tab.edge, method="spearman")),
             win_over_80=int((tab.win > 80).sum()), win_over_80_losing=int(((tab.win > 80) & (tab.avg <= 0)).sum()),
             raw_p_below_05=int((tab.p_raw < .05).sum()), family_p_below_05=int((tab.p_family < .05).sum()),
             best_z=float(tab.z.max()), null_best_z_median=float(np.median(null.max(0))),
             null_best_z_95=float(np.percentile(null.max(0), 95)))
    return tab, s


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("prices"); a.add_argument("name")
    a.add_argument("--start"); a.add_argument("--end"); a.add_argument("--perms", type=int, default=300)
    a = a.parse_args()
    tab, s = study(load(a.prices), a.start, a.end, a.perms)
    os.makedirs("results", exist_ok=True)
    tab.round(4).to_csv(f"results/{a.name}.csv", index=False)
    json.dump(s, open(f"results/{a.name}.json", "w"), indent=1)
    print(a.name, json.dumps(s, indent=1))
