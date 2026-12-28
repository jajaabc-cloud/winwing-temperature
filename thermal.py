"""Nominal ITS-90 and industrial platinum conversions."""
import math

from curves import MIN_C, SEGMENTS


def check(value, lower, upper, unit):
    if not lower <= value <= upper:
        raise ValueError(f"expected {lower} to {upper} {unit}")
    return value


def tc_mv(sensor, t):
    """Nominal mV with a 0 degC reference."""
    if sensor not in SEGMENTS:
        raise ValueError("expected B E J K N R S T")
    rows = SEGMENTS[sensor]
    check(t, MIN_C[sensor], rows[-1][0], "degC")
    coefficients = next(cs for end, cs in rows if t <= end)
    mv = 0.0
    for coefficient in reversed(coefficients):
        mv = mv * t + coefficient
    if sensor == "K" and t > 0:
        mv += 0.1185976 * math.exp(-1.183432e-4 * (t - 126.9686)**2)
    return mv


def k_mv(t):
    return tc_mv("K", t)


def displayed(x):
    """The connector serializes numeric fields with 12 significant digits."""
    return 0.0 if abs(x) < 1e-13 else float(format(x, ".12g"))


def tc_inverse(sensor, signal, reference):
    """Return temperature and whether an endpoint display value was recognized."""
    offset = tc_mv(sensor, reference)
    lo = 250 if sensor == "B" else MIN_C[sensor]
    hi = SEGMENTS[sensor][-1][0]

    def curve(t):
        return tc_mv(sensor, t) - offset

    for edge in (lo, hi):
        exact = curve(edge)
        if signal == exact or signal == displayed(exact):
            return float(edge), signal != exact
    if sensor == "B" and signal < curve(lo):
        raise ValueError("B inverse requires 250 to 1820 degC after compensation")
    check(signal, curve(lo), curve(hi), "mV at current reference")
    for edge, _ in SEGMENTS[sensor][:-1]:
        if signal == curve(edge):
            return float(edge), False
    return inverse(curve, signal, lo, hi, "mV", ulps=0), False


def tc_c(sensor, signal, reference):
    return tc_inverse(sensor, signal, reference)[0]


def pt_ohm(t, r0):
    check(t, -200, 850, "degC")
    if r0 not in (100, 1000):
        raise ValueError("expected Pt100 or Pt1000")
    cold = -4.183e-12 * (t - 100) * t**3 if t < 0 else 0
    return r0 * (1 + .0039083*t - 5.775e-7*t*t + cold)


def inverse(curve, signal, low, high, unit, *, ulps=4):
    # Accept decimal representations of endpoints within floating-point noise.
    for edge in (low, high):
        limit = curve(edge)
        if abs(signal - limit) <= ulps * math.ulp(limit):
            return float(edge)
    check(signal, curve(low), curve(high), unit)
    if low <= 0 <= high and signal == curve(0):
        return 0.0
    for _ in range(64):
        mid = (low + high) / 2
        if curve(mid) < signal:
            low = mid
        else:
            high = mid
    return (low + high) / 2
