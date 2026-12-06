# 验证科研开题

`validate-research-directions` 是面向不同科研项目的 Codex 技能，用于选题初筛、实验方案评审、结果验收和投稿准备。用同一套证据结构复核项目，同时按研究类型与目标期刊调整适用门槛。

## 安装并调用

在默认 Codex 用户目录中，可通过 Git 安装一次，供各项目调用。目标目录已有安装时用 `git pull --ff-only` 更新。使用自定义 Codex 用户目录时，将下列目标改为该目录的 `skills/validate-research-directions`。

```sh
mkdir -p ~/.codex/skills
git clone git@github.com:PresleyRen/validate-research-directions.git ~/.codex/skills/validate-research-directions
```

在 Codex 会话中输入：

> 使用 $validate-research-directions 评估这个研究方向。当前阶段是方案评审。根据项目现有证据填写 14 个维度，给出必需门槛、证据位置、结论和最小下一步。

## 文件和验收

| 文件 | 用途 |
|---|---|
| [SKILL.md](SKILL.md) | 技能入口和审查步骤 |
| [14 个维度与评估方法](references/rubric.md) | 各维度应怎样验证，何时必须检查 |
| [官方标准与公开技能](references/sources.md) | JMLR、Nature Machine Intelligence、TMLR、NeurIPS、TOP 等原始来源及采用范围 |
| [决策记录](references/decision-record.md) | 评审表、状态判定与 JSON 校验约定 |
| [动态偏好示例](references/worked-example.md) | 从具体观测推导竞争解释和待测条件 |

仓库提供无第三方依赖的决策记录校验器。运行示例和回归测试：

```sh
python3 scripts/review_gate.py tests/screen-example.json
python3 -m unittest discover -s tests
```

校验器判断记录是否达到内部阶段门槛。专业审查者负责核实证据与实质贡献，外部期刊作录用决定。
