# 四机调度的公开记录与贡献边界

查核日期为 2026 年 11 月 28 日（北京时间）。比较对象取四台同速机器、逐件到达、确定性、不可抢占、完工时间的最坏竞争比。对所有算法的下界、单个算法的坏例、固定构造的证书及算法上界分别比较。

## 同一问题

| 已核对的记录 | 结论和关系 |
|---|---|
| [Braun、Chung、Graham，2025](https://doi.org/10.1007/s10951-025-00843-2) | 分层整数序列逼近 $\sqrt3$，并研究给定作业数时的绝对竞争比。 |
| [Janke，2026-11-07 提交的 v1](https://arxiv.org/html/2611.10440v1) | 定理 2 用至多 29 件作业证明 $14350/8283$。本文沿用其镜像分支构造；作业时长、附加前缀、可分支位置及离线分组经过重新搜索。Janke 在作业数上更省。 |
| [AFTD，2026-11-11 的固定提交](https://github.com/rainwangphy/aftd-platform/blob/f2aac8b3ad959e0bbd5ef3b2c309e1430ac200ee/lean/AFTD/Kb/Tcs/OnlineFourMachineOfflinePackingsVerified.lean) | 实际检查其 Lean 定理 `online_four_machine_offline_packings_verified`，结论为列表含 124 份证书且全部满足离线排程检查；项目自己明确标注覆盖范围。它早于本工作在同题使用了 Lean。这里的主定理另要求每次在线落点都有停止不等式或合法后继。 |
| [Xiao、Tan，2026-11-24，表 1](https://arxiv.org/html/2611.32565v1) | 新的五机专门下界为 1.74916；文章单列四机，以 Janke 为参照。其对不固定机器数的结论不能代入四机。 |
| [Chen、van Vliet、Woeginger，四机调度算法](https://doi.org/10.1016/0167-6377(94)90071-X) | 算法上界为 $26/15$。与本工作有证书的下界还相差约 0.000794145。 |

另核查了涉及 [Temporal Fair Division](https://arxiv.org/html/2611.23782v1) 的引文。其增量式分配部分允许事先知道整个输入。异速机器的论文允许对抗者指定机器速度，题设也有差异。[异速机器模型与数值](https://doi.org/10.1007/s10951-012-0288-7)

## 两个方法

**末两件只检验最轻与次轻机器。** Janke 附录步骤 28–29 已在具体状态利用同样的轻重分支。我们的 `TwoLightest.lean` 给出独立的一般表述。设 $a\le b\le c\le d$；若倒数第二件放在第 2、3、4 台，放完后最小负载均为 $a$，最大负载单调不减。当最后作业可依本次落点选择、离线界只依作业历史时，停机或再发一件的成功条件对这两种负载单调。因此检查第 1、2 台可推出全部四台。在检索范围内未定位到先前逐字相同的通用引理，现有资料足以确认这种末端分支思想有先例。[Janke 附录](https://arxiv.org/html/2611.10440v1)

**固定目标反推整数作业。** Janke 已按目标比研究对抗博弈；对其他调度模型也早有固定目标搜对抗树的方法。MetaOpt 通过优化反求困难实例；Böhm 与 Simon 利用整数对抗博弈和离线装箱证书改进在线装箱伸缩下界。在线性约束舍入时预留的 $\tfrac12\sum_j |a_j|$ 余量直接来自各坐标误差不超过 $1/2$ 的三角不等式，也是盒形不确定集的标准估计。我们公开的具体组合是在四机分支模板上固定比值、以最大作业时长为优化目标，再逐路径验算整数结果。没有证明 279,677 是最小可能时长，也不主张反向优化、舍入或整数证书的首创。[MetaOpt](https://www.usenix.org/conference/nsdi24/presentation/namyar-finding) · [Böhm 与 Simon](https://doi.org/10.1016/j.tcs.2022.10.004) · [鲁棒线性规划](https://www2.isye.gatech.edu/~nemirovs/stablpn.pdf)

## 检索范围

同时按题名、作者、问题别称、论文标识、数值、Lean 文件名，以及引用链查找。覆盖 arXiv 原文与版本、期刊原文、OpenAlex、Semantic Scholar、GitHub 仓库及代码、Issues 和 PR、Formal Conjectures、Palomar 登记、Zenodo 与 GitLab 项目索引。附录 `prior-art/audit-prior.json` 、`prior-art/audit-final.json` 与 `prior-art/audit-release.json` 保存查询和响应摘要。中途一次 Semantic Scholar 返回 429，发布候选的最后一次复查恢复正常并返回两篇引文。GitHub 对特定广义短语的一次补充搜索返回 503；已用题名、论文编号和其他短语交叉核对。

其中 AFTD 的同题证书是通过 arXiv 编号反查 GitHub **代码内容** 找到的。Palomar 的相关命中是 Graham 的 List Scheduling / LPT 成果，其结论针对指定算法。精确分子无命中只用作补充。在这次可查的公开记录中，未检出同模型达到本仓库分数的在先下界。私人手稿、未收录或无法检索的文件均可能存在；公开发布的贡献表述限定为对已找到的 Janke 界给出严格数值改进。
