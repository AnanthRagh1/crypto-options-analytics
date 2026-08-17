# Crypto Options Analytics

Pricing, implied volatility, and risk visualisation for crypto options, built on
live [Deribit](https://docs.deribit.com/) market data.

The interesting problem in options analytics is not implementing Black-Scholes —
that is a closed-form formula anyone can transcribe. It is everything around it:
inverting the formula when the solver is badly conditioned, and knowing which
market quotes deserve to be inverted at all.

Both of those are what this repository is actually about.

## The pricing engine

`black_scholes.py` implements Black-Scholes-Merton with a continuous dividend
yield `q`, which for crypto stands in for the funding/carry term. Calls and puts,
plus the full Greek set: delta, gamma, vega, theta, rho.

Greeks are returned in **market reporting conventions**, not as raw partial
derivatives — vega per 1% move in volatility, theta per calendar day, rho per 1%
move in rates. This matters because a vega of `0.42` and a vega of `42` are the
same number under different conventions, and mixing them silently is one of the
easier ways to misstate a book's risk.

## Inverting the formula

`implied_vol.py` solves for the volatility that reprices a contract to its
quoted market price. This is the inverse of pricing: given what the market is
paying, back out the volatility the market implies.

The solver runs in two stages:

1. **Newton-Raphson**, seeded at 50% vol. Converges in a handful of iterations
   near the money, where vega is large and the price-vol relationship is close
   to linear.
2. **Brent's method** as a bracketed fallback, when Newton fails.

Newton fails more often than textbook treatments suggest, and the failure modes
are handled explicitly rather than left to diverge:

- **Vega collapse.** Deep ITM/OTM or near expiry, vega approaches zero and the
  Newton step `diff / vega` explodes. The solver detects `vega < 1e-8` and hands
  off to Brent rather than returning a number produced by dividing by noise.
- **Escaping sane bounds.** If an iterate steps to a negative volatility or above
  1000%, the solver abandons Newton instead of walking somewhere meaningless.
- **No-arbitrage violations.** If no positive volatility in `[0.0001, 5.0]` can
  reproduce the quoted price, the function returns `None`. A quote below
  intrinsic value has no implied volatility — the honest answer is that the
  quote is broken, not a number.

Returning `None` rather than a plausible-looking float is the deliberate choice
throughout. A missing IV is recoverable; a fabricated one propagates silently
into the surface and every risk number computed from it.

## The liquidity filter

`volatility_surface.py` builds the smile by solving IV per strike across an
expiry. The part worth reading is the filter:

```python
volume = row.get('volume', 0) or 0
open_interest = row.get('openInterest', 0) or 0
if volume <= 0 and open_interest <= 0:
    continue
```

Strikes with **zero volume and zero open interest are excluded entirely.**

The reasoning: on illiquid strikes, quotes go stale. A wide, untraded ask sitting
far above fair value will invert perfectly happily to a 200%+ implied volatility.
The solver is not wrong — it faithfully reports the volatility implied by the
price it was given. The *price* is the problem.

Without this filter the wings of the smile fill with garbage, and because the
garbage looks like a plausible volatility skew, nothing downstream flags it. This
is the general shape of the failure mode that matters most in this kind of work:
correct code, untrustworthy input, confident wrong output.

Smile interpolation is linear across solved strikes and held flat beyond the
observed range, falling back to a fixed volatility when fewer than two strikes
solve.

## Modelling assumptions and limits

Stated plainly, because a model whose assumptions aren't written down is a model
nobody can check:

- **Log-normal underlying, constant volatility to expiry.** Black-Scholes'
  standing assumption. Visibly violated by the smile the tool itself plots — the
  existence of skew *is* the evidence the model is wrong. It remains useful as a
  quoting convention and a common language for comparing contracts, not as a
  belief about the price process.
- **European exercise.** Correct for Deribit options; would be wrong for American
  equity options.
- **Risk-free rate fixed at 5%** as a crypto proxy. There is no clean risk-free
  rate in crypto; funding rates would be the more defensible input.
- **No transaction costs, slippage, or fees** in projected returns. Screener ROI
  figures are therefore upper bounds, not expectations.
- **Deribit's DVOL index** is used as the volatility input where a chain-implied
  figure isn't available.
- **Quotes are converted from crypto-denominated to USD** via the underlying
  price. Deribit quotes options in the underlying coin; missing this conversion
  produces prices wrong by four orders of magnitude.

## What it computes

| Endpoint | What it shows |
|---|---|
| `/api/smile` | Implied volatility against strike for an expiry |
| `/api/surface` | Volatility across strike and expiry |
| `/api/monte-carlo` | Simulated terminal price distributions |
| `/api/pnl-surface` | Position P&L across price and time |
| `/api/multi-pnl-surface` | Same, for multi-leg structures |
| `/api/dominance-surface` | Which of several structures wins, by region |
| `/api/multi-decay` | Time decay across several strikes together |
| `/api/screen` | Contracts ranked by projected return to a price target |
| `/api/trajectory` | Position value across price scenarios to expiry |

## Architecture

```
main.py              FastAPI application, ~15 endpoints
black_scholes.py     BSM pricing and Greeks
implied_vol.py       Newton-Raphson with Brent fallback
volatility_surface.py Smile construction, liquidity filtering, interpolation
screener.py          Return projection across a chain
trajectory.py        Position value under price scenarios
deribit_fetcher.py   Deribit v2 REST: index, DVOL, chains, expiries
data_fetcher.py      yfinance equities, realised vol, rate proxy
database.py          SQLAlchemy models for history and bookmarks
validate_bs.py       Pricing validation against known values
validate_iv_solver.py Round-trip validation: price -> IV -> price
frontend/            Next.js 16, React 19, TypeScript, 14 Plotly components
```

Pricing and IV both have dedicated validation scripts, kept separate from the
implementations. The IV validation is a round trip: price a contract at a known
volatility, invert the resulting price, and confirm the original volatility comes
back.

## Running it

Backend:

```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Frontend:

```bash
cd frontend && npm install && npm run dev
```

Then open `http://localhost:3000`. The API serves on port 8000. No API key is
needed — every Deribit endpoint used here is public.

## Known limitations

- Historical volatility from yfinance uses a simple close-to-close estimator;
  Garman-Klass or Yang-Zhang would use the intraday range and be less noisy.
- The screener assumes the target price is reached at a specified time, holding
  volatility fixed. Real repricing would move IV too, usually against the holder.
- No position-level portfolio aggregation yet — Greeks are per-contract.
- No historical IV rank or percentile, so there is no context for whether current
  volatility is high or low.

## Next

- Portfolio-level Greeks and Value at Risk (historical, parametric, Monte Carlo)
- Realised vs implied volatility spread, and a backtest of the premium
- SABR or SVI fitting, to replace linear interpolation with an arbitrage-free
  smile
