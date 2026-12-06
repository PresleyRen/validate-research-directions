# 科研方向开题验收

在投入正式研究前，预审 15 个核心必过维度及实际触发的条件项，验收候选方向和方案。每个未过项先评估是否可以且值得修复，再补证、收窄或转向。只有计划时，继续完成可行核查。

## 安装并调用

```sh
mkdir -p ~/.codex/skills
git clone git@github.com:PresleyRen/validate-research-directions.git ~/.codex/skills/validate-research-directions
```

已安装时，在该仓库运行 `git pull --ff-only`。然后在 Codex 中输入：

> 使用 $validate-research-directions 验收这个开题。投入前预审全部核心与条件项，逐项给判据、已核证据和裁定。未过项先评估可修性，能补就补，无法保留贡献时预审下一候选。

## 入口

| 文件 | 用途 |
|---|---|
| [SKILL.md](SKILL.md) | 预审、核证、补缺与换题的主流程 |
| [15 维验收表、条件项与可暂缺材料](references/rubric.md) | 每个维度的通过依据 |
| [决策记录](references/decision-record.md) | 通过、补证与转向的判据和机器记录 |
| [标准来源](references/sources.md) | 公开期刊指南和方法依据 |
| [动态偏好示例](references/worked-example.md) | 用原始观测检验可识别性 |

```sh
python3 scripts/review_gate.py /path/to/decision.json
python3 -m unittest discover -s tests
```

本仓库发布通用规则和合成测试。具体项目证据保留在项目内。
