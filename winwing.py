"""WINWING Thermocouple & RTD Calculator. See README for assumptions."""
import argparse
import json
import sys

from curves import SEGMENTS
from engineering import COMMANDS, run
from thermal import check, inverse, k_mv, pt_ohm, tc_c, tc_mv

VERSION = "0.2.0"


def main():
    if len(sys.argv) > 1 and sys.argv[1] in COMMANDS:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        try:
            result = run(sys.argv[1:])
            print(json.dumps(dict(ok=True, version=VERSION, data=result),
                             allow_nan=False, ensure_ascii=False))
        except (ValueError, ArithmeticError, OSError) as exc:
            print(json.dumps(dict(ok=False, version=VERSION, error=str(exc))), file=sys.stderr)
            sys.exit(2)
        return
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                  formatter_class=argparse.RawDescriptionHelpFormatter,
                                  epilog="JSON commands (python winwing.py ...):\n" +
                                  "\n".join(COMMANDS.values()))
    cli.add_argument("--version", action="version", version=VERSION)
    cli.add_argument("sensor", choices=(*SEGMENTS, "Pt100", "Pt1000"))
    cli.add_argument("unit", choices=("C", "mV", "ohm"), help="input unit")
    cli.add_argument("value", type=float)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--ice", action="store_true", help="0 degC equivalent")
    mode.add_argument("--cj", type=float, help="raw signal, terminal degC")
    args = cli.parse_args()
    try:
        if args.sensor in SEGMENTS:
            if not args.ice and args.cj is None:
                cli.error("confirm compensation first: --ice or --cj DEGC")
            reference = 0 if args.ice else args.cj
            if args.unit == "C":
                print(tc_mv(args.sensor, args.value) - tc_mv(args.sensor, reference), "mV")
            elif args.unit == "mV":
                print(tc_c(args.sensor, args.value, reference), "degC")
            else:
                cli.error("expected C or mV")
        else:
            if args.ice or args.cj is not None:
                cli.error("cold junction options require a thermocouple")

            def curve(t):
                return pt_ohm(t, int(args.sensor[2:]))

            if args.unit == "C":
                print(curve(args.value), "ohm")
            elif args.unit == "ohm":
                print(inverse(curve, args.value, -200, 850, "ohm"), "degC")
            else:
                cli.error("expected C or ohm")
    except ValueError as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
