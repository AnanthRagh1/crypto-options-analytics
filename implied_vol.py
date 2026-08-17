import math
from scipy.optimize import brentq
from black_scholes import BlackScholesModel


def _price_and_vega(S, K, T, r, sigma, is_call, q):
    bs = BlackScholesModel(S, K, T, r, sigma, q)
    price = bs.call_price() if is_call else bs.put_price()
    # bs.vega() is scaled per 1% vol move; undo that to get the true dPrice/dSigma for Newton-Raphson
    vega = bs.vega() * 100
    return price, vega


def _implied_vol_newton(market_price, S, K, T, r, is_call, q, initial_guess=0.5, tol=1e-6, max_iter=50):
    sigma = initial_guess
    for _ in range(max_iter):
        price, vega = _price_and_vega(S, K, T, r, sigma, is_call, q)
        diff = price - market_price
        if abs(diff) < tol:
            return sigma
        if vega < 1e-8:
            return None  # flat vega (deep ITM/OTM or near expiry) -> Newton-Raphson won't converge reliably
        sigma -= diff / vega
        if sigma <= 0 or sigma > 10:
            return None  # stepped outside a sane volatility range, bail to the bracketed solver
    return None


def _implied_vol_brent(market_price, S, K, T, r, is_call, q, lower=1e-4, upper=5.0):
    def objective(sigma):
        bs = BlackScholesModel(S, K, T, r, sigma, q)
        price = bs.call_price() if is_call else bs.put_price()
        return price - market_price

    lo_val = objective(lower)
    hi_val = objective(upper)
    if lo_val * hi_val > 0:
        return None  # market price is outside what's reachable for any positive vol -> stale/crossed quote
    return brentq(objective, lower, upper, xtol=1e-6)


def implied_volatility(market_price, S, K, T, r, is_call=True, q=0.0):
    """
    Solve for the volatility sigma such that BlackScholesModel(S, K, T, r, sigma, q)
    reprices to market_price. This is the inverse of the pricing formula: given what
    the market is actually paying for a contract, back out the vol the market implies.

    Tries Newton-Raphson first (fast, converges in a handful of iterations near ATM).
    Falls back to Brent's bracketed root-finder when Newton fails to converge, which
    happens near expiry or deep ITM/OTM where vega collapses toward zero.
    Returns None if no positive volatility can reproduce the given market price
    (e.g. the quote violates no-arbitrage bounds).
    """
    if market_price <= 0 or T <= 0:
        return None

    sigma = _implied_vol_newton(market_price, S, K, T, r, is_call, q)
    if sigma is not None:
        return sigma

    return _implied_vol_brent(market_price, S, K, T, r, is_call, q)
