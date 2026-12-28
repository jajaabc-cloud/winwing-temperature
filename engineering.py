"""Offline JSON commands for WINWING temperature checks."""
import json
import math
import re
from pathlib import Path

from thermal import check, inverse, pt_ohm, tc_inverse, tc_mv

COMMANDS = {
    "tc": "tc TYPE c|mv VALUE COLD_C|comp",
    "pt": "pt 100|1000 c|ohm VALUE [LEAD1_OHM LEAD2_OHM]",
    "temp": "temp c|f|k VALUE",
    "tol": "tol TYPE 1|2|3 T_C   or   tol pt100|pt1000 AA|A|B T_C film|wire",
    "color": "color TYPE",
    "budget": "budget LIMIT_C LIMIT_C ...",
    "mean": "mean LIMIT_C LIMIT_C ... [--common SHARED_LIMIT_C]",
    "difference": "difference error|limit FIRST_C SECOND_C",
    "sweep": "sweep TIP_MM END_M_S ST INSTALLED_HZ START_M_S",
    "loop": "loop mA|c VALUE LOW_C HIGH_C",
    "flow": "flow ACTUAL_M3_H PIPE_ID_MM",
    "wake": "wake TIP_MM V_M_S ST [FN_HZ|- [RHO_KG_M3 MU_PA_S [START_V_M_S]]]",
    "note": "note TOPIC   (note list for all topics)",
    "about": "about",
}
COLORS = dict(B="灰", E="紫", J="黑", K="绿", N="粉", R="橙", S="橙", T="棕")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(s):
    require(len(s) <= 30 and re.fullmatch(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]{1,2})?", s),
            "expected a finite decimal")
    value = float(s)
    require(value == 0 or 1e-14 <= abs(value) <= 1e12, "check magnitude and units")
    return value


def positive(s):
    x = number(s)
    require(x > 0, "expected a positive number")
    return x


def tolerance(k, grade, t, build=None):
    result = dict(type=k, grade=grade, t_C=t)
    if k in ("PT100", "PT1000"):
        require(build in ("wire", "film"), "specify wire or film")
        specs = {"AA": (.1, .0017, (-50, 250), (0, 150)),
                 "A": (.15, .002, (-100, 450), (-30, 300)),
                 "B": (.3, .005, (-196, 600), (-50, 500))}
        require(grade in specs, "expected AA, A or B")
        a, b, wire, film = specs[grade]
        bounds = wire if build == "wire" else film
        limit = a + b * abs(t)
        result.update(build=build, basis="IEC 60751 工业温度计，核对结构与产品温区")
    else:
        require(k in COLORS and build is None, "check thermocouple type and arguments")
        require(grade in ("1", "2", "3"), "expected class 1, 2 or 3")
        result.update(basis="IEC 60584-1 新丝允差，不含使用漂移")
        if k in ("R", "S"):
            require(grade != "3", "R/S support classes 1 and 2")
            bounds = (0, 1600)
            limit = (1 + .003 * max(0, t - 1100) if grade == "1"
                     else max(1.5, .0025 * t))
        elif k == "B":
            require(grade != "1", "B supports classes 2 and 3")
            bounds = (600, 1700)
            limit = .0025 * t if grade == "2" else max(4, .005 * t)
        else:
            ceilings = {"E": (800, 900), "J": (750, 750), "K": (1000, 1200),
                        "N": (1000, 1200), "T": (350, 350)}
            require(k != "J" or grade != "3", "J supports classes 1 and 2")
            bounds = (-200, 40) if grade == "3" else (-40, ceilings[k][int(grade)-1])
            floor = (.5 if k == "T" else 1.5) if grade == "1" else (1 if k == "T" else 2.5)
            limit = max(floor, {"1": .004, "2": .0075, "3": .015}[grade] * abs(t))
    check(t, *bounds, "degC")
    return dict(result, range_C=bounds, limit_C=limit)


def wake(args):
    diameter = positive(args[0]) / 1000
    v, st = number(args[1]), positive(args[2])
    require(v >= 0 and st <= 1, "expected v >= 0 and 0 < St <= 1")
    fs = st * v / diameter
    data = dict(tip_mm=diameter * 1000, v_m_s=v, St=st, transverse_Hz=fs,
                inline_Hz=2 * fs, basis="给定 St 的运动学初筛。频率交会不能判定共振、强度或合规。")
    if len(args) >= 4 and args[3] != "-":
        fn = positive(args[3])
        data.update(installed_fn_Hz=fn, ratio_transverse=fs / fn, ratio_inline=2 * fs / fn,
                    match_inline_m_s=fn * diameter / (2 * st), match_transverse_m_s=fn * diameter / st)
    if len(args) >= 6:
        rho, mu = map(positive, args[4:6])
        data.update(Re=rho * v * diameter / mu, dynamic_Pa=rho * v**2 / 2)
        if data["Re"] < 50:
            data["caution"] = "低 Re 时可能没有周期性脱涡"
    if len(args) == 7:
        start = number(args[6])
        require(start >= 0 and "installed_fn_Hz" in data, "need installed frequency and start >= 0")
        return crossings(data, start)
    return data


def crossings(data, start):
    require(start >= 0, "expected nonnegative start speed")
    v = data["v_m_s"]
    data["sweep_m_s"] = [start, v]
    events = []
    for axis in ("inline", "transverse"):
        speed = data[f"match_{axis}_m_s"]
        crossed = min(start, v) - 1e-12 <= speed <= max(start, v) + 1e-12
        data["crossed_" + axis] = crossed
        if crossed:
            events.append(dict(axis=axis, speed_m_s=speed, at_end=abs(speed-v) <= 1e-12))
    data["crossings"] = sorted(events, key=lambda event: event["speed_m_s"], reverse=start > v)
    return data


def run(argv):
    cmd, *args = argv

    def arity(*counts):
        require(len(args) in counts, COMMANDS[cmd])

    if cmd == "tc":
        arity(4)
        sensor, unit, value, ref = args
        k, x = sensor.upper(), number(value)
        require(unit in ("c", "mv") and (ref != "comp" or unit == "mv"), COMMANDS[cmd])
        cold = 0 if ref == "comp" else number(ref)
        offset = tc_mv(k, cold)
        t, rounded = (x, False) if unit == "c" else tc_inverse(k, x, cold)
        standard = tc_mv(k, t) if unit == "c" or rounded else x + offset
        signal = standard - offset if unit == "c" or rounded else x
        return dict(type=k, t_C=t, signal_mV=signal, reference_C=cold, cold_mV=offset,
                    standard_mV=standard,
                    mode="已补偿至冰点" if ref == "comp" else "热端电势减参考端电势",
                    basis="ITS-90 标称分度，非实测校准值" + ("。按端点显示值反算" if rounded else ""))
    if cmd == "pt":
        arity(3, 5)
        sensor, unit, value, *leads = args
        require(sensor in ("100", "1000") and unit in ("c", "ohm"), COMMANDS[cmd])
        total_leads = sum(check(number(a), 0, 1e12, "ohm") for a in leads)
        x = number(value)

        def curve(t):
            return pt_ohm(t, int(sensor))

        probe = curve(x) if unit == "c" else x - total_leads
        t = x if unit == "c" else inverse(curve, probe, -200, 850, "ohm")
        terminal = probe + total_leads if unit == "c" else x
        raw = None if terminal > curve(850) else inverse(curve, terminal, -200, 850, "ohm")
        return dict(type="Pt" + sensor, t_C=t, probe_ohm=probe, total_leads_ohm=total_leads,
                    terminal_ohm=terminal, uncorrected_C=raw, bias_C=None if raw is None else raw-t,
                    basis="IEC 60751 标称 CVD，仅两线接法可扣往返线阻")
    if cmd == "tol":
        arity(3, 4)
        return tolerance(args[0].upper(), args[1].upper(), number(args[2]), *args[3:])
    if cmd == "color":
        arity(1)
        k = args[0].upper()
        require(k in COLORS, "expected B E J K N R S T")
        return dict(type=k, positive=COLORS[k], negative="白",
                    basis="IEC 60584-3 延长或补偿导线常见芯线配色。核对线别和标识，颜色不能区分 R/S。")
    if cmd == "difference":
        arity(3)
        mode, a, b = args
        require(mode in ("error", "limit"), COMMANDS[cmd])
        if mode == "error":
            return dict(error_C=number(a)-number(b), basis="T1−T2 的实际误差为 e1−e2，偏差按示值减真值定义")
        return dict(run(["budget", a, b]), model="difference",
                    basis="只有两项绝对限值时，和为最坏绝对上界。u 仅适用于独立零中心矩形分布。")
    if cmd == "sweep":
        arity(5)
        require(args[3] != "-", "sweep needs an installed frequency in Hz")
        result = wake(args[:4])
        return crossings(result, number(args[4]))
    if cmd in ("budget", "mean"):
        common = 0
        if cmd == "mean" and args[-2:-1] == ["--common"]:
            common = check(number(args[-1]), 0, 1e12, "degC")
            args = args[:-2]
        require(2 <= len(args) <= 12, "expected 2 to 12 error limits")
        limits = [check(number(a), 0, 1e12, "degC") for a in args]
        divisor = len(limits) if cmd == "mean" else 1
        return dict(model=cmd, limits_C=limits, common_limit_C=common,
                    worst_case_C=math.fsum(limits) / divisor + common,
                    u_independent_rectangular_C=math.hypot(math.hypot(*limits) / divisor, common) / math.sqrt(3),
                    basis="最坏同向上界与标准不确定度 u 分列。u 假设各项独立且服从零中心矩形分布。")
    if cmd == "temp":
        arity(2)
        unit, value = args
        x = number(value)
        require(unit in ("c", "k", "f"), COMMANDS[cmd])
        require(x >= {"c": -273.15, "k": 0, "f": -459.67}[unit], "below absolute zero")
        c = {"c": x, "f": (x - 32) * 5 / 9, "k": x - 273.15}[unit]
        return dict(celsius=c, fahrenheit=c * 1.8 + 32, kelvin=max(0, c + 273.15))
    if cmd == "loop":
        arity(4)
        unit = args[0]
        x, low, high = map(number, args[1:])
        require(unit in ("mA", "c") and low != high and min(low, high) >= -273.15, COMMANDS[cmd])
        ratio = (x-4)/16 if unit == "mA" else (x-low)/(high-low)
        t = x if unit == "c" else low if x == 4 else high if x == 20 else low + ratio * (high-low)
        require(t >= -273.15, "below absolute zero, check loop range and fault settings")
        return dict(t_C=t, mA=x if unit == "mA" else 4 + 16*ratio, in_range=0 <= ratio <= 1,
                    basis="线性 4–20 mA，超量程仅为数学外推，请核对故障电流设置")
    if cmd == "flow":
        arity(2)
        q, diameter = number(args[0]), positive(args[1])
        require(q >= 0, "expected nonnegative flow")
        return dict(v_m_s=q/3600/(math.pi * (diameter/2000)**2),
                    basis="满管工况体积流量除以圆截面积，截面均速不能确定局部流速")
    if cmd == "wake":
        arity(3, 4, 6, 7)
        return wake(args)
    if cmd == "note":
        arity(1)
        notes = json.loads(Path(__file__).with_name("notes.json").read_text(encoding="utf-8"))
        if args[0] == "list":
            return {key: item["title"] for key, item in notes.items()}
        require(args[0] in notes, "unknown topic, use note list")
        return dict(topic=args[0], **notes[args[0]])
    if cmd == "about":
        arity(0)
        return dict(provider="苏州胜翼新材料科技有限公司", site="https://www.szwin-wing.com/contact",
                    disclosure="本工具由苏州胜翼新材料科技有限公司提供。以下为提供方自述。",
                    scope="半导体工艺炉热电偶、石英保护管及多点测温定制需核对图纸、洁净要求、校准数据与样件。")
    raise ValueError("unknown command")
