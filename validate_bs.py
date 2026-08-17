"""
Black-Scholes Accuracy Validation
Compares our implementation against known textbook reference values.
"""
import sys
sys.path.insert(0, '.')
from black_scholes import BlackScholesModel

print("=" * 70)
print("BLACK-SCHOLES MODEL ACCURACY VALIDATION")
print("=" * 70)

# ──────────────────────────────────────────────────────────────────────
# TEST 1: Classic Hull textbook example
# S=42, K=40, T=0.5, r=10%, sigma=20%, q=0
# Expected Call ≈ 4.76, Expected Put ≈ 0.81
# ──────────────────────────────────────────────────────────────────────
bs1 = BlackScholesModel(S=42, K=40, T=0.5, r=0.10, sigma=0.20)
call1 = bs1.call_price()
put1 = bs1.put_price()
print(f"\nTest 1: Hull Textbook (S=42, K=40, T=0.5y, r=10%, σ=20%)")
print(f"  Call: {call1:.4f}  (expected ~4.76)  {'✓ PASS' if abs(call1 - 4.76) < 0.02 else '✗ FAIL'}")
print(f"  Put:  {put1:.4f}  (expected ~0.81)  {'✓ PASS' if abs(put1 - 0.81) < 0.02 else '✗ FAIL'}")

# ──────────────────────────────────────────────────────────────────────
# TEST 2: ATM option (S=K)
# S=100, K=100, T=1.0, r=5%, sigma=30%
# Expected Call ≈ 14.23, Expected Put ≈ 9.35
# ──────────────────────────────────────────────────────────────────────
bs2 = BlackScholesModel(S=100, K=100, T=1.0, r=0.05, sigma=0.30)
call2 = bs2.call_price()
put2 = bs2.put_price()
print(f"\nTest 2: ATM (S=100, K=100, T=1y, r=5%, σ=30%)")
print(f"  Call: {call2:.4f}  (expected ~14.23)  {'✓ PASS' if abs(call2 - 14.23) < 0.05 else '✗ FAIL'}")
print(f"  Put:  {put2:.4f}  (expected ~9.35)   {'✓ PASS' if abs(put2 - 9.35) < 0.05 else '✗ FAIL'}")

# ──────────────────────────────────────────────────────────────────────
# TEST 3: Put-Call Parity check  C - P = S*e^(-qT) - K*e^(-rT)
# This is the fundamental arbitrage identity. If this holds, the
# model is internally consistent.
# ──────────────────────────────────────────────────────────────────────
import math
for S, K, T, r, sigma in [(42, 40, 0.5, 0.10, 0.20), (100, 100, 1.0, 0.05, 0.30), (80000, 75000, 0.15, 0.05, 0.50)]:
    bs = BlackScholesModel(S=S, K=K, T=T, r=r, sigma=sigma)
    lhs = bs.call_price() - bs.put_price()
    rhs = S - K * math.exp(-r * T)
    err = abs(lhs - rhs)
    print(f"\nPut-Call Parity (S={S}, K={K}): LHS={lhs:.4f}, RHS={rhs:.4f}, Error={err:.8f}  {'✓ PASS' if err < 0.001 else '✗ FAIL'}")

# ──────────────────────────────────────────────────────────────────────
# TEST 4: Greeks sanity checks
# ──────────────────────────────────────────────────────────────────────
bs3 = BlackScholesModel(S=100, K=100, T=1.0, r=0.05, sigma=0.30)
print(f"\nTest 4: Greeks (S=100, K=100, T=1y, r=5%, σ=30%)")
print(f"  Call Delta: {bs3.call_delta():.4f}  (expected 0.5 < d < 0.7 for ATM)  {'✓ PASS' if 0.5 < bs3.call_delta() < 0.7 else '✗ FAIL'}")
print(f"  Put Delta:  {bs3.put_delta():.4f}  (expected -0.5 < d < -0.3)        {'✓ PASS' if -0.5 < bs3.put_delta() < -0.3 else '✗ FAIL'}")
print(f"  Gamma:      {bs3.gamma():.6f}  (expected > 0)                       {'✓ PASS' if bs3.gamma() > 0 else '✗ FAIL'}")
print(f"  Vega:       {bs3.vega():.4f}  (expected > 0)                        {'✓ PASS' if bs3.vega() > 0 else '✗ FAIL'}")
print(f"  Call Theta: {bs3.call_theta():.4f}  (expected < 0, time decay)       {'✓ PASS' if bs3.call_theta() < 0 else '✗ FAIL'}")

# ──────────────────────────────────────────────────────────────────────
# TEST 5: BTC-scale numbers (crypto validation)
# S=80000, K=75000, T=56/365, r=5%, sigma=50%
# ──────────────────────────────────────────────────────────────────────
bs4 = BlackScholesModel(S=80000, K=75000, T=56/365, r=0.05, sigma=0.50)
call4 = bs4.call_price()
put4 = bs4.put_price()
print(f"\nTest 5: BTC-Scale (S=$80K, K=$75K, T=56d, r=5%, σ=50%)")
print(f"  Call: ${call4:.2f}")
print(f"  Put:  ${put4:.2f}")
print(f"  Intrinsic Call Value: ${max(0, 80000-75000):.2f}")
print(f"  Time Value: ${call4 - max(0, 80000-75000):.2f}  {'✓ PASS (positive time value)' if call4 > max(0, 80000-75000) else '✗ FAIL'}")

print(f"\n{'=' * 70}")
print("VALIDATION COMPLETE")
print(f"{'=' * 70}")
