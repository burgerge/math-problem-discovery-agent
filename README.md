# Math Problem Discovery Agent

English · [简体中文](README.zh-CN.md)

This research agent searches public mathematics problem collections, checks for prior work, and uses Codex to attempt a proof or counterexample. For MathOverflow originals, the Lean mode checks that the formal statement matches the source, revises only the locked theorem's proof, and independently replays successful results with `leanchecker`.

[Run the agent](agent-demo/README.md) · [Research portfolio](research-results/README.md) · [Agent runs and replays](agent-demo/RESULTS.md)

## Four-machine online makespan scheduling in Lean 4

张晨阳 · 28 November 2026

For every deterministic online algorithm on four identical machines, there is an input of at most **37 jobs** on which the makespan ratio is at least **289614394969 / 167161814774 = 1.732539188812671…**. The bound improves Janke's $`14350/8283`$ adversary. The optimal four-machine competitive ratio remains open. [Janke's construction](https://arxiv.org/html/2611.10440v1) · [Prior work and scope](PRIOR-WORK.md)

**中文概览。** 在四台相同机器上，每个确定性在线算法都存在至多 37 件作业的输入，使完工时间至少达到离线最优的 1.732539 倍。[中文介绍](README.zh-CN.md)

## Model and proof idea

Jobs have positive integer processing times and arrive one at a time. The algorithm must assign each job immediately and irrevocably, with no advance knowledge of the remaining sequence. An adversarial tree chooses the next job after seeing the previous assignments. Once an algorithm is fixed, a path through this tree gives a concrete input.

1. Extend Janke's prefix and retune the job lengths. In the strongest certificate, the 27th and 28th job lengths can depend on earlier assignments.
2. At each terminal choice, provide a feasible offline four-way partition with makespan $`U`$. The verifier checks that each job occurs once and that the online makespan $`C`$ satisfies $`167161814774 C\ge289614394969 U`$. Since the offline optimum is at most $`U`$, this proves the target ratio on that path.
3. Cover every nonterminal machine choice by a successor with the correct job history and updated loads. The verified root is the state with no jobs and four empty machines. [Strongest certificate](main-proof/certificate.json) · [Lean theorem](main-proof/lean/FourMachineStrategy.lean)

| Certificate | Certified ratio | Largest job |
| --- | ---: | ---: |
| Strongest bound | 289614394969 / 167161814774 | 2,513,791,877,937,682 |
| Compact integer certificate | 235001 / 135641 | 279,677 |

Independent replay of the strongest certificate checks 1,911 symmetry-reduced states and 44,555 states with labelled machines. The search experiments compare early branching with reoptimizing a common prefix. [Controlled comparisons](README.zh-CN.md#提前分支的效果) · [Search code](model/branch_search.py)

## Verification

The two certificates have Lean 4 proof projects. The main statement `FourMachine.allChoicesBound` covers all machine choices and compares the online makespan against the offline optimum. The strict comparison with the previous bound is checked separately. The search trajectories are documented as computational experiments. [Main kernel replay](main-proof/kernel.log) · [Compact kernel replay](compact-proof/kernel.log)

Run these from the repository root using Python's standard library.

~~~sh
python model/verify_four_machines.py main-proof/certificate.json
python model/audit_labelled.py main-proof/certificate.json
python model/verify_four_machines.py compact-proof/certificate.json
python model/audit_labelled.py compact-proof/certificate.json
~~~

Run these from either `main-proof` or `compact-proof`. The toolchain file pins Lean 4.33.1 and the manifest pins Mathlib. The main bound uses the standard axioms `propext`, `Classical.choice` and `Quot.sound`.

~~~sh
lake exe cache get
lake --wfail build
lake env leanchecker -v FourMachinePaths FourMachineCertificate FourMachineStrategy FourMachineCapped
~~~
