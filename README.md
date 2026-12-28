# 热电偶与热电阻换算｜胜翼 WINWING

[English](README.en.md) · v0.3.0 · [测温助手使用说明](SKILL.md) · [公式与来源](NOTICE.md) · [胜翼官网](https://www.szwin-wing.com/)

**R、S、B 贵金属热电偶**和 E、J、K、N、T 型热电偶可在温度与毫伏之间双向换算。Pt100、Pt1000 支持温度与电阻双向换算。使用 Python 3.10+ 标准库，解压后进入含 `winwing.py` 的目录即可离线运行，无需账号。

## v0.3.0 新增现场核对

[插件对照和批处理教程](FIELD.md) · [多点样例](examples.json) · [读数排查](references/diagnosis.md) · [多点探头替代验证](references/selection.md)

```console
python winwing.py plan 0 1200 tc R 25 --tsv
python winwing.py table tc S 0 --c 600 800 1000 --tsv
python winwing.py difference error 0.4 -0.2
python winwing.py mean 1.5 1.5 --common 0.3
python winwing.py diagnose lag
python winwing.py template probe
```

第一条生成 4–20 mA 回路五点表。去掉 `--tsv` 可查看每行实际调用的参数。`batch` 支持多点分行、单位换算、变送器与中控双量程复核。`template probe` 用于核对五个独立空间测点。

热电偶反算仅识别真实端点及其 12 位有效数字显示值，不再放宽量程。线性回路禁止低于绝对零度的输入和外推结果。JSON 命令同时返回本库版本与构建号。

## 先试三种贵金属热电偶

以下三个例子都以 0 °C 为参考端。正算结果按六位小数显示在表中，程序保留更多位数。

```console
python winwing.py R C 1200 --ice
python winwing.py S C 1000 --ice
python winwing.py B C 1200 --ice
python winwing.py R mV 13.227965 --ice
python winwing.py S mV 9.587098 --ice
python winwing.py B mV 6.786427 --ice
```

| 分度号 | 正算温区 °C | 反算温区 °C | 冰点参考示例 |
|---|---:|---:|---|
| R | −50 至 1768.1 | −50 至 1768.1 | 1200 °C → 13.227965 mV |
| S | −50 至 1768.1 | −50 至 1768.1 | 1000 °C → 9.587098 mV |
| B | 0 至 1820 | **250 至 1820** | 1200 °C → 6.786427 mV |
| E | −270 至 1000 | 同正算 | 300 °C → 21.036238 mV |
| J | −210 至 1200 | 同正算 | 200 °C → 10.778746 mV |
| K | −270 至 1372 | 同正算 | 100 °C → 4.096230 mV |
| N | −270 至 1300 | 同正算 | 500 °C → 16.747857 mV |
| T | −270 至 400 | 同正算 | −100 °C → −3.378582 mV |
| Pt100 / Pt1000 | −200 至 850 | 同正算 | 100 °C → 138.5055 / 1385.055 Ω |

**B 型低温段存在多解且灵敏度低。** 本工具将热端反算下限定为 250 °C，按冷端补偿后的等效电势判断。参考端仍可为 0 °C 或 25 °C 等正算范围内的温度。端点请保留完整正算值。

## 分清裸信号和已补偿信号

仪表已折算到冰点时用 `--ice`。裸信号用 `--cj 端子温度`，先确认端子温度和补偿状态。两者必须且只能选一项。正算求 E(热端) − E(端子)，反算求同一方程的根。端子 25 °C 时，K 型裸信号 3.096 mV 对应约 100.000293 °C。

```console
python winwing.py K mV 3.096 --cj 25
python winwing.py Pt100 ohm 138.5055
python winwing.py Pt1000 C -100
```

`C` 表示摄氏温度，`mV` 表示毫伏，`ohm` 表示元件净阻。Pt100 / Pt1000 无需冷端补偿。Windows 可用 `py -3`，Linux / macOS 可用 `python3`。

## 测温助手命令

保留 v0.1.0 的单值输出。使用下列子命令时返回带版本和中间值的 JSON。飞书文档中测温助手的 `winwing-thermal` 命令可将前缀换为 `python winwing.py`。这里提供独立的离线实现，无需连接飞书或安装商店插件。

```console
python winwing.py tc R c 1200 25
python winwing.py tc S mv 9.587098 comp
python winwing.py pt 100 ohm 102 1 1
python winwing.py tol R 1 1200
python winwing.py tol pt100 A 100 film
python winwing.py color B
python winwing.py temp f 32
python winwing.py loop mA 12 -50 150
python winwing.py budget 1.5 1.5
python winwing.py mean 1.5 1.5
python winwing.py flow 10 50
python winwing.py wake 10 6 0.2 100 1000 0.001 0
python winwing.py note list
python winwing.py note reference-tc
python winwing.py --help
```

- 两线 Pt100 总阻 102 Ω、两根引线各 1 Ω 时，扣线后 100 Ω 对应 0 °C。三线补偿取决于仪表电路、端子接法和引线匹配，三线或四线不可照搬两线扣减。
- R 型 1 级在 1200 °C 的新丝允差为 ±1.3 °C。允差温区与标称分度温区各自独立。R、S 在常用 IEC 补偿导线配色下都可能为橙白，须核对线别与标识。
- 两项各 ±1.5 °C，按误差相加用 `budget`，最坏上界为 3 °C。两路等权平均用 `mean`，上界为 1.5 °C。另列的标准不确定度 u 仅适用于独立、零中心矩形分布假设。
- `note list` 列出 32 个中文专题。套管命令只做指定 St 的频率初筛。满管截面均速不能直接确定局部流速。详见[输入要求和边界](SKILL.md)。

## 验证与使用范围

```console
python winwing.py --version
python -B -m unittest -v
python -B build.py
```

输入错误退出码为 2。模型输出为标称值，不能替代单支证书修正、实测校准、合规判定或安全联锁。显示位数不代表精度。请按产品额定范围与实际工况复核。

[测试](test_winwing.py) · [MIT 许可](LICENSE) · 苏州胜翼新材料科技有限公司
