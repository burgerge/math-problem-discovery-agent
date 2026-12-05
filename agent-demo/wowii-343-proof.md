# WOWII 第 343 题的证明

设 $T$ 是一棵有 $n>2$ 个顶点的树。令 $D_2=\{v:\deg_T(v)=2\}$，假设 $D_2\ne\varnothing$，并令 $c$ 为诱导子图 $T[D_2]$ 的连通分量数。原题要证明

$$
\gamma_t(T)\le A(\overline T)+\left\lceil\frac c2\right\rceil.
$$

这里 $\gamma_t(T)$ 是总支配数，$A(\overline T)$ 是**补图**的湮灭数。补图符号来自官网题库原始排版。 [WOWII 官网第 343 题](https://www.uhd.edu/academics/sciences/mathematics-statistics/wowii/files/wowiiaii.pdf#page=197)

## 补图的湮灭数

令 $m=\lfloor n/2\rfloor$。补图最小的 $m$ 个度数的平均值至多为全图平均度，因而这些度数之和至多为 $(2m/n)|E(\overline T)|\le |E(\overline T)|$。按照湮灭数的定义，$A(\overline T)\ge m$。

## 用开邻域打包估计总支配数

取 $T$ 的一个最大开邻域打包 $P$。这意味着 $P$ 中不同顶点的开邻域两两不交。由 Rall 的树上等价定理，$\gamma_t(T)=|P|$。 [Rall，2005](https://bibliotekanauki.pl/articles/744287.pdf)

每个顶点至多有一个邻居在 $P$ 中，所以 $T[P]$ 的连通分量都是孤立顶点或一条边。由于开邻域两两不交，这些分量各顶点在 $P$ 之外的邻居可以直接相加。

- 一个孤立顶点至少贡献一个 $P$ 外邻居。
- 一条边 $uv$ 的两个端点合计贡献 $\deg(u)+\deg(v)-2$ 个 $P$ 外邻居。除非两个端点的度数分别是 $1$ 和 $2$，这个数至少为二。度数同时为一只会发生在二阶树，已被排除。

令 $t$ 为 $T[P]$ 中端点度数分别为 $1$ 和 $2$ 的边数。它们各贡献一个 $P$ 外邻居。于是 $n-|P|\ge |P|-t$，即

$$
2\gamma_t(T)=2|P|\le n+t.
$$

## 用度为二的分量控制 $t$

每条计入 $t$ 的边把原树中的一个叶连到 $T[D_2]$ 的某个分量。一个分量是一条路径，单顶点也视为路径。若同一个分量有两个面向叶的端点连接，这条路径连同两叶已经用完其中所有顶点的度数，因而由 $T$ 连通可知它就是整棵树。

若 $T$ 有至少一个分支顶点，每个分量至多对应一条计入 $t$ 的边，故 $t\le c$。由整性，

$$
\gamma_t(T)\le \left\lfloor\frac{n+c}{2}\right\rfloor
\le \left\lfloor\frac n2\right\rfloor+\left\lceil\frac c2\right\rceil
\le A(\overline T)+\left\lceil\frac c2\right\rceil.
$$

若 $T$ 是路径，则 $c=1$ 且只有两条边可能计入 $t$，所以 $\gamma_t(T)\le\lfloor(n+2)/2\rfloor=\lfloor n/2\rfloor+1\le A(\overline T)+\lceil c/2\rceil$。两种情形覆盖题设。
