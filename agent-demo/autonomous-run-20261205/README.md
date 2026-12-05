# 2026 年 12 月 5 日自主找题运行

Agent 从 MathOverflow 目录实时取题，按领域和关注度轮换。调用时没有指定题号。此处保留目录来源、候选排序、各批检索词、在先证据、选题决定及求解状态。[运行记录](run.json)

第一轮读取 34 个目录页，归并出 400 道候选。匿名 GitHub 查询遇到限流，第一批 4 道里排除了 3 道已有结果或同题记录，1 道需补查。使用本机 Git 登录继续查新，新的三批中有两道达到 `no_exact_match`，之后从查新检查点恢复选题。Agent 先选了 MathOverflow 517001，再尝试 516565。两道的证明生成均没有产生可交给 Lean 的完整证明。数论补扫 4 批、12 道；后半段 Stack Exchange 返回 429。后续版本遵守服务的 `Retry-After`，到期再续查。

同名转帖的定向复测找到 MathOverflow 516913 在数学 Stack Exchange 的完整论证。本次留存的原始查新判定为 `uncertain`，复测确认存在在先答复，因此没有将它计入新成果。[题面](https://mathoverflow.net/questions/516913) · [在先答案](https://math.stackexchange.com/a/5156173)

## 复跑

在仓库根目录执行，需要已登录 Codex CLI、Lean 4.33.1 和已构建的 Formal Conjectures。网络内容和查新结论会随时间变化。每次使用新的输出目录。

```sh
python agent-demo/run_demo.py --discover --source mathoverflow --github-auth --batch-size 4 --max-batches 28 --proof-rounds 3 --lean /path/to/lean --lean-project /path/to/formal-conjectures --lean-repair 3 --model gpt-6.2-sol --out agent-demo/runs/autonomous-lean
```

续扫可加 `--continue-from <上次目录>/run.json`。这里发布的 JSON 是紧凑档案，包含查询状态、可定位的证据及原始响应 SHA-256。续扫应使用命令在本机产生的完整 `run.json`。
