# The win-rate illusion

**A trading strategy's win rate mostly tells you where its exits are, not whether its signal works.**

I tested six popular chart signals with 40 exit rules each (240 strategies) on two sets of US stock prices, and compared every one with random stocks bought on the same days with the same exits.

![Win rate of each chart signal against random picks](figure.png)

## Findings

| | 505 stocks, 2013 to early 2018 | 30 stocks, 2023 to 2026 |
|---|---|---|
| Variation in win rate explained by the **exit rule** | **98.4%** | **97.9%** |
| Variation in win rate explained by the **entry signal** | 0.7% | 0.6% |
| Correlation with random picks' win rate | 0.99 | 0.99 |
| Average gap from random picks' win rate | 1.2 points | 1.4 points |
| Rules that differ from random at p < 0.05, uncorrected | 124 of 240 | 16 of 240 |
| The same after correcting for 240 tries | 76 (3 better, 73 worse) | 1 (worse) |

1. **Win rate is set by the exits.** A 1% target with a 20% stop held up to 20 days wins about 90% of the time, whatever the signal.
2. **Buying "oversold" stocks did worse than random picks in the larger dataset.** All 80 oversold rules trailed same-day random picks, by 0.16% a trade on average; 64 of them stay significant after correction. The smaller dataset points the same way on average, but only one rule is significant there. See the bias warning below.
3. **Early winners faded.** The ten best rules of 2013-2015 beat random picks by 0.10% a trade. In 2016-2018 the same ten managed 0.01%, and none was significant. In 2023-2026 they averaged 0.10% again, still with none significant.
4. **Searching creates convincing luck.** On the 30-stock data the best of 240 rules scored z = 2.25. The best of 240 *shuffled, meaningless* rules typically scores 2.20.

## Method

- A signal is read at the close and bought at the next open. If a day touches both stop and target, the stop counts. Gaps fill at the open. Cost: 0.10% a round trip.
- **Same-day control:** the average outcome of every stock in the set entered that day with the same exits. This removes market moves.
- **Shuffled signals:** each stock is given another stock's signal history, which keeps the number and timing of signals. 300 shuffles for the larger set and 1,000 for the smaller.
- **Correction for many tries:** each rule is compared with the largest |z| across all 240 rules in each shuffle.

## Limits

- **Not preregistered.** The question came from earlier exploration of the same price data.
- **Survivorship bias.** The 505-stock file appears to list companies in the index at the end of the period. Later winners raise the random-pick average, which could explain part of finding 2.
- The 30-stock set uses index membership at January 2023, so it avoids most of that bias, but it is small and has much less power.
- Shuffling breaks the link between a signal and how volatile its stock is, so part of a difference may reflect volatility.
- Daily bars, long trades, six signals. Overlapping trades are allowed. This does not show that no signal works.
- The general idea that win rate depends on target and stop distance is well known. The contribution here is measuring it, with matched controls and code anyone can rerun.

## Run it

```bash
pip install -r requirements.txt
curl -L -o prices.csv https://raw.githubusercontent.com/plotly/datasets/master/all_stocks_5yr.csv
python study.py prices.csv large_500_stocks_2013_2018
python study.py prices.csv large_500_2013_2015 --end 2015-12-31 --perms 200
python study.py prices.csv large_500_2016_2018 --start 2016-01-01 --perms 200
python plot.py
python -m unittest
```

The 2023-2026 prices came from a broker's data service and are not included here. Any CSV with `date, open, high, low, close, Name` works. That run used `--start 2023-01-01 --perms 1000`.

The tests check the trade rules by hand-made cases, check that random-walk prices rarely produce a false discovery (at most one in five simulated markets), and check that a planted edge is found.

Built with the help of an AI assistant. Education only, not financial advice.
