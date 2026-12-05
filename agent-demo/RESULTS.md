# 数学结果与复跑记录

装箱、调度、公平分配及图论的其他成果见[数学研究成果](../research-results/README.md)。

| 案例 | 结论 | 核验记录 |
| --- | --- | --- |
| MathOverflow 509200 | Agent 自主选题并证明指定三角递推的每个对角项都等于 OEIS A000311 对应项。 | [完整证明、Lean 重放与查新](autonomous-run-20261205/mo-509200/README.md) |
| MathOverflow 488560 | 对任意整数系数函数，两条递推定义同一张三角表。Codex 在早期批量运行结束后补选原题。 | [一般证明、Lean 独立重检与复跑命令](mo-488560/README.md) |
| 四机在线调度 | 有限整数证书覆盖每一种在线机器选择，并与离线最优排程比较。 | [证书、一般定理与独立机器重放](../README.zh-CN.md#独立复算) |
| WOWII 343 | 对含度为二顶点的树，证明总支配数的原题上界。保留本地复验过程，并标注同题的在先公开 Lean 证明。 | [一般证明](wowii-343-proof.md) · [Lean 检查记录](proof-general-example.json) · [在先证明](https://github.com/levzzz5154/open-problems-lean/blob/5fac952e5ea3aebe76ece3fc5f32999e99a34d87/Graffiti343.lean#L103-L105) |
| WOWII 310 | 以广度优先树证明最小距离和对应的总支配数上界。保留本地一般推导、有限复算和公开在先证据。 | [本地推导及核验范围](discovery-310-review.md) · [公开 Lean 源码](https://github.com/vjdad4m/maths/commit/034e1c57c6ae999934779dabe55c821cd78230a7) |
| OEIS A007097 | 在已有主项上导出两个显式修正项，归一化系数为 $1/2$ 和 $-1$。 | [解析推导、前 11 步素数排名复算及双重模型审阅](oeis-a007097/README.md) |

[MathOverflow 自动取题开发试跑](mathoverflow-example.json)保留两批查新、一项在先反证的独立复验和由此补齐的跨题库检索。

[返回自动取题与求解入口](README.md)
