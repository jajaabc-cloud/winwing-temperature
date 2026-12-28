"""WINWING Thermocouple & RTD Calculator. See README for assumptions."""
import argparse
import math
import json
import sys

from curves import SEGMENTS
from engineering import COMMANDS, run
from field import USAGE, as_tsv, batch, workflow
from thermal import check, displayed, inverse, k_mv, pt_ohm, tc_c, tc_mv

VERSION = "0.3.0"
BUILD = "20261228.1"
HELP = {**COMMANDS, **USAGE}


def serialize(data):
    if isinstance(data, float):
        return displayed(data)
    if isinstance(data, (list, tuple)):
        return [serialize(v) for v in data]
    if isinstance(data, dict):
        return {k: v if k in ("original", "calls") else serialize(v) for k, v in data.items()}
    return data


def read_batch():
    def invalid(_):
        raise ValueError("expected finite JSON numbers")

    def finite(value):
        x = float(value)
        return x if math.isfinite(x) else invalid(value)

    stream = getattr(sys.stdin, "buffer", sys.stdin)
    raw = stream.read()
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8-sig")
    return batch(json.loads(raw, parse_constant=invalid, parse_float=finite))


def structured(argv):
    cmd = argv[0]
    if cmd == "--help-json" and len(argv) == 1:
        return list(HELP.values()) + ["note " + "|".join(run(["note", "list"]))]
    if cmd == "batch" and len(argv) == 1:
        return read_batch()
    if cmd in USAGE and cmd != "batch":
        return workflow(argv)
    if cmd in COMMANDS:
        return run(argv)
    raise ValueError("check command and arguments with --help")


def json_cli(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    meta = dict(version=VERSION, build=BUILD)
    tsv = argv[0] in ("plan", "table") and argv[-1] == "--tsv"
    try:
        result = serialize(structured(argv[:-1] if tsv else argv))
        if tsv:
            print(as_tsv(result))
        else:
            print(json.dumps(dict(ok=True, **meta, data=result), allow_nan=False, ensure_ascii=False))
    except (OSError, ArithmeticError, json.JSONDecodeError, ValueError) as exc:
        internal = isinstance(exc, (OSError, ArithmeticError))
        message = "check package and runtime" if internal else str(exc)
        print(json.dumps(dict(ok=False, **meta, error=message)), file=sys.stderr)
        sys.exit(1 if internal else 2)


def main():
    if len(sys.argv) > 1 and (sys.argv[1] in HELP or sys.argv[1] == "--help-json"):
        return json_cli(sys.argv[1:])
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                  formatter_class=argparse.RawDescriptionHelpFormatter,
                                  epilog="JSON commands (python winwing.py ...):\n" +
                                  "\n".join(HELP.values()))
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
