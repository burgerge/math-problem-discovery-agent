# 数学研究成果

这里汇集项目的数学成果、原题和核验入口。Agent 的选题、查新、失败尝试与 Lean 修订记录见[运行与结果索引](../agent-demo/RESULTS.md)。此前独立发布的证明、依赖和核验日志通过固定提交链接复跑。

## 优化、装箱与调度

| 题目 | 已建立的结论 | 证明与核验 |
| --- | --- | --- |
| 四机在线完工时间 | 确定性算法的竞争比至少为 $289614394969/167161814774\approx 1.7325391888$，证书的对抗输入至多 37 件作业。最优竞争比仍未知。 | [一般证明和证书](../README.zh-CN.md#四机确定性在线调度的-lean-4-证明) · [独立复算](../README.zh-CN.md#独立复算) |
| 三件装箱猜想 9.1 | 对有标签的 $3m$ 件物品，即使满足零总和及零和三元组分数完美匹配，互不相交的非正和三元组匹配缺额仍可任意大。 | [原猜想与证明概览](https://github.com/burgerge/bin-packing-conjecture-9-1/blob/26b5c53f7c710cbc6cb848f4fe7362f6534798d5/README.zh-CN.md) · [Lean 定理](https://github.com/burgerge/bin-packing-conjecture-9-1/blob/26b5c53f7c710cbc6cb848f4fe7362f6534798d5/Literal91.lean) · [内核重放日志](https://github.com/burgerge/bin-packing-conjecture-9-1/blob/26b5c53f7c710cbc6cb848f4fe7362f6534798d5/logs/literal-family-fresh.log) |
| 随机顺序 Best Fit 装箱 | 十七层构造给出渐近随机顺序比下界 $14044900215888300000/12105582000000000000\approx 1.1602003287$。 | [构造、计算证书与本仓库复跑](best-fit-random-order/README.md) |
| 两机分轮排程（MathOverflow 124631） | 每台机器每轮受统一负载上限约束。判断所有轮的总耗时能否达到总工时的一半是强 NP 完全的。 | [题面](https://mathoverflow.net/questions/124631) · [归约和复跑](https://github.com/burgerge/two-processor-session-scheduling/blob/28ee5e0d4ddae606b430a90f0d2bf5504bd1db46/README.zh-CN.md) · [Lean 源码](https://github.com/burgerge/two-processor-session-scheduling/blob/28ee5e0d4ddae606b430a90f0d2bf5504bd1db46/MO124631.lean) |
| 受限 Santa Claus 公平分配 | 两值模型的配置 LP 最坏整数间隙为 $2$。小件值 $1/5$、LP 最优目标 $1$ 时，五取三给出紧间隙 $5/3$。小件值集中于相应区间时，多值模型也有半值保证。 | [三个结论、Lean 入口与复跑](https://github.com/burgerge/santa-claus-two-values/blob/470be51e5881e844661996301cdd6e4e964e263d/README.zh-CN.md) · [核验报告](https://github.com/burgerge/santa-claus-two-values/blob/470be51e5881e844661996301cdd6e4e964e263d/VERIFICATION.md) |

三件装箱的 Lean 证明复用 OpenAI 的配置 LP 无界加性间隙定理，公开说明也给出它与 Doron-Arad 构造的关系。两机分轮排程的 Lean 核验覆盖从三划分到排程的双向归约及多项式规模界，强 NP 完全性的结论结合三划分的文献定理和多项式证书核验。Santa Claus 的五件紧例记录了 Feige 同伴组构造的来源。[装箱证明及先行工作](https://github.com/burgerge/bin-packing-conjecture-9-1/blob/26b5c53f7c710cbc6cb848f4fe7362f6534798d5/README.md) · [排程的公开答案](https://github.com/lefttosolve2/open-math-agents/issues/190902) · [Santa Claus 紧例](https://github.com/burgerge/santa-claus-two-values/blob/470be51e5881e844661996301cdd6e4e964e263d/SantaFiveSharp.lean)

## 图论与组合

| 题目 | 已建立的结论 | 证明与核验 |
| --- | --- | --- |
| Gowers–Long 二递增序列 · 宽度五 | 渐近精确常数是 $24/11$。所有 $n\ge2$ 满足 $F(5,n,n)=\lfloor24n/11\rfloor$，任意矩形有 $F(5,b,c)\le\lfloor12(b+c)/11\rfloor$。 | [证明与出处](https://github.com/burgerge/gowers-long-width-five-lean/blob/9bf5460b47c2b60087c1bbf3114ad9164d9148c8/docs/PROOF.md) · [Lean 主定理](https://github.com/burgerge/gowers-long-width-five-lean/blob/9bf5460b47c2b60087c1bbf3114ad9164d9148c8/WidthFiveTheorem.lean) · [内核和公理日志](https://github.com/burgerge/gowers-long-width-five-lean/blob/9bf5460b47c2b60087c1bbf3114ad9164d9148c8/docs/kernel-audit.log) · [引用](gowers-long-width-five/README.md) |
| Graffiti WOWII 255、256 | 最小反例阶数分别为 $11$ 和 $14$，最大普适系数均为 $1$。256 在连通二分图中也有尖锐族。 | [Lean 档案、署名和复跑](https://github.com/burgerge/wowii255-total-domination/blob/691eb10878a6d3dca25099797b670097245ad472/README.zh-CN.md) · [核验脚本](https://github.com/burgerge/wowii255-total-domination/blob/691eb10878a6d3dca25099797b670097245ad472/Verify.ps1) |
| WOWII 310、343 | 310 的广度优先树推导和有限复算，以及 343 的一般定理和 Lean 独立重放，均有同题在先公开成果。 | [310 推导与证据](../agent-demo/discovery-310-review.md) · [343 一般证明](../agent-demo/wowii-343-proof.md) · [343 Lean 核验](../agent-demo/proof-general-example.json) |
| 诱导匹配 H2 | 对最大度至少为 $2$ 的图，H2 的分数上界与去掉两项结构额外条件后的上界等价，使用相同的加性常数。推广到所有有限图时取 $\max(C,3/8)$。 | [论证、Lean 适用范围和复跑](https://github.com/burgerge/induced-matching-h2-amplification/blob/f56100eb51cbc0fdfc22025f1670f4d200dad1e3/README.zh-CN.md) · [归约源码](https://github.com/burgerge/induced-matching-h2-amplification/blob/f56100eb51cbc0fdfc22025f1670f4d200dad1e3/Amplification.lean) |

WOWII 255、256 的公开档案保留独立形式化和优先权说明。255 的同构最小反例见 Derek Blair，256 的最小反例由题库归于 Tony Newton，256 的一般尖锐系数也有在先公开证明。诱导匹配的 Lean 文件验证有限关联块系统的复制和放大论证，和上游 `SimpleGraph` 的对应见文字证明。H2 的上界及 H3 的近似算法仍有待证明。[WOWII 在先成果](https://github.com/burgerge/wowii255-total-domination/blob/691eb10878a6d3dca25099797b670097245ad472/README.md#attribution) · [诱导匹配原文](https://arxiv.org/abs/1812.05930)

## 数列与恒等式

| 题目 | 已建立的结论 | 证明与核验 |
| --- | --- | --- |
| MathOverflow 509200 | Agent 自主选题并证明题设三角表的对角项对所有 $n\ge1$ 都等于 A000311。 | [完整证明、Lean 及查新](../agent-demo/autonomous-run-20261205/mo-509200/README.md) |
| MathOverflow 488560 | 早期定向补选。任意整数系数函数下，两条递推定义同一张三角表。 | [一般证明和 Lean 独立重放](../agent-demo/mo-488560/README.md) |
| OEIS A007097 | 以已有主项为基础导出归一化系数 $1/2$ 和 $-1$ 的两个修正项。 | [解析证明、前 11 步复算及模型审阅](../agent-demo/oeis-a007097/README.md) |
