"""Field workflows. Calculations stay at full precision until display."""
from decimal import Decimal

from engineering import number, require, run
from thermal import tc_mv

USAGE = {
    "plan": "plan C4 C20 [tc TYPE CJ | pt 100|1000 [L1 L2]] [--ma ... | --c ...] [--tsv]",
    "table": "table tc TYPE CJ | pt 100|1000 [L1 L2] --c T1 [T2 ...] [--tsv]",
    "batch": "batch    (read a JSON array of independent records from standard input)",
    "diagnose": "diagnose list|lag|terminal|lead|display|steady|tc-jump|pt-jump|tc-check|pt-check|correction",
    "template": "template list|log|compare|probe|rfq",
}

DIAGNOSIS = {
    "lag": ("response-time", "升温落后", "对齐时间轴，比较升温、稳态与降温。差值收敛仍可能伴随固定偏差。"),
    "terminal": ("cold-junction", "端子环境变化时偏移", "对照同轮端子温度、铜线过渡位置和原始电势。机柜气温不能替代端温。"),
    "lead": ("lead-resistance", "更换引线后偏移", "核实仪表端子定义、线制与往返线阻或匹配记录。"),
    "display": ("transmitter", "变送器与中控不同", "对齐实测电流和显示时间，分别用两套量程换算。"),
    "steady": ("heat-transfer", "稳定阶段仍有差异", "先核实测点位置、插深、壁温和有效感温段。不同位置可能有温场差。"),
    "tc-jump": ("tc-challenge", "热电偶读数跳变", "对照原始毫伏、采集状态、告警和邻近通道，不插补缺样。"),
    "pt-jump": ("rtd-challenge", "铂电阻读数跳变", "对照原始电阻、通道映射和告警。仅凭跳变不能认定断线。"),
    "tc-check": ("tc-comparison", "热电偶比较", "同一温点分别记录时间、参考值、被测值、升降方向和稳定条件。"),
    "pt-check": ("rtd-comparison", "热电阻比较", "保留同温点同步记录。标称换算不能代替标准器证书。"),
    "correction": ("certificate", "修正值方向", "核对证书定义、修正量单位和仪表中已有的修正。"),
}
TEMPLATES = {
    "log": "时间\t通道\t阶段\t参考 °C\t示值 °C\t原始信号及单位\t已核条件\t未核事项",
    "compare": "项目\t在用件\t候选件\t状态\t所需证据\n" + "\n".join(
        name + "\t待确认\t待确认\t待确认\t待确认"
        for name in ("介质与温区", "分度号与点数", "结构与绝缘", "定位基准与插深",
                     "外径与接口", "端子与通道", "清洗与包装", "逐点校准")),
    "probe": "点号\t现用位置 mm\t候选位置 mm\t通道或端子\t分度号及极性\t验证温点\t差异或待核\n"
             + "\n".join(["\t".join(["待确认"] * 7)] * 5),
    "rfq": "拟用于〔工序和环境〕，现用〔类型、点数〕，常用温区〔待确认〕，峰值及持续时间〔待确认〕。"
           "请按定位基准、插深、外径、接口与出线逐项列明匹配情况和差异。请分列样件数量、验证方案、"
           "逐点校准范围、洁净包装、随货文件、交期、报价条件及未包含项目。",
}


def evaluate(args, trace):
    """Record actual calls only. Never invoke a shell."""
    result = run(args)
    trace.append(args)
    return result


def sensor_args(sensor, t):
    require(len(sensor) >= 2, "specify tc TYPE CJ or pt 100|1000 [L1 L2]")
    kind, model, *params = sensor
    if kind == "tc":
        require(len(params) == 1, "tc needs a reference temperature")
    else:
        require(kind == "pt" and len(params) in (0, 2), "check sensor and lead arguments")
    return [kind, model, "c", str(t), *params]


def plan(argv):
    cmd, *args = argv
    scale = []
    if cmd == "plan":
        require(len(args) >= 2, USAGE[cmd])
        scale, args = args[:2], args[2:]
        require(number(scale[0]) != number(scale[1]) and min(map(number, scale)) >= -273.15,
                "invalid loop endpoints")
    flags = [i for i, x in enumerate(args) if x in ("--ma", "--c")]
    require(len(flags) <= 1, USAGE[cmd])
    unit, points = "mA", ["4", "8", "12", "16", "20"]
    if flags:
        i = flags[0]
        unit = "c" if args[i] == "--c" else "mA"
        args, points = args[:i], args[i+1:]
    require(points and (scale or (args and unit == "c")), USAGE[cmd])
    if args:
        sensor_args(args, 0)
        if args[0] == "tc":
            tc_mv(args[1].upper(), number(args[2]))
        else:
            require(args[1] in ("100", "1000"), "expected 100 or 1000")
            require(all(number(v) >= 0 for v in args[2:]), "negative lead resistance")
    rows = []
    for index, value in enumerate(points, 1):
        row = dict(row=index, input=value, unit=unit, calls=[])
        rows.append(row)
        try:
            if scale:
                loop = evaluate(["loop", unit, value, *scale], row["calls"])
                row.update(t_C=loop["t_C"], target_mA=loop["mA"], measured_mA=None,
                           percent=(loop["mA"]-4)*100/16)
                if not loop["in_range"]:
                    row["warning"] = "超量程，仅数学外推，停止下游换算"
                    continue
            else:
                row["t_C"] = number(value)
            if args:
                data = evaluate(sensor_args(args, row["t_C"]), row["calls"])
                key = "signal_mV" if args[0] == "tc" else "terminal_ohm" if len(args) == 4 else "probe_ohm"
                row[key] = data[key]
        except ValueError as exc:
            row["error"] = str(exc)
    result = summary(rows)
    result["arguments"] = argv
    return result


def as_tsv(result):
    names = {"row": "序号", "percent": "输出比例 %", "t_C": "温度 °C",
             "signal_mV": "信号 mV", "probe_ohm": "净阻 Ω", "terminal_ohm": "端子总阻 Ω",
             "target_mA": "目标 mA", "measured_mA": "实测 mA"}
    rows = result["rows"]
    keys = [k for k in names if any(k in row for row in rows)]
    if set(keys) == {"row", "percent", "t_C", "target_mA", "measured_mA"} and not result["review"]:
        keys = ["target_mA", "t_C"]
    notes = len(keys) > 2 or result["review"]
    lines = ["\t".join([names[k] for k in keys] + (["备注"] if notes else []))]
    for row in rows:
        values = [str(row[k]) if row.get(k) is not None else "" for k in keys]
        if notes:
            values.append(row.get("error") or row.get("warning", ""))
        lines.append("\t".join(values))
    return "\n".join(lines)


def converted(args):
    """Normalize only units that belong to this input direction."""
    cmd, *params = args
    require(cmd in ("tc", "pt", "loop", "temp"), "expected tc, pt, loop or temp")
    index = 1 if cmd in ("tc", "pt") else 0
    require(len(params) >= index + 2, "missing unit or value")
    conversions = {"tc": (("μV", "µV", "uV"), "mv", -3),
                   "pt": (("kΩ", "kohm"), "ohm", 3),
                   "loop": (("μA", "µA", "uA"), "mA", -3)}
    if cmd in conversions:
        aliases, target, exp = conversions[cmd]
        if params[index] == "mV" and cmd == "tc":
            params[index] = "mv"
        if params[index] == "Ω" and cmd == "pt":
            params[index] = "ohm"
        if params[index] in aliases:
            number(params[index+1])
            params[index] = target
            params[index+1] = str(Decimal(params[index+1]).scaleb(exp))
    return [cmd, *params]


def scale_args(value):
    require(isinstance(value, list) and len(value) == 2, "expected [C4, C20]")
    return list(map(str, value))


def record(item, row):
    require(isinstance(item, dict), "expected a JSON object")
    allowed = {"row", "channel", "direction", "command", "tx", "measured_mA", "dcs", "display_C", "compare"}
    require(set(item) <= allowed, "unknown field, see FIELD.md")
    args = item.get("command")
    require(isinstance(args, list) and args, "missing command")
    args = converted(list(map(str, args)))
    trace = row["calls"]
    source = evaluate(args, trace)
    row["source"] = source
    if not set(item).difference({"row", "channel", "direction", "command"}):
        if source.get("in_range") is False:
            row["warning"] = "仅数学外推，核对故障设置"
        return
    require(args[0] in ("tc", "pt") and args[2] in ("mv", "ohm"),
            "loop comparison needs an input signal")
    require(type(item.get("compare", False)) is bool, "compare must be boolean")
    require("tx" in item, "missing transmitter range tx")
    tx = scale_args(item["tx"])
    expected = evaluate(["loop", "c", str(source["t_C"]), *tx], trace)
    row["expected"] = expected
    if not expected["in_range"]:
        row["warning"] = "输入超量程，仅数学外推，停止下游换算"
        return
    if "measured_mA" not in item:
        require(not {"dcs", "display_C"}.intersection(item) and not item.get("compare"),
                "missing measured_mA")
        return
    ma = str(item["measured_mA"])
    actual = evaluate(["loop", "mA", ma, *tx], trace)
    row["transmitter"] = actual
    if not actual["in_range"]:
        row["warning"] = "电流超量程，仅数学外推，停止下游换算"
        return
    if item.get("compare"):
        row["measured_minus_expected_mA"] = number(ma) - expected["mA"]
        row["tx_minus_input_C"] = actual["t_C"] - source["t_C"]
    if "dcs" in item:
        dcs = evaluate(["loop", "mA", ma, *scale_args(item["dcs"])], trace)
        row["control"] = dcs
        if "display_C" in item and item.get("compare"):
            row["display_minus_control_C"] = number(str(item["display_C"])) - dcs["t_C"]
    else:
        require("display_C" not in item, "missing control range dcs")


def summary(rows):
    review = [row["row"] for row in rows if "error" in row or "warning" in row]
    return dict(rows=rows, completed=len(rows)-len(review), review=review)


def batch(items):
    require(isinstance(items, list) and items, "expected a nonempty JSON array")
    rows = []
    for i, item in enumerate(items, 1):
        row = dict(row=item.get("row", i) if isinstance(item, dict) else i, original=item, calls=[])
        rows.append(row)
        try:
            record(item, row)
        except ValueError as exc:
            row["error"] = str(exc)
    return summary(rows)


def workflow(argv):
    cmd, *args = argv
    if cmd in ("table", "plan"):
        return plan(argv)
    require(len(args) == 1, USAGE[cmd])
    key = args[0]
    if cmd == "template":
        require(key == "list" or key in TEMPLATES, USAGE[cmd])
        return list(TEMPLATES) if key == "list" else dict(template=key, text=TEMPLATES[key])
    if key == "list":
        return {k: v[1] for k, v in DIAGNOSIS.items()}
    require(key in DIAGNOSIS, USAGE[cmd])
    topic, symptom, action = DIAGNOSIS[key]
    return dict(symptom=symptom, next_check=action, note=run(["note", topic]))
