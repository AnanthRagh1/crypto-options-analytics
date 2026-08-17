"""
Implied Volatility Solver Validation
Round-trips: pick a known sigma, price the option with Black-Scholes, then solve
IV back out of that price. If the solver is correct, we should recover the
original sigma to within tolerance.
"""
import sys
sys.path.insert(0, '.')
from black_scholes import BlackScholesModel
from implied_vol import implied_volatility

print("=" * 70)
print("IMPLIED VOLATILITY SOLVER VALIDATION")
print("=" * 70)

test_cases = [
    # S,      K,      T,      r,     true_sigma, is_call
    (42,      40,     0.5,    0.10,  0.20,       True),
    (100,     100,    1.0,    0.05,  0.30,       True),
    (100,     100,    1.0,    0.05,  0.30,       False),
    (80000,   75000,  56/365, 0.05,  0.50,       True),   # BTC-scale
    (80000,   90000,  10/365, 0.05,  0.65,       True),   # short-dated OTM (thin vega)
    (80000,   60000,  180/365, 0.05, 0.45,       False),  # deep ITM put
]

all_passed = True

for S, K, T, r, true_sigma, is_call in test_cases:
    bs = BlackScholesModel(S=S, K=K, T=T, r=r, sigma=true_sigma)
    market_price = bs.call_price() if is_call else bs.put_price()

    solved_sigma = implied_volatility(market_price, S, K, T, r, is_call=is_call)

    label = "Call" if is_call else "Put"
    if solved_sigma is None:
        print(f"\n{label} S={S} K={K} T={T:.3f}y true_sigma={true_sigma:.2%}")
        print(f"  ✗ FAIL — solver returned None")
        all_passed = False
        continue

    err = abs(solved_sigma - true_sigma)
    passed = err < 1e-4
    all_passed = all_passed and passed
    print(f"\n{label} S={S} K={K} T={T:.3f}y")
    print(f"  Priced at sigma={true_sigma:.4%} -> market_price={market_price:.4f}")
    print(f"  Solved sigma={solved_sigma:.4%}  Error={err:.2e}  {'✓ PASS' if passed else '✗ FAIL'}")

# Edge case: a quote that violates no-arbitrage bounds (price below intrinsic value)
# should return None rather than a nonsense volatility.
print(f"\nEdge case: arbitrage-violating quote")
bad_price = 0.0001  # Absurdly cheap deep ITM call
result = implied_volatility(bad_price, S=100, K=50, T=1.0, r=0.05, is_call=True)
print(f"  Deep ITM call (S=100,K=50) quoted at {bad_price} -> solved={result}  "
      f"{'✓ PASS (correctly rejected)' if result is None else '✗ FAIL (should be None)'}")
all_passed = all_passed and (result is None)

print(f"\n{'=' * 70}")
print("ALL TESTS PASSED" if all_passed else "SOME TESTS FAILED")
print(f"{'=' * 70}")
