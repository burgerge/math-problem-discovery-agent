# 数学问题自动发现与求解 Agent

[Agent 数学案例及复跑记录](RESULTS.md) · [数学研究成果](../research-results/README.md)

## 多领域取题与跨平台查新

```sh
python -m pip install networkx==3.6.1 PyYAML==6.0.3
python agent-demo/run_demo.py --discover --out agent-demo/runs/portfolio
python agent-demo/run_demo.py --discover --source mathoverflow --batch-size 4 --max-batches 6 --proof-rounds 2 --model gpt-6.2-sol --out agent-demo/runs/mathoverflow
python agent-demo/run_demo.py --discover --field number-theory --attention long-tail --out agent-demo/runs/number-theory
python agent-demo/run_demo.py --discover --continue-from agent-demo/portfolio-example.json --out agent-demo/runs/portfolio-continued
```

从仓库根目录运行，每次使用一个新输出目录。需要已登录的 Codex CLI 和公开平台网络访问。可省略 `--field`、`--attention` 以跨层抽样。支持图论 `graph-theory`、组合数学 `combinatorics`、数论 `number-theory`、代数几何 `algebra-geometry`、泛函分析 `analysis`、概率 `probability`、计算机理论 `computer-science` 和优化常数 `optimization`。

1. 从 Left to Solve 的公开目录按知名、活跃、较易三个视图取样，叠加 WOWII 原题和官方评论。Erdős 官方社区数据库用于核对原命题状态。跨来源只在题号与原声明身份一致时合并，变体和归约子题保留独立身份。 [Left to Solve 公开 API](https://lefttosolve.com/join) · [Erdős 社区数据库](https://github.com/teorth/erdosproblems)
2. **关注度与难度分开**。`high` 表示标志性题源、有奖金、平台知名度至少 80 或至少两名在线 Agent。其余知名度至少 45 或有在线 Agent 的条目为 `active`。有信号但低于这些阈值的条目为 `long-tail`，缺少信号的条目为 `unmeasured`。分层数量反映本轮取样，平台关注度只是一项代理指标。
3. 入围题先用题名或精确编号，再用数学对象和目标性质的英文短语检索。GitHub 同时查公开 Issue／PR 和仓库名称、描述、README。对仓库候选读取固定提交的文件树，按题面别名定位专题 README、Lean 和论文源码，再追踪正文中的在先仓库或提交。另查 arXiv、Left to Solve、Palomar 和 Crossref，WOWII 也核对 Blair 归档与 AI Village 日志。 [GitHub 搜索 API](https://docs.github.com/en/rest/search/search) · [GitHub 文件树 API](https://docs.github.com/en/rest/git/trees#get-a-tree) · [arXiv API](https://info.arxiv.org/help/api/user-manual.html) · [Palomar 查询说明](https://palomar-registry.org/llms.txt) · [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [AI Village 工作日志](https://gitlab.com/ai-village-agents/village/graffiti-verification)
4. 每批默认查 4 道，优先安排一个可独立计算核验的候选，其余优先补查访问次数较少的领域与关注度组合。当前页没有待查题就翻页。每批留下检查点。对照量词、假设和结论，区分同题已解、已有同题研究、局部覆盖、未检出同题和待复查。源站故障、返回不完整及缺少可定位证据会留待复查。`no_exact_match` 表示本轮检索未发现同题证据。

### MathOverflow 自动求解

**取题。** 默认搜索各题库。用 `--source mathoverflow` 可只取 MathOverflow 原帖。程序按八个领域的站点标签抓取零回答问题，分别使用票数、最近活动和最近发布排序，按页读入。高关注度定义为至少 20 票或 2,500 次浏览，其余至少 5 票或 500 次浏览的题划为活跃，余下划为长尾。原帖与 Left to Solve 的同题目录项共用编号。 [MathOverflow 公开 API](https://api.stackexchange.com/docs/no-answer-questions)

**查新。** 逐条读取原帖正文、评论和回答。GitHub 另按题号查直接提交和 Gist，并读取固定版本的补丁或源码。原帖明确提及 OEIS 编号时，会在 Left to Solve 复查同编号条目和对应猜想。对于已在原帖给出完整论证、只征求参考文献或只提供研究方向的帖子，保存相应判定后继续查下一题。已归档的 488560 从候选池排除，并保留其来源为早期批量运行结束后的补选。 [GitHub 提交搜索 API](https://docs.github.com/en/rest/search/search#search-commits) · [488560 归档](mo-488560/README.md)

**求解。** Codex 在本批通过查新的原题中选题，尝试完整证明或反例。初审或终审发现缺口时，下一轮将具体缺口写入修订输入。未闭合的题保留每轮记录，流程继续找题。两次独立模型审阅都接受时，记录为 `model_review_passed`。启用 Lean 后，另一独立会话对照原题全文与 Lean 命题。审阅通过后锁定目标，失败时只修改证明体，并用真实编译诊断反馈。通过严格构建、公理检查、独立签名复核及 `leanchecker` 重放才记为 `kernel_verified_general`。若未通过，继续尝试本批和后续候选。

```sh
python agent-demo/run_demo.py --discover --source mathoverflow --github-auth --batch-size 4 --max-batches 28 --proof-rounds 3 --lean /path/to/lean --lean-project /path/to/formal-conjectures --lean-repair 3 --model gpt-6.2-sol --out agent-demo/runs/autonomous-lean
```

Lean 模式增加二项式、组合恒等式、数列、模运算、多项式、泛函方程等专题页，先在各领域和关注度抽取题面，再让 Codex 排序。排序影响同层先后；分批仍按领域和关注度轮换。全程无需输入目标题号。联网运行的目录内容与查新结果会随时间更新。

可用 `--github-auth` 让 Git 凭据管理器提供已有 GitHub 登录，缓解匿名限流。认证请求限制为公开搜索和已确认公开的仓库。不加此选项时走匿名查询。用 `--catalogue-from <上次目录>/run.json` 可以复用已采集的 MathOverflow 目录，候选的查新仍访问各来源。数学 Stack Exchange 的原帖转帖线索与同名检索命中都会核查回答与评论。API 限流时回到 MathOverflow 公开题面核对回答数和可见评论。需进一步核实的折叠评论、已有回答和明确转帖会阻止候选通过。未完成的同名补查在记录里标记为 `optional_search_deferred`。

通过查新的可计算候选由 Codex 选题，执行器求解并独立复算证书，核验完成即停止。若题库扫完时只有通过查新但未接计算器的候选，保存一次数学尝试及独立模型复核。可以用 `--batch-size` 调整每批题数，用 `--max-batches` 设置本轮上限。下次通过 `--continue-from <旧运行目录>/run.json` 沿用已有同题、局部覆盖及归约的结论。查新未完成或尚无决定的题仍可重试。执行器保留 `run.json`、同目录下的 `sources/` 和生成的证书。

### 跨平台实测

2026 年 12 月 5 日的自主选题运行涉及 102 道公开原题。Agent 在组合数学长尾批次选中 MathOverflow 509200，给出一般证明并通过 Lean 独立重放。[运行档案](autonomous-run-20261205/README.md) · [完整证明与复跑](autonomous-run-20261205/mo-509200/README.md)

MathOverflow 的首次联网试跑读取 24 个目录页，分两批查了 8 道。Agent 选中了转载在 MathOverflow 的 Ordowski 猜想，给出发散反证并通过两次模型审阅。该题已有按 OEIS 编号登记的反证，本次属于复验。针对这次查新漏项，加上了显式 OEIS 编号跨库复查和对审阅新增链接的复查门槛。此次试跑还核对到 MathOverflow 518368 已有完整分类。 [自动试跑记录](mathoverflow-example.json) · [Ordowski 猜想的在先反证](https://lefttosolve.com/p/oeis-a007097)

补查后用同一个 MathOverflow 题号专项复验，系统通过 A007097 的目录别名判定同题已解。该题在续跑中被排除。本机续跑另查 6 批、18 道题，本轮没有新的完整证明。部分 Gist 查询遇到限流，随后改为先筛已明确提到题号或题名的检索片段，再读取公开页面给出的固定版本文件。

2026 年 12 月 5 日的默认运行从 8 个领域归并出 69 个候选，首批查 4 题，再补查 2 题。3 题存在归约或同题工作待复查，3 题只有局部或有附加假设的成果。Babai–Seress 例同时命中 GitHub 的归约记录和 arXiv 的相关直径界。这轮没有候选进入求解。 [本轮查新摘要](portfolio-example.json) · [有限单群直径的相关界](https://arxiv.org/abs/1511.08535)

续查沿用前 6 道的结论，按 8 个领域、4 档关注度运行了 5 批，新增 20 次题目检索，其中一次重试了未完成的查新。WOWII 第 232 题因 GitHub 上已有同题 PR 排除。第 344 题初检通过并完成有限计算，深查发现已知定理能推出原式，因此从研究候选中排除。最后选中图论、关注度未测量的 WOWII 第 343 题。 [分批运行档案](batch-example.json) · [第 232 题的同题 PR](https://github.com/FlareZ123/sniper/pull/2229) · [第 344 题的先行定理](https://math1um.github.io/Research/r08.pdf#page=3)

第 343 题的早期查新漏了直接提交到 GitHub 仓库中的证明。两套程序复算了全部 **920** 棵 3 至 12 阶且有度为二顶点的非同构树，每棵都满足原式，6 阶首次出现取等。一般证明和 Lean 复跑保留为独立复现案例。 [第 343 题原文](https://www.uhd.edu/academics/sciences/mathematics-statistics/wowii/index.html) · [一般证明](wowii-343-proof.md)

接入 MathOverflow 之前的续扫跑了 12 批，查新 46 道。随后单独补选了 MathOverflow 488560，用 Lean 核验了整数三角表两条递推的完整结论。题面、查新范围和复跑命令见 [488560 证明档案](mo-488560/README.md)。

### GitHub 仓库复查

旧流程的 GitHub 请求只索引 Issue／PR 的标题和正文。第 343 题的同题证明已经直接提交到仓库，旧查询返回零条。复查用 `"WOWII" "343" in:name,description,readme` 命中 3 个仓库，随后沿 `Estereg/math-results` 的专题 README 定位到 `levzzz5154` 于 2026-11-27 提交的 Lean 源码。审阅 Agent 比对定理后给出 `solved_exact`。该题已登记为 `published_proof_exists`，新选题时排除。 [复查档案](github-priority-example.json) · [Estereg 专题 README](https://github.com/Estereg/math-results/blob/a6c173a3a5ebd3d320e59e44457c328b044c7127/graffiti-343/README.md#L51) · [levzzz5154 的 Lean 源码](https://github.com/levzzz5154/open-problems-lean/blob/5fac952e5ea3aebe76ece3fc5f32999e99a34d87/Graffiti343.lean#L103-L105)

```sh
python agent-demo/priority_search.py --recheck agent-demo/github-priority-example.json --problem wowii:343 --out agent-demo/runs/priority-343 --model gpt-6.2-sol
```

每题查看最多 6 条 GitHub Issue／PR、4 个仓库和 2 个一跳引用，每仓库按文件类型限量读取。arXiv 保留前 8 条，Crossref 保留前 4 条。原始响应和 SHA-256 与报告同目录。仓库正文和源码交给审阅 Agent 比对命题；只有文件名的 PDF 或网络故障会进入待核对状态。该入口也能复验已登记的题，适合检查查新规则。

保存 A007097 修正项之前的另一轮续扫分 12 批查了 47 道题，专项查新另核对了数个 WOWII 在先成果。原始 Ordowski 猜想有先行反证和主项证明，后续案例求解了 OEIS A007097 的两个显式修正项，并保存前 11 步独立复算与两次证明审阅。 [A007097 证明及复跑命令](oeis-a007097/README.md)

从前六题的摘要续查可以使用开头的第三条运行命令。对本次已有的运行目录，独立验算不需要网络或模型。

```sh
python agent-demo/graph_trial.py agent-demo/runs/batch-20261205-343
```

## 一般证明重试与 Lean 核验

对已核验的有限实验，可以让 Agent 从原题和定义重新尝试一般证明。盲跑只读取官方题面、定义与有限证书，忽略旧运行里的证明、选题理由及审阅意见。新草稿先交给独立会话审阅。有缺口时，把具体错误和待证命题反馈给下一轮，允许换证明思路。通过初审后，再由另一个只看原题和当前草稿的会话终审。终审发现缺口也进入修订。默认总预算为 4 轮，耗尽时保存最后的缺口。

```sh
python agent-demo/run_demo.py --proof-replay agent-demo/runs/batch-20261205-343 --model gpt-6.2-sol --proof-rounds 4 --lean /path/to/lean --lean-project /path/to/formal-conjectures --lean-repair 4 --out agent-demo/runs/proof-343
python agent-demo/full_lean343.py --lean /path/to/lean --lean-project /path/to/formal-conjectures --out agent-demo/runs/formal-343-verify
python agent-demo/full_lean343.py --lean /path/to/lean --lean-project /path/to/formal-conjectures --model gpt-6.2-sol --repair-rounds 4 --out agent-demo/runs/formal-343-repair
```

Windows 上将 `/path/to/lean` 换成 `lean.exe` 的实际路径。证明复跑在 PATH 上寻找 Lean，也可以显式传入路径。使用 Lean 4.33.1 和已构建的 Formal Conjectures `9097e2f90e66d2f6244209cb1c07f7120d17ec53`，其 Mathlib 提交为 `0df444a360eaa60ab8c11dca51a86af692955474`。如果还没有依赖缓存，可在 Formal Conjectures 仓库中运行 `lake exe cache get`，再用 `lake build +FormalConjecturesForMathlib.Combinatorics.SimpleGraph.AnnihilationNumber +FormalConjecturesForMathlib.Combinatorics.SimpleGraph.Domination` 构建所需数学定义。 [Formal Conjectures 固定版本](https://github.com/google-deepmind/formal-conjectures/tree/9097e2f90e66d2f6244209cb1c07f7120d17ec53)

第一条命令盲跑自然语言证明，再启用一般定理的 Lean 反馈循环。第二条独立复验已归档的 Lean 源码，无需模型。第三条只测试 Lean 反馈循环。在线 `--discover --lean ... --lean-project ...` 另支持 MathOverflow 原题的一般证明或反例。用
`python agent-demo/open_lean.py <档案目录> --lean /path/to/lean --lean-project /path/to/formal-conjectures`
可离线重放含 `ProblemProof.lean` 和 `open-lean.json` 的成功运行。已取到完整数学推导但尚无 Lean 证明时，可从原联网记录继续。新的 Codex 会话先判断推导是否覆盖原题，再形式化并接收真实编译反馈。

```sh
python agent-demo/open_lean.py --from-run agent-demo/runs/autonomous-lean/run.json --out agent-demo/runs/formal-resumed --lean /path/to/lean --lean-project /path/to/formal-conjectures --model gpt-6.2-astra
```

若需要独立复跑早期有限证书，可执行 `python agent-demo/lean_check.py agent-demo/runs/batch-20261205-343 --lean /path/to/lean`。

- `proof-loop.json` 保存每轮草稿、缺口、修订和终审。两次独立模型审阅通过时标记为 `model_review_passed`。
- `lean-general/` 形式化整个一般命题。最深点贪心证明全支配集与开邻域打包的基数关系。沿度二顶点的唯一子邻点，证明同分量通向同一终点，并将例外叶子注入度二诱导子图的连通分量。无分支时由握手定理直接约束例外叶子数。
- Lean 修订模式固定目标定理和其他代码。每轮调用编译器，把实际诊断回传给 Agent，只允许替换指定证明体。独立核对文件直接以题库的总支配数和补图湮灭数重述签名，并审计公理。成功时记录为 `kernel_verified_general`。 [Lean 公理审计说明](https://lean-lang.org/doc/reference/latest/Axioms/)

2026 年 12 月 5 日的自然语言盲跑在第二轮通过两次独立审阅。早期 Lean 检查覆盖 3 至 12 阶的 920 棵树和两个计数引理。后续的一般定理运行从一份把半阶数直接用于结论的失败证明体起跑，Agent 根据 Lean 的类型不匹配诊断补上补图湮灭数的界。完整定理及独立签名复述都通过 Lean 检查，公理审计只有 `propext`、`Classical.choice`、`Quot.sound`。 [早期审阅档案](proof-loop-example.json) · [一般定理核验档案](proof-general-example.json)

## WOWII 单题库演示

在仓库根目录执行。实时运行需要 PATH 上有已登录的 Codex CLI。每次使用一个新的输出目录。

```sh
python -m pip install networkx==3.6.1
python agent-demo/run_demo.py --wowii-only --model gpt-6.2-sol --out agent-demo/runs/discovery
python agent-demo/graph_trial.py agent-demo/runs/discovery
```

第一条运行命令实时获取 WOWII 官网的题库、评论和定义。程序筛查总支配数条目，按题号核对 Blair 的固定成果索引，结合官网状态与评审注释排除已有结果，再对精确支持的题面调用 Palomar 和 Crossref 查找在先线索。Codex 根据候选公式和检索证据选题。搜索器穷举 3 至 7 阶连通无标号图，独立核验器用子集枚举和另一套图算法重新计算。若在范围内未找到反例，Codex 还会读复算结果再试一次一般证明。

首版支持三种明确的总支配数上界：湮灭数加无四环指示量、湮灭数加度为二的顶点数、以及最小顶点距离和上界。程序按完整题面和定义筛选，每轮由 Codex 选择一题。Palomar 登记命中和 Crossref 标题中明确提及同题的命中会转为待复查。其它检索结果作为线索保留，查新范围以记录的来源和查询式为准。 [WOWII 官网](https://www.uhd.edu/academics/sciences/mathematics-statistics/wowii/index.html) · [NetworkX 图谱](https://networkx.org/documentation/stable/reference/generated/networkx.generators.atlas.graph_atlas_g.html)

参考 Blair 的三项公开材料，将候选与排除理由、按精确命题保存的查新证据、以及可单独重跑的核验入口分别记录。Blair 的发布包使用 Lean 内核复核。本演示的程序核验使用 Python，生成的一般证明草稿单独标注审查状态。 [候选分流档案](https://raw.githubusercontent.com/derekblair/math-proofs/af6904cc3fa537b5c4dcea9561b24b69177c6ee1/research/dossiers/seam-b-triage-20261114/TRIAGE-SEAMB.md) · [查新记录](https://raw.githubusercontent.com/derekblair/math-proofs/af6904cc3fa537b5c4dcea9561b24b69177c6ee1/research/lean-verified-2026-11-25/PRIORITY.md) · [独立验证脚本](https://raw.githubusercontent.com/derekblair/math-proofs/af6904cc3fa537b5c4dcea9561b24b69177c6ee1/research/lean-verified-2026-11-25/verify.py)

### 实测一轮

2026 年 12 月 4 日，下载 **526** 条官网题目，其中 **151** 条关联总支配数定义。三条可尝试的候选为 **298、299、310**。Blair 索引命中的 **255、256、268、269、271** 均排除。Codex 选了 **310**，在 **994** 个 3 至 7 阶连通无标号图中未发现反例，两套程序独立结果一致。随后模型给出了广度优先搜索树的一般证明草稿，经人工逐步复核，证明与有限证书分别归档。 [原始运行记录](discovery-example-run.json) · [第 310 题证明复核](discovery-310-review.md)

`run.json` 包含筛选、查询、模型决策、计算结果和证明草稿。`sources/` 保留实际读取的响应及其哈希，`graph-certificate.json` 记载例图、覆盖范围与最小余量。仓库附带本次运行记录，运行目录保存在本地。最后一条命令脱离模型和网络，使用本地快照独立复核计算证书。

## 四机检查点演示

这个演示先按已有查新记录筛选候选，再让 Codex 根据两个检查点的实时复核结果选择下一步。执行器只接受预设动作。它调用原有搜索脚本续跑一轮，再用原有的对称状态核验器和保留机器编号的核验器检查证书。

候选范围是 `candidates.json` 中固定的历史样例。WOWII 422c 因已记录在先反例被排除，四机调度因已有可复核的检查点进入实验。新选题的文献查新由用户另行进行。参考项目将候选、反例和独立核验器分别保存。 [AI Village Graffiti Verification](https://gitlab.com/ai-village-agents/village/graffiti-verification) · [图论猜想搜索 FunSearch 实现](https://github.com/saami783/Funsearch)

### 实测记录

2026 年 12 月 4 日，在 Python 3.13.2、NumPy 2.4.3、SciPy 1.18.1 下，实际调用 Codex CLI 0.171.0-alpha.13，以 `gpt-6.2-sol` 比较两个检查点。搜索预算为一轮、最多 60 秒。 [完整运行记录](example-run.json)

| 阶段 | 实测结果 |
| --- | --- |
| 筛选 | 保留四机调度，因在先结果排除 WOWII 422c |
| 双核验检查点 | 第 28 件分支为 `1.732538457436`，第 27、28 件分支为 `1.732538876777` |
| Codex 决策 | 选择 `resume_27_28`，以两者中已核验下界较高的检查点为起点 |
| 续跑与核验 | 得到 `289614394969/167161814774`，即约 `1.732539188813`。覆盖 1,911 个对称状态、44,555 个保留机器编号的状态，最多 37 件作业 |
| 证书比对 | 搜索用时约 5.1 秒。离线重放生成的证书与实时运行及原研究主证书逐字节一致，SHA-256 为 `8f26207ae66a138b0e29b08b704f68140bb21bacfcbebdc9570d41698ad5feca` |

这次演示复现的是已公开的下界。`verified` 表示本次生成的证书通过两套 Python 核验，Lean 证明和内核日志见主项目。 [原搜索归档](../experiments/REPLAY.md) · [Lean 核验记录](../main-proof/kernel.log)

### 复跑命令

以下命令在仓库根目录执行。搜索依赖 NumPy 和 SciPy，实时决策还需要 PATH 上有已登录、支持 `exec --output-schema` 的 Codex CLI。每次指定一个新的输出目录。`--model` 可省略以使用 Codex CLI 的内置默认模型。

```sh
python -m pip install numpy==2.4.3 scipy==1.18.1
python agent-demo/run_demo.py --model gpt-6.2-sol --out agent-demo/runs/live
```

离线重放先重新核验检查点并比对记录，再执行保存的动作，整个重放过程使用本地脚本。实际决策可能随模型变化，搜索结果也可能随数值库版本变化。

```sh
python agent-demo/run_demo.py --replay agent-demo/example-run.json --out agent-demo/runs/replay
python model/verify_four_machines.py agent-demo/runs/replay/certificate.json
python model/audit_labelled.py agent-demo/runs/replay/certificate.json
```

只看已归档结果时，直接用标准库复核现有证书即可。

```sh
python model/verify_four_machines.py main-proof/certificate.json
python model/audit_labelled.py main-proof/certificate.json
```

运行目录的 `run.json` 记录候选、核验反馈、动作及依据、预算和状态。执行搜索时另存 `search.log`，产出证书时保存 `certificate.json`。`stopped` 表示选择停止，`no_improvement` 表示本轮搜索未写出改进证书，`timeout` 或 `failed` 对应相应步骤的运行失败。

## 测试

```sh
python -m unittest discover -s agent-demo -v
```

测试覆盖题面语义、官方评论和在先结果去重、选题到独立复核、篡改证书的拒绝，以及四机搜索重放。
