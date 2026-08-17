import numpy as np
import pandas as pd
from implied_vol import implied_volatility


def build_smile(chain_df, S, T, r, is_call=True, q=0.0):
    """
    Given an option chain (one expiry) with strike/bid/ask/lastPrice columns,
    solve implied volatility per-strike from the actual traded/quoted price
    instead of trusting a single flat market-wide vol figure.

    Returns a DataFrame of [strike, market_price, implied_vol], sorted by
    strike, containing only strikes where a valid IV could be solved.

    Strikes with zero volume AND zero open interest are skipped entirely.
    Untraded quotes on illiquid strikes are frequently stale -- inverting them
    produces nonsense IVs (e.g. a wide, untraded ask far above fair value can
    solve to 200%+) even though the solver itself is working correctly. Only
    strikes with real trading activity are trustworthy enough to build a smile
    from, matching the liquidity filter already used in app.py's CLI screener.
    """
    rows = []
    for _, row in chain_df.iterrows():
        strike = row['strike']

        volume = row.get('volume', 0) or 0
        open_interest = row.get('openInterest', 0) or 0
        if volume <= 0 and open_interest <= 0:
            continue

        market_price = row.get('ask')
        if pd.isna(market_price) or market_price <= 0:
            market_price = row.get('lastPrice')
        if pd.isna(market_price) or market_price <= 0:
            continue

        iv = implied_volatility(market_price, S, strike, T, r, is_call=is_call, q=q)
        if iv is None:
            continue

        rows.append({'strike': strike, 'market_price': market_price, 'implied_vol': iv})

    smile = pd.DataFrame(rows).sort_values(by='strike').reset_index(drop=True)
    return smile


def smile_interpolator(smile_df, fallback_vol):
    """
    Returns a callable K -> implied_vol, linearly interpolated across the solved
    smile and held flat beyond the observed strike range. Falls back to a fixed
    vol entirely if fewer than 2 strikes solved (not enough points to interpolate).
    """
    if smile_df is None or len(smile_df) < 2:
        return lambda K: fallback_vol

    strikes = smile_df['strike'].to_numpy()
    ivs = smile_df['implied_vol'].to_numpy()

    def interpolate(K):
        return float(np.interp(K, strikes, ivs))

    return interpolate
