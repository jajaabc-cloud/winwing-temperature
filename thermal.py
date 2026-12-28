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
    uv = 0.0
    for coefficient in reversed(coefficients):
        uv = uv * t + coefficient
    if sensor == "K" and t > 0:
        uv += 118.5976 * math.exp(-1.183432e-4 * (t - 126.9686)**2)
    return uv / 1000


def k_mv(t):
    return tc_mv("K", t)


def tc_c(sensor, signal, reference):
    """Invert the difference directly to preserve rounded endpoint inputs."""
    offset = tc_mv(sensor, reference)
    lo = 250 if sensor == "B" else MIN_C[sensor]
    hi = SEGMENTS[sensor][-1][0]
    unit = "mV (B inverse: 250 to 1820 degC)" if sensor == "B" else "mV"
    # Rounding differs between evaluations in mV and microvolts.
    # Preserve exact joins before bisection across rounded segments.
    for edge, _ in SEGMENTS[sensor][:-1]:
        if signal == tc_mv(sensor, edge) - offset:
            return float(edge)
    return inverse(lambda t: tc_mv(sensor, t) - offset, signal, lo, hi, unit,
                   endpoint_tol=5e-11)


def pt_ohm(t, r0):
    check(t, -200, 850, "degC")
    if r0 not in (100, 1000):
        raise ValueError("expected Pt100 or Pt1000")
    cold = -4.183e-12 * (t - 100) * t**3 if t < 0 else 0
    return r0 * (1 + .0039083*t - 5.775e-7*t*t + cold)


def inverse(curve, signal, low, high, unit, *, endpoint_tol=0.0):
    # Accept decimal representations of endpoints within floating-point noise.
    for edge in (low, high):
        limit = curve(edge)
        if abs(signal - limit) <= max(endpoint_tol, 4 * math.ulp(limit)):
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
