# 2026 年 12 月 5 日自主找题运行

Agent 从 MathOverflow 按领域和关注度分批筛原题。完成 **33 批**，记录涉及 **102 道不同的原题**，包括查新结果不完整的题。该次运行没有指定目标题号。先行结果、候选排序、模型选题、网络限流和失败尝试均在记录中。[查新与决策记录](run.json)

**结果。** 组合数学长尾批次自行选出 **MathOverflow 509200**。Agent 证明，对每个自然数 $n\ge1$，题设三角递推的第 $n$ 个对角项等于 OEIS A000311 的第 $n$ 项。命题覆盖全体 $n\ge1$。Lean 构建、公理检查、独立签名复核及内核重放均通过。[完整证明、Lean 源码与复跑](mo-509200/README.md)

最初的续查由 Agent 选出 517001 和 516565，未得到完整证明。516475 的阈值区间草稿遗漏了随机过程部分，独立表述审阅判定范围不足。516913 的同名补查定位了在先答案。对 509200 做了范围核对及补充查新，未检出同一三角递推的在先证明。更换因超时而无法构建的全量 Mathlib 导入后，证明器在锁定定理下按 Lean 诊断完成六次修订。[516475 失败分析](mo-516475/attempt.json) · [516913 在先答案](https://math.stackexchange.com/a/5156173)

## 复跑

在仓库根目录执行，需要已登录 Codex CLI、Lean 4.33.1 和已构建的 Formal Conjectures。网络内容和查新结论会随时间变化。每次使用新的输出目录。

```sh
python agent-demo/run_demo.py --discover --source mathoverflow --github-auth --batch-size 4 --max-batches 28 --proof-rounds 3 --lean /path/to/lean --lean-project /path/to/formal-conjectures --lean-repair 3 --model gpt-6.2-sol --out agent-demo/runs/autonomous-lean
```

续扫可加 `--continue-from <上次目录>/run.json`。复用已抓取的目录可加 `--catalogue-from <采集目录>/run.json`。这里发布的 JSON 是紧凑档案，包含查询状态、可定位的证据及原始响应 SHA-256。续扫应使用命令在本机产生的完整 `run.json`。
