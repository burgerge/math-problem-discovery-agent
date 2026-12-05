# MathOverflow 488560 的完整证明

原题发表于 2025 年 2 月 27 日。给定任意整数函数 $f$，整数三角表 $T(n,k)$ 由对角条件 $T(n,n)=1$ 和一条递推确定。猜想是同一张表也满足另一条递推，对所有 $1\le k<n$ 成立。结论为真。 [MathOverflow 原题及评论](https://mathoverflow.net/questions/488560/property-of-the-family-of-integer-coefficients)

## 查新与选题

本次续扫继承上一轮检查点，分 12 批查了 46 道不同的题。其中高关注度 11 道、活跃 27 道、长尾 8 道，覆盖组合、数论、概率、分析、代数几何、计算机理论和优化。主流程在本轮预算内暂停。补充从 OEIS 与 MathOverflow 的公开目录抽查低关注度原题，由 Codex 在批量运行外补选了组合数学长尾的 488560。其原帖有两条澄清评论，MathOverflow API 返回零个公开回答。 [MathOverflow 原帖数据](https://api.stackexchange.com/2.3/questions/488560?site=mathoverflow) · [原帖评论数据](https://api.stackexchange.com/2.3/questions/488560/comments?site=mathoverflow&filter=withbody)

排除了原题尚显示未解决但已找到完整在先成果的候选。OEIS A399993 有公开 Lean 反证，MathOverflow 487169 的两个周期猜想有公开证明，MathOverflow 513017 的作者已在论文中给出完整证明。 [A399993 的在先反证](https://github.com/zhanfan-818/a399993-disproof/commit/7609eb4d3550fb8149704f2a62905923e0cc17a9) · [487169 的在先证明](https://github.com/jarik1999/math-proofs/commit/8e72f58daaf7bfe02d83c4004fbcdb431979d2f1) · [513017 的在先论文](https://arxiv.org/abs/2607.10643)

488560 以题号、标题及两式特征分别检索网页、GitHub 提交与 Issue、Left to Solve、arXiv 和 Crossref。可访问来源未检出解决同一题面的公开证明。检索返回了含 $1/(n-k)$ 因子的相邻问题 510600，公式和假设与这次选中的命题不同。Palomar 数据接口返回 HTTP 403，登记库覆盖仍有缺口。结论仅反映本轮检索范围。 [相邻问题 510600](https://mathoverflow.net/questions/510600/pairs-of-symmetric-recurrences-for-certain-coefficients) · [Palomar 注册库](https://palomar-registry.org/)

## 证明

固定任意表的截断大小 $N$。设 $U_{k,n}=T(n,k)$（当 $k\le n$），其余位置为零。另设 $A$ 是严格上三角矩阵，在 $k<r$ 时令

$$
A_{k,r}=f(r-k+1)(-1)^{r-k+1}\binom{r}{r-k+1}.
$$

在第一条递推中令 $r=k+j-1$，并使用负上标恒等式 $\binom{-k}{j}=(-1)^j\binom{k+j-1}{j}$。对每个 $k<n$，原递推等价于 $U_{k,n}=(AU)_{k,n}$。结合对角线为 1 和下三角为零，得到 $(I-A)U=I$。整数环上的有限方阵有左逆就有右逆，故 $U(I-A)=I$。

取右逆式的 $(k,n)$ 项并令 $r=n-j+1$，就得到原题要求的第二条递推

$$
T(n,k)=
\sum_{j=2}^{n-k+1}
 f(j)\binom{n}{j}\,T(n-j+1,k)(-1)^j .
$$

任意 $1\le k<n$ 都包含在某个有限截断中，所以证明覆盖整张表。Lean 直接使用 Mathlib 的整数广义二项式函数，核对了负上标恒等式和两次换元下的完整求和区间。

## 本机复跑

命题和证明位于 [MO488560.lean](MO488560.lean)。[MO488560Verify.lean](MO488560Verify.lean) 重新写出原帖的两条求和式与全部下标条件，再把已证明定理应用到这个签名。实际退出码和公理审计见 [本机运行报告](verification.json)。

在四机在线调度仓库根目录用 PowerShell 执行。先将环境变量 FORMAL_CONJECTURES_PROJECT 设为已构建的 Formal Conjectures 工作树，将 LEAN_BIN_DIR 设为实际工具链的 bin 目录。所需版本见核验报告。以下命令在临时目录生成二进制文件。

~~~powershell
$fc = (Resolve-Path $env:FORMAL_CONJECTURES_PROJECT).Path
$bin = (Resolve-Path $env:LEAN_BIN_DIR).Path
$artifact = (Resolve-Path 'agent-demo/mo-488560').Path
$proofRun = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$libs = @("$fc/.lake/build/lib/lean") + @(Get-ChildItem "$fc/.lake/packages" -Directory |
  ForEach-Object { Join-Path $_.FullName '.lake/build/lib/lean' } | Where-Object { Test-Path $_ })
$savedLeanPath = $env:LEAN_PATH
$env:LEAN_PATH = (@($proofRun.FullName) + $libs) -join [IO.Path]::PathSeparator
Copy-Item -LiteralPath "$artifact/MO488560.lean", "$artifact/MO488560Verify.lean" -Destination $proofRun
Push-Location $proofRun
try {
  & "$bin/lean.exe" -DwarningAsError=true -o MO488560.olean MO488560.lean
  if ($LASTEXITCODE) { throw '证明编译失败' }
  & "$bin/lean.exe" -DwarningAsError=true -o MO488560Verify.olean MO488560Verify.lean
  if ($LASTEXITCODE) { throw '原题签名编译失败' }
  & "$bin/leanchecker.exe" --verbose MO488560 MO488560Verify
  if ($LASTEXITCODE) { throw '定理重检失败' }
} finally {
  Pop-Location
  $env:LEAN_PATH = $savedLeanPath
}
~~~

要从 MathOverflow 自动找新的原题，可以执行下列命令。488560 已登记为本地完成的案例。公开目录和检索结果会更新。

~~~powershell
python -u -X utf8 -B agent-demo/run_demo.py --discover --source mathoverflow --batch-size 4 --max-batches 6 --proof-rounds 2 --model gpt-6.2-sol --out agent-demo/runs/mathoverflow
~~~
