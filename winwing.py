"""WINWING Thermocouple & RTD Calculator. See README for assumptions."""
import argparse
import math

VERSION = "0.1.0"
# NIST Monograph 175, table 7.3.1. Evaluate in microvolts.
_NEG = (0, 39.450128025, .023622373598, -3.2858906784e-4, -4.9904828777e-6,
        -6.7509059173e-8, -5.7410327428e-10, -3.1088872894e-12,
        -1.0451609365e-14, -1.9889266878e-17, -1.6322697486e-20)
_POS = (-17.600413686, 38.921204975, .018558770032, -9.9457592874e-5,
        3.1840945719e-7, -5.6072844889e-10, 5.6075059059e-13,
        -3.2020720003e-16, 9.7151147152e-20, -1.2104721275e-23)


def check(value, lower, upper, unit):
    if not lower <= value <= upper:
        raise ValueError(f"expected {lower} to {upper} {unit}")
    return value


def k_mv(t):
    check(t, -270, 1372, "degC")
    uv = 0.0
    for coefficient in reversed(_NEG if t <= 0 else _POS):
        uv = uv * t + coefficient
    if t > 0:
        uv += 118.5976 * math.exp(-1.183432e-4 * (t - 126.9686)**2)
    return uv / 1000


def pt_ohm(t, r0):
    check(t, -200, 850, "degC")
    if r0 not in (100, 1000):
        raise ValueError("expected Pt100 or Pt1000")
    cold = -4.183e-12 * (t - 100) * t**3 if t < 0 else 0
    return r0 * (1 + .0039083*t - 5.775e-7*t*t + cold)


def inverse(curve, signal, low, high, unit):
    # Accept decimal representations of endpoints within floating-point noise.
    for edge in (low, high):
        limit = curve(edge)
        if abs(signal - limit) <= 4 * math.ulp(limit):
            return float(edge)
    check(signal, curve(low), curve(high), unit)
    for point in (low, 0, high):
        if signal == curve(point):
            return float(point)
    for _ in range(64):
        mid = (low + high) / 2
        if curve(mid) < signal:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--version", action="version", version=VERSION)
    cli.add_argument("sensor", choices=("K", "Pt100", "Pt1000"))
    cli.add_argument("unit", choices=("C", "mV", "ohm"), help="input unit")
    cli.add_argument("value", type=float)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--ice", action="store_true", help="0 degC equivalent")
    mode.add_argument("--cj", type=float, help="raw signal, terminal degC")
    args = cli.parse_args()
    try:
        if args.sensor == "K":
            if not args.ice and args.cj is None:
                cli.error("confirm compensation first: --ice or --cj DEGC")
            offset = k_mv(0 if args.ice else args.cj)

            def curve(t):
                return k_mv(t) - offset

            unit, bounds = "mV", (-270, 1372)
        else:
            if args.ice or args.cj is not None:
                cli.error("cold junction options require K")

            def curve(t):
                return pt_ohm(t, int(args.sensor[2:]))

            unit, bounds = "ohm", (-200, 850)
        if args.unit == "C":
            print(curve(args.value), unit)
        elif args.unit == unit:
            print(inverse(curve, args.value, *bounds, unit), "degC")
        else:
            cli.error("expected C or " + unit)
    except ValueError as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
