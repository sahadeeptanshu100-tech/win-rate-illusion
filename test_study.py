import numpy as np, pandas as pd, unittest
import study


def panel(o, h, l, c):
    i = pd.date_range("2020-01-01", periods=len(o))
    return {k: pd.DataFrame({"A": v}, index=i, dtype=float) for k, v in dict(open=o, high=h, low=l, close=c).items()}


class Outcomes(unittest.TestCase):
    def test_target(self):
        r = study.outcomes(panel([100, 100, 100], [100, 106, 100], [100, 99, 100], [100, 105, 100]), .05, .05, 2)
        self.assertAlmostEqual(r[0, 0], .05 - study.COST)

    def test_stop_before_target(self):
        r = study.outcomes(panel([100, 100, 100], [100, 106, 100], [100, 94, 100], [100, 100, 100]), .05, .05, 2)
        self.assertAlmostEqual(r[0, 0], -.05 - study.COST)

    def test_gap_fills_at_open(self):
        r = study.outcomes(panel([100, 100, 80], [100, 101, 81], [100, 99, 79], [100, 100, 80]), .05, .05, 2)
        self.assertAlmostEqual(r[0, 0], -.20 - study.COST)

    def test_time_exit(self):
        r = study.outcomes(panel([100, 100, 101], [100, 101, 102], [100, 99, 100], [100, 100, 102]), .05, .05, 2)
        self.assertAlmostEqual(r[0, 0], .02 - study.COST)


def walk(edge, seed=1, T=400, N=60):
    g = np.random.default_rng(seed); r = g.normal(0, .015, (T, N))
    c = np.empty((T, N)); c[0] = 100
    for t in range(1, T):
        up = t > 21 and edge and c[t - 1] > c[t - 21:t - 1].max(0)
        c[t] = c[t - 1] * np.exp(r[t] + (edge * up if t > 21 and edge else 0))
    i, n = pd.date_range("2020-01-01", periods=T), [f"S{k}" for k in range(N)]
    f = lambda x: pd.DataFrame(x, i, n)
    o = np.vstack([c[:1], c[:-1]])
    return dict(open=f(o), high=f(np.maximum(o, c) * 1.002), low=f(np.minimum(o, c) * .998), close=f(c))


class Calibration(unittest.TestCase):
    def test_no_false_find_on_noise(self):
        fam = [study.study(walk(0, s), perms=60, seed=s)[1]["family_p_below_05"] > 0 for s in range(5)]
        self.assertLessEqual(sum(fam), 1)

    def test_planted_edge_is_found(self):
        t, _ = study.study(walk(.01), perms=60)
        self.assertLess(t[t.signal == "breakout_20d"].p_family.min(), .05)


if __name__ == "__main__":
    unittest.main()
