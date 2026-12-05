# 数学问题自动发现与求解 Agent

[English](README.md) · 简体中文

Agent 从公开数学题库按领域和关注度分批找原题，在 GitHub、arXiv 等来源查新，由 Codex 决定尝试哪些通过查新的问题。MathOverflow 联网模式可以审阅完整原题的 Lean 表述、根据编译反馈修订证明体，并独立重放通过的证明或反例。

[运行说明](agent-demo/README.md) · [数学研究成果](research-results/README.md) · [Agent 运行与复跑](agent-demo/RESULTS.md)

## 四机确定性在线调度的 Lean 4 证明

张晨阳 · 2026 年 11 月 28 日

对于每个确定性在线算法，存在一个至多含 37 件正整数时长作业的输入，使算法完工时间与同一输入的四机离线最优完工时间之比至少为

$$
\frac{289614394969}{167161814774} = 1.7325391888126714625\ldots
$$

英文题名为 *A certified lower bound for deterministic online makespan minimization on four identical machines*。这是对 Janke 对抗构造的数值改进。Janke 的 29 件作业给出 $14350/8283$，本构造用至多 37 件将下界提高约 0.000075106。四机最优竞争比的精确值仍然未知。[Janke，定理 2 及附录](https://arxiv.org/html/2611.10440v1)

## 模型与证明

四台机器同速且初始为空。每件作业到达时揭示正时长，算法必须立即将整件作业放到其中一台机器，随后不可迁移。算法事先不知道输入总长度、后续作业及最终离线最优值。记 $R_4=\inf_A\sup_{J\ne\varnothing} C_A(J)/\operatorname{OPT}_4(J)$，其中 $A$ 遍历确定性算法。对抗者可依此前落点选择下一件作业。固定 $A$ 后，沿树得到一条具体的有限输入，故这个构造给出 $R_4$ 的一般下界。

1. 从 Janke 的前缀、分支和末端构造出发，改写整数作业时长，并延长前缀。让第 27、28 件的时长取决于此前的机器分配。针对不同落点的后续作业可以不同。
2. 每个停止节点提供一份离线四组划分。设这份可行排程的完工时间为 $U$。核验器检查所有作业恰好出现一次，故 $\operatorname{OPT}_4\le U$。若该落点的在线完工时间 $C$ 满足 $167161814774 C\ge289614394969 U$，这条路径便已证明所需不等式。其余落点都要转入具有相同作业历史和正确更新负载的后继。
3. 覆盖全部落点后，从空历史、四台空机器沿树归纳。Lean 的主定理为 `FourMachine.allChoicesBound`，真离线最优在 `FourMachinePaths.lean` 中对四组完整划分取下确界。`FourMachine.improvesPreviousRound` 单独核对与上一轮的严格分数比较。搜索器只负责产生候选整数。

| 核验项目 | 结果 |
|---|---:|
| 最多作业数 | 37 |
| 最强证书的最大单件时长 | 2,513,791,877,937,682 |
| 从空状态可达的对称状态 | 1,911 |
| 独立保留机器编号后检查的状态 | 44,555 |
| 另一份小整数证书 | $235001/135641$ |
| 小整数证书的最大单件时长 | 279,677 |

## 提前分支的效果

下表四项用同一份前段种子、相同的十轮局部搜索预算和离线排程核验。作业位置从 1 开始编号。即使作业沿用原先共享的时长，重新优化也提高了数值，因此不能把整个增量都归给提前分支。

| 可按状态分别选择时长的新增作业 | 证书下界 |
|---|---:|
| 保留原时长共享关系 | 1.732537108418 |
| 第 28 件 | 1.732538457436 |
| 第 24、28 件 | 1.732536172573 |
| 第 27、28 件 | **1.732538876777** |

从第 27、28 件的十轮结果再出发，保留共享变量中的未使用位置，用一次续搜重新选择离线分组和时长，最终达到 **1.732539188813**。与 Janke 下界到 $26/15$ 的原剩余间隙相比，此次收窄约 8.64%。

在两项续搜的初次尝试中，旧版恢复函数把未访问的占位时长恢复为 None，候选计算因此报错。修复为保留原占位时长，新增回归测试，并从未改动的整数证书重跑。更早的两组试探扩展到 112,238 和 153,890 个搜索节点后因资源占用而停止。上述比较只涉及成功运行的构造；分支深度和每个树形上的最优参数均尚未确定。

## Codex Agent 演示

从 MathOverflow、Left to Solve 和 WOWII 按领域和关注度分批找原题，跨 GitHub、arXiv 等平台查新，再由 Codex 选题、尝试求解并复审。仓库同时保留四机证书与此前的数学结果。 [运行入口](agent-demo/README.md) · [数学结果与核验索引](agent-demo/RESULTS.md)

## 独立复算

在仓库根目录运行以下命令。两份完整证书和两个核验器只使用 Python 标准库。

```sh
python model/verify_four_machines.py main-proof/certificate.json
python model/audit_labelled.py main-proof/certificate.json
python model/verify_four_machines.py compact-proof/certificate.json
python model/audit_labelled.py compact-proof/certificate.json
```

在 `main-proof` 和 `compact-proof` 分别运行下列命令，需要安装与 `lean-toolchain` 匹配的 Lean 4.33.1。Mathlib 的提交由 `lake-manifest.json` 固定。

```sh
lake exe cache get
lake --wfail build
lake env leanchecker -v FourMachinePaths FourMachineCertificate FourMachineStrategy FourMachineCapped
```

在主工程还可核验 `lake env leanchecker -v TwoLightest LocalEndgame`，在小整数工程可核验 `lake env leanchecker -v RoundingMargin`。主定理所用标准基础公理为 `propext`、`Classical.choice` 和 `Quot.sound`。用于比较两个整数分数的 `improvesPreviousRound` 无公理依赖。

本次搜索环境为 Python 3.13.2、NumPy 2.4.3、SciPy 1.18.1。以下命令重放第 27、28 件试验，其他行只改 `--depths`。浮点优化器版本可影响搜索轨迹。已归档证书的核验结果由整数数据确定。

```sh
python -m unittest -v
python model/branch_search.py --seed-before seeds/pivot.json --depths 27 28 --anchor-at 20 --early-radius-until 16 --early-radius 180 --fluid 8 12 16 --width .001 .0004 .0018 --probes 5 --iterations 10 --output trial.json
python model/branch_search.py --seed-before seeds/pivot.json --depths 27 28 --resume experiments/layer27.json --anchor-at 24 --early-radius-until 12 --early-radius 220 --width .0012 --probes 2 --iterations 1 --output final-trial.json
python lattice_design.py seeds/frozen-pivot.json 43313/25000 small-trial.json --prefix 24 --seconds 35
```

有关末两件的支配关系、反向整数设计、早期 Lean 工作及可比结果的逐项对照，见[查新与贡献边界](PRIOR-WORK.md)。三箱在线装箱伸缩的研究另行归档。
