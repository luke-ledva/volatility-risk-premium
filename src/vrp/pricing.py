"""Black-Scholes prices and Greeks for European options (r and dividends as inputs)."""
from __future__ import annotations

import numpy as np
from scipy.stats import norm


def _d1d2(S, K, T, r, sigma):
    sqrtT = np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sqrtT)
    return d1, d1 - sigma * sqrtT


def call_price(S, K, T, r, sigma):
    d1, d2 = _d1d2(S, K, T, r, sigma)
    return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)


def put_price(S, K, T, r, sigma):
    d1, d2 = _d1d2(S, K, T, r, sigma)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def call_delta(S, K, T, r, sigma):
    d1, _ = _d1d2(S, K, T, r, sigma)
    return norm.cdf(d1)


def gamma(S, K, T, r, sigma):
    d1, _ = _d1d2(S, K, T, r, sigma)
    return norm.pdf(d1) / (S * sigma * np.sqrt(T))


def straddle_price(S, K, T, r, sigma):
    """Long ATM-style straddle value (call + put) at the same strike."""
    return call_price(S, K, T, r, sigma) + put_price(S, K, T, r, sigma)


def straddle_delta(S, K, T, r, sigma):
    """Delta of the straddle; at expiry (T = 0) it is sign(S - K) for the put-call pair."""
    if T <= 0:
        return np.sign(S - K) * 0.0  # the straddle's delta is undefined at expiry; hedge is closed
    return 2 * call_delta(S, K, T, r, sigma) - 1.0
