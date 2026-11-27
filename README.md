<div align="center">

# 矿井火灾标志气体光栅光谱识别与环境漂移仿真研究

**Grating Spectral Identification and Environmental Drift Simulation of Coal Mine Fire Indicator Gases**

[![Course](https://img.shields.io/badge/课程-大学物理2（周三周五班）-0072B2.svg)]()
[![Team](https://img.shields.io/badge/完成主体-第29组（独立完成）-009E73.svg)]()
[![Band](https://img.shields.io/badge/工作波段-1550–1680%20nm%20(NIR)-D55E00.svg)]()
[![Typst](https://img.shields.io/badge/排版引擎-Typst%200.15.2%20(7%20Pages)-332288.svg)]()
[![Offline%20Sim](https://img.shields.io/badge/交互仿真-零依赖离线%20HTML5-CC79A7.svg)]()

**作者**：肖弋洋（学号：`04242912`）｜ **指导教师**：黄志敏  
中国矿业大学 · 大学物理 2 课外思考及知识拓展

</div>

---

## 项目简介

针对煤矿井下煤自燃早期标志气体（$\text{CO}$、$\text{C}_2\text{H}_4$）在强背景甲烷（$\text{CH}_4$）与高温高湿水汽（$\text{H}_2\text{O}$）干扰下的光谱识别难题，本项目从基础光学物理出发，构建了一套**“衍射定位—分辨极限—环境漂移—物理驱动智能补偿”**全链路数值仿真与论文交付体系：

- **统一工作波段**：锁定近红外短波区 **1550–1680 nm**（中心 1615 nm），同步覆盖 $\text{CO}$ $3\leftarrow 0$ 泛频峰（1568.037 nm）、$\text{C}_2\text{H}_4$ $\nu_5+\nu_9$ Q 支（1625.000 nm）及 $\text{CH}_4$ $2\nu_3$ 主带（1650.958 / 1653.729 nm），严格落在 Ciddor (1996) 湿空气折射率方程有效波段（230–1690 nm）、标准 InGaAs 线阵响应区（$<1700\text{ nm}$）及低损耗石英光纤窗口内。
- **真实光谱物理底座**：基于 **HITRAN2020/2024** 逐线参数（`HAPI v1.3.0` 实地拉取 $\text{CO}$ 190 条、$\text{CH}_4$ 12,629 条、$\text{H}_2\text{O}$ 3,548 条谱线）与 **Ciddor (1996)** 湿空气折射率模型，耦合光栅多缝衍射仪器函数与基底热膨胀方程完成定量仿真。

---

## 核心交付物

| 交付物 | 说明 | 路径 |
| :--- | :--- | :--- |
| **学术论文终稿 (PDF)** | 7 页 A4 双栏学术期刊排版，含 5 组出版级图表、4 张定量数据表及 15 篇 GB/T 7714 核实文献 | [`output/矿井火灾标志气体光栅光谱识别与环境漂移仿真研究.pdf`](output/矿井火灾标志气体光栅光谱识别与环境漂移仿真研究.pdf) |
| **离线交互式仿真平台** | 零外部依赖单文件 HTML5 仪表盘（可双击直接运行），实时调节 $G$、$N$、基底、$T$、$\text{RH}$、气体浓度与补偿开关 | [`output/grating_simulator.html`](output/grating_simulator.html) |
| **四大物理仿真脚本** | 衍射定位、分辨本领、环境漂移、物理驱动 NNLS 解混四套独立可复现 Python 代码 | [`simulations/`](simulations/) |
| **早安验收总结报告** | 全流程参数锁定、矿大文献清单、仿真关键结论与审稿门禁拦截修复记录 | [`WAKEUP_REPORT.md`](WAKEUP_REPORT.md) |

---

## 四大物理仿真核心结论

| 仿真模块 | 核心物理模型 | 关键定量结论 | 代表图表 |
| :--- | :--- | :--- | :--- |
| **Sim 1：衍射定位与级次重叠** | 对比正入射与斜入射（$\theta_i=15^\circ$）交叉型 Czerny-Turner 光路（$G=600\text{ l/mm}, f=100\text{ mm}$） | 正入射在 $1666.67\text{ nm}$ 发生倏逝截止；斜入射使 $1550\text{–}1680\text{ nm}$ 成像跨度达 **11.114 mm**（512 元 InGaAs 利用率 **86.83%**，中心采样 **0.293 nm/px**）；$\text{FSR}=1550\text{ nm}$，需 $\text{LP}\ge 1100\text{ nm}$ 滤光片阻断 $775\text{–}840\text{ nm}$ 二级重叠 | `fig1_diffraction_layout` |
| **Sim 2：分辨本领与微型化极限** | 多缝夫琅禾费衍射 + 狭缝/像元卷积，瑞利判据与峰谷比（VPR）定量反演 | 满足 $\text{CO}/\text{CH}_4$ 瑞利判据需 **$N_{\min}=2768$**（$W_{\min}=4.61\text{ mm}$）；保证 15 ppm $\text{C}_2\text{H}_4$ 信扰比 $\ge 20\%$ 需 **$N_{\min}=5945$**（$W_{\min}=9.91\text{ mm}$）；$25\ \mu\text{m}$ 狭缝下仪器分辨率下限约 **0.30 nm** | `fig2_resolution_limit` |
| **Sim 3：高温高湿耦合漂移** | 耦合基底热膨胀 $d(T)=d_0[1+\alpha_g(T-T_0)]$ 与 Ciddor 湿空气折射率 $n_{\text{air}}(T,\text{RH})$ | $55^\circ\text{C}/90\%\text{ RH}$ 下空气折射率致蓝移 **-0.0534 nm**；Al 6061-T6（**+1.281 nm / +4.36 px**）与 N-BK7（**+0.348 nm / +1.19 px**）致 CO 漏报 $>90\%$；熔融石英（**-0.024 nm**）发生机理反转并部分抵消空气蓝移 | `fig3_env_drift_heatmap`<br>`fig4_substrate_comparison` |
| **Sim 4：物理驱动智能补偿** | 闭环 $T\text{–RH}$ 物理重标定 + 约束非负最小二乘（NNLS）多组分光谱解混（$n=120$ 测试集） | CO RMSE 从 $263.93\text{ ppm}$ 降至 **1.372 ppm（-99.48%）**，误报率降至 **0.0%**；$\text{C}_2\text{H}_4$ RMSE 从 $82.08\text{ ppm}$ 降至 **0.0132 ppm（-99.98%）**，报警准确率 **100.0%**；跳过物理标定的纯 NNLS 消融实验完全失效 | `fig5_smart_compensation` |

---

## 目录结构

```text
.
├── PROJECT_SPEC.md                     # 多 Agent 协作流水线与文件契约规范
├── WAKEUP_REPORT.md                    # 交付验收总结报告
├── reference/                          # 原始调研报告与 4 篇参考文献 PDF
├── simulations/                        # 物理核心库与 4 大独立仿真脚本
│   ├── physics_core.py                 # Ciddor (1996) 湿空气折射率、HITRAN 截面与公共绘图配置
│   ├── sim1_diffraction.py             # 光栅方程、色散与级次重叠仿真
│   ├── sim2_resolution.py              # 多缝衍射分辨率与微型化边界仿真
│   ├── sim3_env_drift.py               # 温湿度耦合漂移与基底选型仿真
│   ├── sim4_smart_compensation.py      # 物理驱动闭环补偿与 NNLS 解混仿真
│   └── merge_results.py                # 汇总生成 workspace/sim_results.json
├── workspace/                          # 文献蒸馏笔记、锁定配置、仿真结果与出版级图表
│   ├── config.json                     # 全文锁定的唯一物理与仿真基准参数
│   ├── literature_notes.md             # 合并清洗后的文献知识库
│   ├── sim_results.json                # 4 大仿真汇总精确数值结果
│   ├── figures/                        # fig1–fig5（含 .png 300 DPI / .pdf / .svg）
│   └── review_logs/                    # 独立审稿人 Gate 1 & Gate 2 验收报告
├── manuscript/                         # Typst 论文源码 (paper.typ) 与逐页渲染预览图
└── output/
    ├── 矿井火灾标志气体光栅光谱识别与环境漂移仿真研究.pdf   # 最终学术论文 PDF
    └── grating_simulator.html          # 零外部依赖离线交互仿真平台
```

---

## 本地复现与运行

### 1. 直接体验交互仿真平台（无需任何环境）
用任意现代浏览器直接双击打开 [`output/grating_simulator.html`](output/grating_simulator.html) 即可离线运行。

### 2. 复现物理仿真与论文编译
建议使用 Python 3.12（配合 `uv` 或 `pip`）：

```bash
# 1. 创建虚拟环境并安装依赖
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe numpy scipy matplotlib pymupdf pillow hitran-api typst

# 2. 依次运行 4 大仿真并汇总结果
.venv/Scripts/python.exe simulations/sim1_diffraction.py
.venv/Scripts/python.exe simulations/sim2_resolution.py
.venv/Scripts/python.exe simulations/sim3_env_drift.py
.venv/Scripts/python.exe simulations/sim4_smart_compensation.py
.venv/Scripts/python.exe simulations/merge_results.py

# 3. 编译 Typst 论文
.venv/Scripts/python.exe -c "import typst; typst.compile('manuscript/paper.typ', root='.', output='output/矿井火灾标志气体光栅光谱识别与环境漂移仿真研究.pdf')"
```
