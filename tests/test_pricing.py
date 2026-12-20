import numpy as np
import pytest

from vrp.pricing import call_delta, call_price, gamma, put_price, straddle_delta, straddle_price


def test_known_black_scholes_value():
    # S=K=100, T=1, r=0, sigma=0.2: textbook value 7.9656
    assert call_price(100, 100, 1, 0, 0.2) == pytest.approx(7.9656, abs=1e-4)


def test_put_call_parity():
    S, K, T, r, s = 95.0, 100.0, 0.5, 0.03, 0.25
    assert call_price(S, K, T, r, s) - put_price(S, K, T, r, s) == pytest.approx(S - K * np.exp(-r * T))


def test_delta_and_gamma_match_finite_differences():
    S, K, T, r, s = 102.0, 100.0, 0.3, 0.01, 0.22
    h = 1e-4
    fd_delta = (call_price(S + h, K, T, r, s) - call_price(S - h, K, T, r, s)) / (2 * h)
    fd_gamma = (call_price(S + h, K, T, r, s) - 2 * call_price(S, K, T, r, s) + call_price(S - h, K, T, r, s)) / h ** 2
    assert call_delta(S, K, T, r, s) == pytest.approx(fd_delta, abs=1e-6)
    assert gamma(S, K, T, r, s) == pytest.approx(fd_gamma, rel=1e-4)


def test_atm_straddle_is_twice_call_at_zero_rate():
    assert straddle_price(100, 100, 1, 0, 0.2) == pytest.approx(2 * 7.9656, abs=1e-3)


def test_straddle_delta_near_zero_at_the_money_and_signed_off_it():
    assert abs(straddle_delta(100, 100, 0.08, 0, 0.2)) < 0.1
    assert straddle_delta(110, 100, 0.08, 0, 0.2) > 0.9
    assert straddle_delta(90, 100, 0.08, 0, 0.2) < -0.9
