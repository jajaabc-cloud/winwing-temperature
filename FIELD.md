# 现场核对与插件功能对照

本库是胜翼测温助手的独立 Python 实现。对照对象为飞书命令行说明中的 winwing-thermal 2.0.0，构建 20261227.1，以及同版的五份使用指南。平台账号、授权、安装状态与对话记录均由宿主管理。离线运行不会连接平台，也不能证明宿主连接正常。

| 工作内容 | 离线命令或资料 |
|---|---|
| 热电偶、铂电阻、温标与电流 | `tc`、`pt`、`temp`、`loop` |
| 允差、颜色、误差限 | `tol`、`color`、`budget`。另有 `difference`、`mean` |
| 平均流速、套管激励与交会 | `flow`、`wake`、`sweep` 和[频率初筛](references/wake.md) |
| 知识与提供方 | `note`、`about` 和[32 个主题](references/topics.md) |
| 五点表、分度表、逐行复核 | `plan`、`table`、`batch` 和[现场核对](references/field.md) |
| 读数异常、校准对比 | `diagnose`、`template log` 和[排查指南](references/diagnosis.md) |
| 五点炉温探头、规格对照、询价 | `template probe`、`template compare`、`template rfq` 和[替代验证](references/selection.md) |

## 生成五点表和分度表

```console
python winwing.py plan 200 0 --tsv
python winwing.py plan 0 1200 tc R 25 --tsv
python winwing.py plan 0 200 pt 100 1 1 --ma 20 12 4 --tsv
python winwing.py plan 0 200 pt 100 --c 30 90 140
python winwing.py table tc S 0 --c 600 800 1000 --tsv
```

`plan` 首两项为 4 和 20 mA 对应的温度，保留端点顺序。默认按 4、8、12、16、20 mA 换算。`--ma` 或 `--c` 可指定原始顺序的目标点。热电偶必须明确参考端温度。Pt 可选两条引线的阻值，给出时输出端子总阻。每点按未舍入温度求信号。`table` 只需传感器条件和温点。

最后附 `--tsv` 可把制表符分列的结果粘贴到表格软件，实测栏留空。去掉该参数返回含逐行计算依据的 JSON。`completed` 为正常完成数，`review` 为需复核的行号。表中有错误时，成功处理一批数据不等于每行都有有效结果。

## 从原始信号核对到显示值

使用[合成示例](examples.json)。PowerShell 7 可在项目目录运行

```powershell
Get-Content -Raw -Encoding utf8 examples.json | python winwing.py batch
```

Linux、macOS 和 Windows 命令提示符可运行 `python winwing.py batch < examples.json`。标准输入为 UTF-8 JSON 数组。命令行不读取任意路径，不执行输入中的程序。

| 字段 | 填写方式 |
|---|---|
| `row`、`channel`、`direction` | 可选。原行号、通道与升降方向，仅作本次记录。使用去标识化通道名。 |
| `command` | 必填。以数组传入一条 `tc`、`pt`、`loop` 或 `temp` 的命令和参数。保留原小数位时用字符串。 |
| `tx` | 要复核线性变送器时，传入 [4 mA 对应 °C, 20 mA 对应 °C]。此时输入应为热电偶毫伏或铂电阻阻值。 |
| `measured_mA` | 同时刻实测电流，缺失时仅给理论目标，不代填。 |
| `dcs`、`display_C` | 中控的两个量程端点和同一时刻显示值。不能用变送器端点自动补齐。 |
| `compare` | 仅已确认同点同时、需要带符号差值时填 true。 |

批量命令识别 μV 或 uV、kΩ 或 kohm、μA 或 uA，分别换算至 mV、Ω、mA。mV 不能代替 mA。Pt 省略引线参数表示已确认元件净阻。若线制、补偿或显示单位不明，请先核实。每行独立，`original` 保留输入，`calls` 记录实际成功的调用参数。同一测点的升程和降程分列。修改某行后可仅重送该行，修改公共条件后须重送所有相关行。

示例第 3 行给出两线 Pt100 的 102 Ω 端子总阻及两条 1 Ω 引线。扣线后为 0 °C，变送器量程为 −50 至 150 °C，预计 8 mA。此时实际电流为 8 mA，而中控量程为 0 至 200 °C，对应 50 °C。显示 49 °C，故显示减中控换算值为 −1 °C。核查量程、单位及时间对齐后再判断差异原因。

`expected` 为输入侧预期电流，`transmitter` 和 `control` 分别用两套量程反算。差值方向为实测减预期、变送器电流等效温度减输入等效温度、显示减中控换算温度。超量程只保留数学外推与警告，停止该行下游换算。不得据此判定传感器合格。

## 温差、均值和扫速

```console
python winwing.py difference error 0.4 -0.2
python winwing.py difference limit 0.4 0.2
python winwing.py mean 1.5 1.5 --common 0.3
python winwing.py sweep 10 0 0.2 100 6
python winwing.py diagnose lag
python winwing.py template probe
```

- 温差 T1−T2 的偏差取 e1−e2。`error` 使用有符号偏差，`limit` 使用非负幅值，二者含义不同。
- `mean` 将各路独有的限值按通道数折算，`--common` 指各通道相同的公共偏差限，只计一次。示例最坏上界为 1.8 °C。仅当独有分量与公共分量作为独立、零中心矩形分布的误差源时，才引用返回的标准不确定度 u。
- `sweep` 依次输入套管端外径 mm、末速 m/s、St、在役固有频率 Hz、起速 m/s。示例从 6 降到 0 m/s，依次经过横向 5 m/s、顺流 2.5 m/s 的理论交会点。`at_end` 标明是否位于末速。缺物性时不计算动压和雷诺数。
- `diagnose list` 列出现象。`template list` 列出模板。`probe` 的五行对应五个空间测点，`plan` 的五行对应同一回路的五个量程点。

## 版本核验与恢复

```console
python winwing.py --version
python winwing.py --help-json
python winwing.py temp f 32
```

Python 版应返回 0.3.0，业务 JSON 顶层构建为 20261228.1，最后一条应得到 0 °C 和 273.15 K。`tol` 的 `data.build` 表示薄膜或绕线结构，与顶层构建号无关。业务数值为至多 12 位有效数字。输入数值使用半角十进制，长度不超过 30 字符，指数最多两位，非零绝对值在 10⁻¹⁴ 至 10¹² 之间。退出码 2 时核对方向、范围和单位。文件缺失、运行异常或构建不符时停止，核对完整发行包后重试。不能把失败的调用当作零值。

如需核实原连接器，参照[官网手册](https://www.szwin-wing.com/doubao/manual.html)与[隐私说明](https://www.szwin-wing.com/doubao/privacy.html)。[原连接器安装包](https://www.szwin-wing.com/doubao/winwing-thermal-cli-2.0.0.tgz?build=20261227.1)大小为 12,736 字节，SHA-256 为 `c6e24ebf8058f3fa8b3b1120a022c99b12108a89129abe0b97ecb6a3ff96c2c8`。核验摘要后可在 Node.js 18+ 环境单独安装。原连接器与本库独立提供。

```console
npm install -g --ignore-scripts ./winwing-thermal-cli-2.0.0.tgz
winwing-thermal --version
winwing-thermal --help
winwing-thermal temp f 32
```

原连接器实际业务回执应显示 2.0.0 和 20261227.1。手动安装者可在原环境运行 `npm uninstall -g winwing-thermal-cli` 卸载。宿主内断连、未授权或版本不符时，核查管理页、授权和网络，重新连接后再试。取消选择不能证明停用。不得将 Python 的结果标作平台回执。
