# 早安交付与验收总结报告（WAKEUP_REPORT）

> **课程**：大学物理 2（周三周五班）课外思考及知识拓展  
> **完成主体**：第 29 组（独立完成）｜ **作者**：肖弋洋（学号：`04242912`）｜ **指导教师**：黄志敏  
> **流水线状态**：Phase 0 – Phase 5 全程自主无人值守闭环完成，**Reviewer Gate 1 & Gate 2 均已 PASS**。

---

## 一、最终交付物路径清单与规模统计

| 交付类别 | 文件路径 | 规模 / 统计 |
| :--- | :--- | :--- |
| **最终核心论文 PDF** | [`output/矿井火灾标志气体光栅光谱识别与环境漂移仿真研究.pdf`](file:///c:/Users/10679/Desktop/Physics_homework/output/%E7%9F%BF%E4%BA%95%E7%81%AB%E7%81%BE%E6%A0%87%E5%BF%97%E6%B0%94%E4%BD%93%E5%85%89%E6%A0%85%E5%85%89%E8%B0%B1%E8%AF%86%E5%88%AB%E4%B8%8E%E7%8E%AF%E5%A2%83%E6%BC%82%E7%A7%BB%E4%BB%BF%E7%9C%9F%E7%A0%94%E7%A9%B6.pdf) | **7 页**（A4 双栏学术期刊排版，含 5 幅出版级插图、4 张定量数据表、15 篇参考文献、核心建模代码与工具附录） |
| **交互式离线仿真彩蛋** | [`output/grating_simulator.html`](file:///c:/Users/10679/Desktop/Physics_homework/output/grating_simulator.html) | 单文件 **83,686 bytes**，零外部依赖（可直接双击离线打开），支持实时调节 $G$、$N$、基底材料、$T$、$\text{RH}$、气体浓度及“物理补偿开关” |
| **论文排版源码与逐页渲染** | [`manuscript/paper.typ`](file:///c:/Users/10679/Desktop/Physics_homework/manuscript/paper.typ) 及 [`manuscript/pages/page_1.png`](file:///c:/Users/10679/Desktop/Physics_homework/manuscript/pages/page_1.png)–`page_7.png` | Typst 0.15.2 编译，7 页逐页 180 DPI PNG 视觉复核通过 |
| **四大仿真脚本与合并数据** | [`simulations/`](file:///c:/Users/10679/Desktop/Physics_homework/simulations/)（`physics_core.py`, `sim1`–`sim4`, `merge_results.py`）与 [`workspace/sim_results.json`](file:///c:/Users/10679/Desktop/Physics_homework/workspace/sim_results.json) | 4 个独立可复现 Python 脚本 + 汇总 JSON（233,961 bytes） |
| **出版级矢量与位图** | [`workspace/figures/`](file:///c:/Users/10679/Desktop/Physics_homework/workspace/figures/)（`fig1`–`fig5`） | 共 **5 组 15 个文件**（每图均含 300 DPI `.png`、矢量 `.pdf` 与 `.svg`） |
| **文献知识库与审稿日志** | [`workspace/literature_notes.md`](file:///c:/Users/10679/Desktop/Physics_homework/workspace/literature_notes.md)、[`workspace/config.json`](file:///c:/Users/10679/Desktop/Physics_homework/workspace/config.json)、[`workspace/review_logs/`](file:///c:/Users/10679/Desktop/Physics_homework/workspace/review_logs/) | 5 篇单篇精读笔记 + 合并知识库 + Gate 1 & Gate 2 验收报告 |

---

## 二、锁定的核心物理波段与引用的矿大真实文献

- **锁定基准工作波段**：**1550–1680 nm（中心波长 1615 nm，对应 5952.38–6451.61 cm⁻¹）**。
  - 同步覆盖煤自燃标志气体 **CO**（$3\leftarrow 0$ 泛频主峰 `1568.037 nm`，HITRAN2020 逐线计算）与 **$\text{C}_2\text{H}_4$**（$\nu_5+\nu_9$ Q 支 `1625.000 nm`），以及高浓度干扰背景 **$\text{CH}_4$**（`1650.958 nm` / `1653.729 nm`）与 **$\text{H}_2\text{O}$**（`1566.092 nm` / `1675.494 nm` 等）；
  - 严格处于 Ciddor (1996) 湿空气折射率有效波段（230–1690 nm）、标准 512 元 InGaAs 线阵截止波长（1700 nm）及低损耗石英光纤窗口（0.8–1.7 μm）内。
- **引用的中国矿业大学（含矿大北京）及国内核心真实文献**（均经原文 PDF 提取或调研报告核实）：
  1. 李辉, 郝建军, 何秋生. 光纤传感技术在矿井安全监测中的应用[J]. 煤矿安全, 2006(4): 37-40.（中国矿业大学（北京）信息工程研究所）
  2. 邢晓鹏. 基于光纤光栅钻孔应力计的巷道围岩采动应力监测系统开发与应用[D]. 徐州: 中国矿业大学, 2017.（导师：方新秋教授）
  3. 梁敏富. 煤矿开采多参量光纤光栅智能感知理论及关键技术[D]. 徐州: 中国矿业大学, 2019.（导师：方新秋教授）
  4. 田富超. 煤矿采空区火灾气体红外光谱在线分析技术[D]. 徐州: 中国矿业大学, 2019.
  5. 梁运涛, 王连聪, 罗海珠, 等. 煤矿煤自燃火灾监测预警技术及发展趋势[J]. 煤炭学报, 2021, 46(6).
  6. 梁运涛, 田富超, 董浩喆, 等. 一种矿用NDIR气体传感器及浓度定量分析温度补偿方法: CN202110314407.1[P]. 2021；及中国矿业大学专利 `CN103698294B`、`CN112362161A` 等。
  7. 袁宏永, 国伟华, 郑晓亮, 等. 矿用激光甲烷传感芯片与器件研发及应用[J]. 智能矿山, 2026(5): 44-48.（清华大学等团队 1653.7 nm 非制冷自锁波激光甲烷器件对照）

---

## 三、四大物理仿真核心结论摘要

1. **Sim 1（光栅衍射定位与级次重叠）**：经典正入射（$\theta_i=0^\circ$）在 $\lambda_c = d_0 = 1666.67\text{ nm}$ 处发生掠射倏逝截止，导致 $1675.494\text{ nm}$ 水汽线完全截止且像面展宽溢出探测器；采用交叉型 Czerny-Turner 斜入射（$\theta_i=15^\circ, G=600\text{ l/mm}, f=100\text{ mm}$）后，1550–1680 nm 稳定衍射至 $\theta_1 \in [42.16^\circ, 48.52^\circ]$，成像跨度 **11.114 mm**（占 512 元 InGaAs 阵列的 **86.83%**，中心采样 **0.293 nm/px**）。一级自由光谱范围 $\text{FSR}=1550\text{ nm}$，短波 $775\text{–}840\text{ nm}$ 二级衍射与本波段同角混叠，需前置 $\text{LP}\ge 1100\text{ nm}$ 长通滤光片消除。
2. **Sim 2（分辨本领与微型化设计边界）**：在 5000 ppm $\text{CH}_4$ 与高湿 $\text{H}_2\text{O}$ 背景下，低刻线数光栅（$N=1200, W=2.0\text{ mm}$）使 CO 转动线与邻近水汽峰完全混叠（$\text{VPR}=0.995$）、$\text{C}_2\text{H}_4$ 信扰比降至 **8.48%**。定量反演表明：满足 CO/$\text{CH}_4$ 精细峰瑞利判据（$\text{VPR}\le 0.81$）的最小刻线数为 **$N_{\min,\text{Rayleigh}}=2768$**（$W_{\min}=4.61\text{ mm}$）；保证 15 ppm $\text{C}_2\text{H}_4$ Q 支信扰比 $\ge 20\%$ 需 **$N_{\min,\text{C}_2\text{H}_4}=5945$**（$W_{\min}=9.91\text{ mm}$）；受 25 μm 狭缝与像元极限（$\sim 0.30\text{ nm}$）约束，工程优选基线为 $N=15{,}000$（$W=25.0\text{ mm}$）。
3. **Sim 3（高温高湿耦合漂移与基底选型）**：在 $55^\circ\text{C}/90\%\text{ RH}$ 极端火区工况下，Ciddor 湿空气折射率下降诱发 **$-0.0534\text{ nm}$** 蓝移；Al 6061-T6（$+1.281\text{ nm} / +4.36\text{ px}$）与 N-BK7（$+0.348\text{ nm} / +1.19\text{ px}$）受基底热膨胀主导呈红移，固定通道读取使 24 ppm CO 漏报误差超 **90%**、并因 $\text{CH}_4$ 串扰产生上百 ppm 误报；而熔融石英（$-0.024\text{ nm} / -0.08\text{ px}$）与 ZERODUR（$-0.051\text{ nm}$）发生**物理机理反转**（空气折射率主导，甚至熔融石英略微抵消约 45% 空气蓝移）。
4. **Sim 4（物理驱动闭环补偿与智能解混）**：在 120 组井下随机温湿度及强干扰测试集（25 帧平均 $\sigma_A = 3.0\times 10^{-6}\text{ AU}$）上，物理先验 $T\text{–RH}$ 波长重标定 + 约束非负最小二乘（NNLS）将 CO 反演 RMSE 从 $263.93\text{ ppm}$ 降至 **$1.372\text{ ppm}$（降幅 99.48%）**，误报率由 $72.2\%$ 降至 **$0.0\%$**；将 $\text{C}_2\text{H}_4$ RMSE 从 $82.08\text{ ppm}$ 降至 **$0.0132\text{ ppm}$（降幅 99.98%）**，报警准确率达 **100.0%**。消融实验证实：若跳过物理波长重标定直接运行 NNLS，精度反而溃败（CO RMSE $36.26\text{ ppm}$、$\text{C}_2\text{H}_4$ RMSE $262.55\text{ ppm}$），证明了“基础物理建模约束智能算法”的必要性。

---

## 四、审稿人拦截与自主修复记录

1. **Sim 3 图表（`fig3` & `fig4`）**：总控与自检拦截到 Matplotlib 中 `Microsoft YaHei` 字体无法渲染 Unicode 下标 `₂`/`₄`/`⁻³`（显示为方框 `□`）以及 `fig4(a)` 局部放大插框遮挡图例的问题；已全部替换为 Matplotlib 数学排版（`$\mathrm{H_2O}$`、`$\mathrm{C_2H_4}$`、`$\times 10^{-3}$`）并重排插框坐标，彻底消除方框与遮挡。
2. **Sim 2 图表（`fig2`）**：自检拦截到 `(C)` 子图插框与图例微重叠、`(B)` 子图 `1564.4 nm` 标签贴近曲线及 `(D)` 子图参考线穿过注释的问题；已重定位插框至左侧空白区 `[0.06, 0.31, 0.43, 0.40]` 并微调标注坐标后通过 Gate 1 验收。
3. **论文初稿（Gate 2 门禁拦截 1 处阻塞项 + 2 处排版瑕疵）**：Gate 2 审稿人逐页审查第 1–7 页 PNG 与全文文本时，拦截到 `manuscript/paper.typ` 第 158 行存在 1 处禁用套话“值得注意的是”，以及两处下标空格瑕疵（`p_("pi x")` 与 `Delta lambda_("dif f")`）。已全部修正并重编译，7 页终稿复核 **PASS**（4 类禁用套话 0 命中）。

---

## 五、需人工复核的细微事项（非阻塞）

1. **交互式网页视觉确认**：[`output/grating_simulator.html`](file:///c:/Users/10679/Desktop/Physics_homework/output/grating_simulator.html) 已通过 Node.js 语法与离线基准数值校验（0 报错、0 外链），建议您醒来后直接双击在浏览器中交互体验一次，确认在不同屏幕分辨率下的视觉观感。
2. **$\text{C}_2\text{H}_4$ 近红外截面说明**：由于标准 HITRAN2020/2024 逐线库未收录 $>3242\text{ cm}^{-1}$ 的乙烯跃迁谱线，仿真中采用基于高分辨文献结构的 $1625\text{ nm}$（$\nu_5+\nu_9$）P/Q/R 支参数化截面包络（已在论文第 3.1 节与 `config.json` 中如实声明，未做任何隐瞒）。
3. **非阻塞微瑕**：Gate 1 报告指出 `fig2` 子图 `(B)` 中 `CO 1566.64 nm (VPR=0.46 @N=4500)` 右括号边缘轻微擦及蓝色曲线（不影响可读性），若后续需向期刊投稿可微调该文字坐标。
