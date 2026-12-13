# 开题验收记录

每个候选方向留一份记录。先写下研究问题、中心主张、范围、类型、目标读者和预算。预审 D01–D15 和 C01–C05，逐项记录门槛、证据、裁定和下一动作。保存原始定位、已有负结果、分析版本和转向原因。

当同一记录包含证据范围不同的主张时，可在评审说明中按行写“主张和角色（当前核心／拟议扩展）｜已覆盖的变化轴与证据｜D10 裁定｜D11 资源状态与升级触发”。当前核心有多条时，D10、D11 分别按其中尚未解决的缺口裁定。扩展项单列，写清其结果能改变什么决策。原先的核心因反证而收窄时，保留原裁定，按新范围重新验收。单一主张沿用原有记录格式。

| 输出 | 判据和动作 |
|---|---|
| 预审通过 `pre_screened` | 核心与适用条件预审目前都有支撑。尚须按正式范围核对冻结方案和证据。 |
| 正式通过 `approve` | 核心与适用条件项均通过，主张、范围与阈值已明确，关键条件均有经过核查、阶段相称的证据，方案可交给他人执行。 |
| 补证或修订 `repair` | 有部分通过、证据不足或未通过的项，且未过项都有符合预算、会影响决定并能保留贡献的修法。按最低成本的判别先做。完成后逐项复核。 |
| 转向 `pivot` | 当前方向至少一个必过缺口在现有边界内无法有价值地解决。记录原因，先查最接近的替代方向。收窄主张也须重新预审全部核心与条件项。 |

计划性活动一律标成 `plan`。已审阅的研究设计、已算过的精度或已验证的因果识别分析可写成 `analysis`，注明实际核查了什么。已有真实先导用 `observation`，现成可审计的数据、环境回执、冻结方案和代码可用 `artifact`。一份文件即使已保存，里面声称将来可获取的数据、资源或审批仍是计划。复现、查新和假设的证据可用 `replication`、`primary_source`、`proof`，专业意见标为 `expert_review`。

## 校验用 JSON

顶层写 `project`、`claim`、`scope`、`stage`、`claim_types`、`dimensions` 和 `conditions`。阶段为 `screen` 或 `protocol`。旧版的结果验收与投稿记录宜保留作历史记录。类型可多选 `empirical`、`systems`、`theoretical`、`mechanistic`、`qualitative`、`synthesis`。维度为 D01–D15 的对象。

`conditions` 包含 C01–C05。每项写 `applicability` 和 `reason`，说明核查依据。已明确不适用填 `not_applicable`，仅留触发判断与理由。适用填 `applicable`，另填写与核心维度相同的判据、裁定、证据和补证安排。适用性尚未知填 `undetermined`，状态必须为 `insufficient`，缺口处理与核心维度相同。可延后材料留在审查说明中，写明依赖与时点。

旧版 14 维记录无需覆盖。重审时补 D15、条件适用性及质量门，再提交给新版校验器。

正式验收时，`protocol` 写入非空字段 `question`、`audience`、`budget`、`anchor`、`endpoint`、`comparator`、`unit`、`threshold`、`exclusions`、`stop_rule` 和 `quality_gate`。D14 的直接目标读者反馈可标为 `observation`，注明访谈或记录定位。D12 的通过依据须列出已检查的冻结方案，将其记作 `artifact`，其中的 `anchor` 与 `protocol.anchor` 对应。对排除规则确实为空的情形，明确记录没有排除，含失败样本。

每项填 `criterion`、`status`、`evidence`。状态可用 `pass`、`partial`、`insufficient`、`fail`。通过、部分通过和未通过均须有可定位的已核证据。无证时用 `insufficient`。证据写 `kind`、`anchor` 和 `finding`。**只要有一个核心或适用条件项未通过，就不能正式通过。** 此示例展示一个部分通过的可修项。

```json
{
  "criterion": "独立样本能做端到端延迟的配对比较",
  "status": "partial",
  "evidence": [
    {"kind": "observation", "anchor": "pilot.csv, timing breakdown", "finding": "已实测网络传输，但是缺解码耗时"}
  ],
  "repair": {
    "feasible": true,
    "reason": "本机已能跑完整解码，先导足以辨别网络收益是否被解码吞没",
    "cost": "复用 8 个运行实例，机器时间不超过 1 小时",
    "success_check": "8 对均成功记录端到端时间及解码占比",
    "stop_rule": "到预算上限或确认无法隔离对照则停止当前修法",
    "next_action": "按既定对照配对补采解码与总耗时"
  }
}
```

部分通过、证据不足和未通过都要求在投入前填写 `repair`。若 `feasible=false`，至少给 `reason` 和具体 `next_action`，例如用某个已有样本检验收窄后的主张，或预审另一个明确的问题。只有实际候选或新增权限确实缺失时，写出已查范围与需要的具体外部变化。

```sh
python3 scripts/review_gate.py /path/to/decision.json
```

每层 JSON 对象的键必须唯一，重复的裁定或证据字段会使记录无效。输出中的 `not_applicable` 列出未计入分母的条件编号和理由，便于复核是否遗漏必过项。

### 核对正式方案的冻结文件

默认命令只检查记录。项目已有 SHA-256 清单且需要确认执行版本时，使用以下形式。清单及其每行的文件名和 `protocol.anchor` 均相对于同一根目录。每行写 SHA-256、两个空格和文件名。D12 的方案文件必须列入清单。

```sh
python3 scripts/review_gate.py decision.json --root . --freeze runs/freeze.sha256
```

若有单独保留的可信回执，追加 `--freeze-sha256` 和回执中记录的清单摘要。没有独立摘要时，`manifest_pinned=false` 只表示本次文件与当前清单相符。缺文件、重复路径、越界路径、符号链接、摘要冲突会使本次核验无效。保留旧记录，查明版本差异后再核验。文件相符不能证明冻结时间、未见数据、审批权限或实验结论。

退出码 0 表示当前阶段通过，1 表示补证或转向，2 表示记录无效。校验器检查必过项、证据类别和修复判断的完整性，证据内容仍需人工核实。
