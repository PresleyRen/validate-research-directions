# 科研方向开题验收

在投入正式研究前，预审 15 个核心必过维度及实际触发的条件项，验收候选方向和方案。每个未过项先评估是否可以且值得修复，再补证、收窄或转向。只有计划时，继续完成可行核查。

## D15-R2.1 复审

按 QE（Q1）、QR（Q2）、Q3、Q4 从高到低分级。先运行 `python3 scripts/gate.py version`，核对当前入口和另一端的规则指纹。用 tier.target 表示期望，用 tier.assessed 表示本阶段已核档。未过底线或尚未评档时填 unrated 并写明原因。程序会拦截有阻断却授档的记录，不能自动判决学术水平。

两个入口共用 [十五项与条件项](references/rubric.md)、[分级表](references/tiers.md)、[复审约定](references/review.md) 和同版检查器。代码只检查记录和证据引用，科学裁定需要回查原文及原始结果。旧记录保留，按变更后的命题重新开表。开题和实验分开，不按总分推算期刊等级。

```sh
python3 scripts/gate.py init /path/to/case/decision.json
# 完成证据核查、逐项判断和独立复核后执行
python3 scripts/gate.py audit /path/to/case/decision.json
# 两份实际记录属于同一主张、阶段、版本时使用
python3 scripts/gate.py compare /path/to/first/decision.json /path/to/second/decision.json
```

根目录原有的 review_gate.py 仍负责预审、正式开题方案与冻结清单，使用其原记录格式。新版 gate.py 的审查记录单独保存。check 仅用于旧结构检查。要求正式开题时两类检查均须符合各自条件。运行单元测试可核对两套复审文件内容一致。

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

## 跨领域选题与期刊分级

[discover-research-proposals](skills/discover-research-proposals/SKILL.md) 用于从多个候选中选择一个可验证的新问题，先检查反例和数据权限，再运行先导实验。原有根目录技能继续负责正式开题验收。两个技能可分别使用。

- [分级与四关](skills/discover-research-proposals/references/tiers.md) 区分 10 项必过和 5 项可限定范围的判断。Q1 至 Q4 仅作投稿规划。
- [迁移示例](skills/discover-research-proposals/references/transfer.md) 展示如何把同一决策约束迁移到其他领域。
- [证据记录检查](skills/discover-research-proposals/scripts/gate.py) 用 Python 3.10+ 检查字段、证据路径和文件摘要。人工复核负责判断主张与证据是否匹配。

已按上文克隆仓库时，可将子目录链接到本地技能目录。若目标已存在，先确认其来源，避免覆盖其他安装。

```sh
root="$HOME/.codex/skills"
src="$root/validate-research-directions/skills/discover-research-proposals"
dst="$root/discover-research-proposals"
if [ -f "$src/SKILL.md" ] && [ ! -e "$dst" ] && [ ! -L "$dst" ]; then
  ln -s "$src" "$dst"
fi
```

> 使用 $discover-research-proposals 在指定领域挑选一个可验证的新题，运行先导，逐项报告硬性缺口、限定范围、目标刊和投稿前还需补的证据。

记录文件使用本技能自己的格式。将示例路径替换为项目工作目录。

```sh
python3 "$HOME/.codex/skills/discover-research-proposals/scripts/gate.py" init /path/to/project/decision.json
# 根据分级表填写记录，并放入相对路径指向的证据文件
python3 "$HOME/.codex/skills/discover-research-proposals/scripts/gate.py" audit /path/to/project/decision.json
```
