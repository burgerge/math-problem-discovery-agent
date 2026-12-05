# OEIS A007097 的对数乘积修正项

这个案例从公开数列延伸出一个更精确的渐近问题。设 \(a_0=1\)，\(a_n\) 是第 \(a_{n-1}\) 个素数，并记 \(P_n=\prod_{j=1}^n\log a_j\)。Ordowski 猜想 \(P_n/a_n\to1\)，已有 Lean 反证。Athanor 的公开证明还给出了 \(P_n=C a_n\log\log a_n(1+O(1/\log a_n))\)。本案例检索并求解其误差中的两个显式修正项。 [OEIS 原题](https://oeis.org/A007097) · [Left to Solve 反证](https://lefttosolve.com/p/oeis-a007097) · [Athanor 固定版本](https://github.com/iwasborninbali/oeis-A007097-unsubmitted/blob/6cb387b527523df328a87a58281cbb3df0e4e4dc/proof.md)

令 \(t_n=\log a_n\)、\(L_n=\log t_n\)。对某个 \(C>0\)，

\[
\frac{P_n}{C a_n L_n}=1+\frac{1}{2t_n}-\frac{1}{t_nL_n}
+O\!\left(\frac{L_n}{t_n^2}\right).
\]

所以第一个归一化误差乘 \(t_n\) 趋于 \(1/2\)。减掉 \(1/(2t_n)\) 后，再把剩余误差乘 \(t_nL_n\)，极限为 \(-1\)。

## 证明

写 \(R_n=P_n/a_n\)，并在单步计算中写 \(t=t_n\)、\(L=\log t\)、\(\delta=t_n-t_{n-1}\)。由 \(\pi(a_n)=a_{n-1}\) 和素数计数函数的前三项展开，

\[
\frac{R_n}{R_{n-1}}
=t\frac{\pi(a_n)}{a_n}
=1+\frac1t+\frac2{t^2}+O(t^{-3}).
\]

取对数得到 \(\log R_n-\log R_{n-1}=1/t+3/(2t^2)+O(t^{-3})\)。同一个恒等式也给出 \(\delta=L-(\log R_n-\log R_{n-1})=L-1/t+O(t^{-2})\)。因为第 \(m\) 个素数大于 \(m\)，\(a_n\) 严格递增且趋于无穷，以上展开都在充分大的 \(n\) 上成立。 [Axler，素数计数函数展开，式 (2)](https://math.colgate.edu/~integers/q22/q22.pdf#page=1)

用函数

\[
F(t)=\log\log t+\frac{1}{2t}-\frac1{t\log t}
\]

匹配这一步递增量。直接求导得到

\[
F'(t)=\frac1{tL}-\frac1{2t^2}+\frac{L+1}{t^2L^2},
\qquad
F''(t)=-\frac{L+1}{t^2L^2}+O(t^{-3}),
\qquad F'''(t)=O\!\left(\frac1{t^3L}\right).
\]

由于 \(\delta=O(L)\)，区间 \([t-\delta,t]\) 上的变量和对数分别与 \(t,L\) 同阶。以右端点为中心的泰勒公式给出

\[
\begin{aligned}
F(t)-F(t-\delta)
 &=\delta F'(t)-\tfrac12\delta^2F''(t)+O(L^2/t^3)\\
 &=\frac1t+\frac{1-L/2}{t^2}+\frac{L+1}{2t^2}+O(L^2/t^3)\\
 &=\frac1t+\frac{3}{2t^2}+O(L^2/t^3).
\end{aligned}
\]

于是 \(E_n=\log R_n-F(t_n)\) 的单步差为 \(O(L_n^2/t_n^3)\)。取 \(h(t)=\log t/t^2\)，其负导数为 \((2\log t-1)/t^3\)。因为 \(\delta\sim L\)，对该导数在 \([t-\delta,t]\) 上积分得到 \(h(t_{n-1})-h(t_n)\asymp L_n^2/t_n^3\)。因此单步误差绝对可和，其尾和是 \(O(h(t_n))\)。令 \(E_n\) 的极限为 \(\log C\)。代回 \(F\) 后指数化，二次项 \(O(t_n^{-2})\) 可并入余项，得到所述结果。

## 本地复跑

从仓库根目录运行，用埃拉托斯特尼筛生成前 11 步，再用分段筛独立验证每一步的素数排名。输出同时列出主项归一化和加入修正后的归一化。一般结论由上面的解析证明导出。

~~~sh
python agent-demo/oeis-a007097/check.py
python -m unittest discover -s agent-demo/oeis-a007097
python agent-demo/oeis_a007097.py --out agent-demo/runs/a007097-replay
~~~

最后一条命令使用已有的 Codex CLI 和证明审阅循环，保存草稿、缺口反馈及两次独立审阅。 [查新与运行记录](run-example.json)
