# WOWII 第 310 题的独立人工复核

## 原题与状态

设 \(G\) 为有至少三个顶点的有限简单连通图。记 \(\tau(G)=\min_{r\in V(G)}\sum_{v\in V(G)}d_G(r,v)\)。第 310 题要求证明

\[
\gamma_t(G)\leq \left\lceil 1+\frac{\tau(G)}{3}\right\rceil,
\]

其中 \(\gamma_t\) 为最小全支配集大小，每个顶点均须与集合内某顶点相邻。官网快照中的题面和距离和定义与上述陈述一致。 [WOWII 原题与定义](https://www.uhd.edu/academics/sciences/mathematics-statistics/wowii/index.html)

## 对本轮证明草稿的复核

1. 取实现距离和最小值的根 \(r\)，从其发起广度优先搜索。搜索树各顶点深度之和恰为 \(\tau(G)\)，树的边都是原图的边。
2. 树高至少为二时，令 \(S\) 为全部有子顶点的顶点。每个非根顶点的父顶点属于 \(S\)，根也有一个属于 \(S\) 的子顶点。因此包括 \(S\) 自身在内的每个顶点都与 \(S\) 中某点相邻，\(S\) 是原图的全支配集。
3. 对 \(S\) 中每个深度为一的顶点，选取它自身及一个子顶点，深度总和为三。对 \(S\) 中每个深度至少为二的顶点，选取它的一个子顶点，深度至少为三。被选子顶点各有唯一父顶点，因而两两不同，且它们的深度都大于一，不会和第一种计数中的深度一顶点重叠。故 \(\tau(G)\ge 3(|S|-1)\)，于是 \(\gamma_t(G)\le |S|\le 1+\tau(G)/3\)。
4. 树高为一时，根与任意邻点组成全支配集。此时 \(\tau(G)=|V(G)|-1\ge2\)，所以题目右端至少为二。

两种树高覆盖原题范围。上述一般证明经过逐步人工复核。程序证书覆盖 3 至 7 阶图，采用 Python 的独立精确复算。一般证明的 Lean 形式化仍待完成。 [本轮模型输出与计算记录](discovery-example-run.json)

## 查新范围

本轮查看了官网的题目状态和评论、Blair 的固定成果索引、Palomar 的同题号查询以及 Crossref 的相关文献标题。复核时又用题号、总支配数、最小距离和及广度优先树交叉检索。公开的 `c5-k4` 项目对第 310 题报告过一个特定构造的测试，不能据此判断一般证明的公开优先权。这份记录只陈述本轮复核的数学推导和检索范围。 [公开构造测试](https://github.com/Kuberwastaken/c5-k4) · [Blair 的公开查新记录](https://raw.githubusercontent.com/derekblair/math-proofs/af6904cc3fa537b5c4dcea9561b24b69177c6ee1/research/lean-verified-2026-11-25/PRIORITY.md)

## 发布前复查

发现公开的 Lean 源码中有第 310 题完整陈述和证明，也有同题查新档案指出既有定理通过广度优先搜索树转移可推出该界。这里保留本地推导和计算记录作为复验案例。 [同题 Lean 源码](https://github.com/vjdad4m/maths/commit/034e1c57c6ae999934779dabe55c821cd78230a7) · [在先定理复查](https://github.com/FlareZ123/sniper/commit/0e39d0f0f6707945df1b7593240d5bc115c9023e)
