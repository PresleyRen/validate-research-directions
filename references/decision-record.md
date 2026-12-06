# 开题验收记录

每个候选方向留一份记录。先写下研究问题、中心主张、范围、类型、目标读者和预算。从 D01 到 D14 全部预审，逐项记录门槛、证据、裁定和下一动作。保存原始定位、已有负结果、分析版本和转向原因。

| 输出 | 判据和动作 |
|---|---|
| 预审通过 `pre_screened` | 14 项预审目前都有支撑。尚须按正式范围核对冻结方案和证据。 |
| 正式通过 `approve` | 14 项均通过，主张、范围与阈值已明确，关键条件均有经过核查、阶段相称的证据，方案可交给他人执行。 |
| 补证或修订 `repair` | 有部分通过、证据不足或未通过的项，且未过项都有符合预算、会影响决定并能保留贡献的修法。按最低成本的判别先做。完成后逐项复核。 |
| 转向 `pivot` | 当前方向至少一个必过缺口在现有边界内无法有价值地解决。记录原因，先查最接近的替代方向。收窄主张也须重新预审 14 项。 |

计划性活动一律标成 `plan`。已审阅的研究设计、已算过的精度或已验证的因果识别分析可写成 `analysis`，注明实际核查了什么。已有真实先导用 `observation`，现成可审计的数据、环境回执、冻结方案和代码可用 `artifact`。一份文件即使已保存，里面声称将来可获取的数据、资源或审批仍是计划。复现、查新和假设的证据可用 `replication`、`primary_source`、`proof`，专业意见标为 `expert_review`。

## 校验用 JSON

顶层写 `project`、`claim`、`scope`、`stage`、`claim_types`、`dimensions`。阶段为 `screen` 或 `protocol`。旧版的结果验收与投稿记录宜保留作历史记录。类型可多选 `empirical`、`systems`、`theoretical`、`mechanistic`、`qualitative`、`synthesis`。维度为 D01–D14 的对象。

正式验收时，`protocol` 写入非空字段 `question`、`audience`、`budget`、`anchor`、`endpoint`、`comparator`、`unit`、`threshold`、`exclusions` 和 `stop_rule`。D12 的通过依据须列出已检查的冻结方案，将其记作 `artifact`，其中的 `anchor` 与 `protocol.anchor` 对应。对排除规则确实为空的情形，明确记录没有排除，含失败样本。

每项填 `criterion`、`status`、`evidence`。状态可用 `pass`、`partial`、`insufficient`、`fail`。通过、部分通过和未通过均须有可定位的已核证据。无证时用 `insufficient`。证据写 `kind`、`anchor` 和 `finding`。**只要有一个维度未通过，就不能正式通过。** 此示例展示一个部分通过的可修项。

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

退出码 0 表示当前阶段通过，1 表示补证或转向，2 表示记录无效。校验器检查必过项、证据类别和修复判断的完整性，证据内容仍需人工核实。
