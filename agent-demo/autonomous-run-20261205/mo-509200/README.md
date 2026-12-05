# MathOverflow 509200 的三角递推

原题问，给定整系数三角递推及边界后，是否对每个 $n\ge1$ 都有 $T(n,n)=a(n)$，其中 $a(n)$ 是 Schröder 第四问题的序列 A000311。Agent 在组合数学长尾批次自行选中该题，并给出了形式幂级数证明。[MathOverflow 原题](https://mathoverflow.net/questions/509200) · [OEIS A000311](https://oeis.org/A000311)

## 证明

令 $A(x)=\sum_{n\ge0}a(n)x^n/n!$，其中 $A(0)=0$ 且 $\exp(A)=2A-x+1$。对 $k\ge1$ 定义列生成函数

$$F_k(z)=\sum_{d\ge0}T(k+d,k)z^d.$$

首列给出 $(1-z)F_1(z)=1$。对 $k\ge2$，逐项改写原题递推可得

$$(1-z)F_k(z)=(1+z)F'_{k-1}(z).$$

常数项是 $T(k,k)=T(k,k-1)$。对 $d\ge1$，左边的 $z^d$ 系数是 $T(k+d,k)-T(k+d-1,k)$，右边是 $(d+1)T(k+d,k-1)+dT(k+d-1,k-1)$，正好对应原题的两个加权项。

令 $B(x)=\exp(A(x))-1=2A(x)-x$。因为 $B(0)=0$，可以在形式幂级数环中把 $B$ 代入 $F_k$。两种写法给出 $B'=2A'-1=(1+B)A'$，因此 $(1-B)A'=1$。由首列恒等式得 $F_1(B)=A'$，由列递推和链式法则得

$$(F_k(B))'=F'_k(B)B'=F_{k+1}(B).$$

归纳得到 $F_n(B)=A^{(n)}$。两边取常数项即得 $T(n,n)=n![x^n]A(x)=a(n)$。

## 查新

联网筛查完成了 MathOverflow 原帖回答及评论、GitHub Issue／PR、仓库、提交、Gist、arXiv、Crossref、Palomar 和 Left to Solve，包括原题提到的两个 OEIS 编号。数学 Stack Exchange 的同名 API 查询遇到限流，随后另做公开网页补查。本轮未见原题这张三角表的同题证明。OEIS 已收录 A000311 的其他递推和导数算子表达式，Peter Bala 的原帖参考材料构造的是 A110501 的 Genocchi 数三角表。[公开查新记录](../run.json) · [Bala 的三角表](https://oeis.org/A110501/a110501_1.pdf) · [数学 Stack Exchange 上的另一类 A000311 递推](https://math.stackexchange.com/questions/5087808/simple-related-to-binary-recurrences-which-lead-to-sequences-presented-in-oeis)

## Lean 独立核验

Agent 自主完成取题、查新、选题和数学推导。自然语言证明经独立会话审阅后进入形式化。全量导入 Mathlib 超时时，我改为载入实际需要的模块，并沿用 Agent 已生成的定理和证明草稿。后续六次证明体修订由 Agent 根据编译反馈完成。

最终的 `OpenProblem.result` 包含原题的全部递推、边界和任意 $n\ge1$ 的结论。独立签名复核再次以相同的完整命题检查定理，`leanchecker` 重放两份模块。公理仅用 `propext`、`Classical.choice` 和 `Quot.sound`。[Lean 证明](ProblemProof.lean) · [独立签名](ProblemVerification.lean) · [修订记录](formal-01/formal-retry.json) · [内核重放日志](leanchecker.log) · [数学推导复审](independent-math-review.json)

在仓库根目录运行离线重放命令。需要 Lean 4.33.1 和已构建的 [Formal Conjectures](../README.md#复跑) 环境。

```sh
python agent-demo/open_lean.py agent-demo/autonomous-run-20261205/mo-509200 --lean /path/to/lean --lean-project /path/to/formal-conjectures
```
