# 矿井火灾标志气体光栅光谱识别与环境漂移仿真：合并文献与标准知识库

> 本文档由总控 Agent（Orchestrator）汇总 `workspace/notes/` 下 5 份独立文献蒸馏笔记及 HITRAN/材料物性核验结果而成，作为全项目唯一可信文献与物理参数知识库（`workspace/config.json` 与论文参考文献均严格据此生成，严禁任何文献幻觉或虚构数据）。

---

## 一、核心文献元数据汇总（GB/T 7714 核实清单）

### 1. 中国矿业大学及相关国内矿山光学/光谱传感核心文献（直接读取 PDF 核实）
1. **李辉, 郝建军, 何秋生. 光纤传感技术在矿井安全监测中的应用[J]. 煤矿安全, 2006(4): 37-40. DOI: 10.13347/j.cnki.mkaq.2006.04.012.**
   - **单位与团队**：北京人民警察学院公安科技教研部；**中国矿业大学（北京）信息工程研究所**（李辉为矿大在读博士）。
   - **核心技术与参数**：综述光谱吸收型光纤气体传感器（Beer–Lambert 定律 $I=I_0 e^{-\alpha L C}$、反射式气室、石英光纤低损耗传输窗口 $0.8\text{–}1.7\ \mu\text{m}$ 与气体中红外基频吸收 $4\text{–}10\ \mu\text{m}$ 的波段失配问题）、双光路差分 Mie 散射煤尘传感器，以及 FBG 应变传感（$P=0.22$，$\Delta\lambda_B/\lambda_B=0.78\varepsilon$，$1550\text{ nm}$ 灵敏度 $1.2\text{ pm}/\mu\varepsilon$）与 OTDR（最大测距 $200\text{ km}$）。
   - **贡献与局限**：明确指出甲烷爆炸危险范围 $4.9\%\text{–}15\%$，且石英光纤窗口迫使矿用光谱气体传感依赖近红外泛频吸收（需长光程与抗尘染差分光路）；未涉及 CO/C₂H₄ 与色散型光栅光谱仪设计。
2. **邢晓鹏. 基于光纤光栅钻孔应力计的巷道围岩采动应力监测系统开发与应用[D]. 徐州: 中国矿业大学, 2017.**
   - **单位与团队**：**中国矿业大学矿业工程学院**（导师：方新秋教授）。
   - **核心技术与参数**：围绕 $1510\text{–}1590\text{ nm}$ / $1520\text{–}1580\text{ nm}$ 近红外 FBG 开展井下无源本安采动应力监测（沙曲矿高瓦斯突出煤层现场应用），研制膜片+连接杆式 FBG 压力计（灵敏度 $27.4\text{–}27.6\text{ pm/MPa}$），内置双光栅（短波长测压光栅 + 长波长温补光栅）消除温度漂移交叉干扰；采用 Sm125（$1\text{ pm}$ 分辨率）与 FBGI-001 解调仪。
   - **贡献与局限**：验证了 $1550\text{ nm}$ 附近无源全光监测在高瓦斯矿井中的本安防爆可靠性与参考光栅温补思想；未开展气体吸收光谱检测。
3. **梁敏富. 煤矿开采多参量光纤光栅智能感知理论及关键技术[D]. 徐州: 中国矿业大学, 2019.**
   - **单位与团队**：**中国矿业大学矿业工程学院**（导师：方新秋教授；依托煤炭资源与安全开采国家重点实验室）。
   - **核心技术与参数**：系统构建 $1510\text{–}1590\text{ nm}$ 矿井多参量 FBG 感知体系（栅长 $10\text{ mm}$、反射率 $\ge 90\%$、$3\text{ dB}$ 带宽 $\le 0.3\text{ nm}$、理论温敏 $11.701\text{ pm}/^\circ\text{C}$、应变敏 $1.209\text{ pm}/\mu\varepsilon$）；采用参考光栅温补与双光栅差动自补偿（$5\text{–}70^\circ\text{C}$ 温漂差仅占满量程 $0.93\%$）；提出 WDM+SDM 混合复用、改进串并联容错拓扑及矿井智能监测软件，并在阳煤一矿、沙曲矿、隆德矿工业化应用。
   - **贡献与局限**：建立了矿用光栅传感与智能预警的工程范式，并指出当前在海量监测数据向智能学习与多传感器融合算法深化方面的需求；正文未涉及气体吸收光谱。
4. **袁宏永, 国伟华, 郑晓亮, 等. 矿用激光甲烷传感芯片与器件研发及应用[J]. 智能矿山, 2026(5): 44-48.**
   - **单位与团队**：清华大学安全科学学院、华中科技大学、安徽理工大学、中国石油大学（北京）、清华大学合肥公共安全研究院（不含矿大）。
   - **核心技术与参数**：针对 $\text{CH}_4$ 在 **$1653\text{ nm}$**（锁定波长 $1653.7\pm 0.02\text{ nm}$）的近红外吸收特征，提出基于有源光栅激发的两段式 DFB 激光芯片（波长一致性 $\pm 0.5\text{ nm}$、$\text{SMSR}>45\text{ dB}$、良品率 $90\%$）及“主动偏置（$1649\text{ nm}$）+ $60\text{–}70^\circ\text{C}$ 单向加热非制冷控温 + 管壳内密封高纯甲烷标准气体实时自锁波（精度 $<10\text{ pm}$）”技术，累计稳定运行近 $80{,}000\text{ h}$、预警险情 $800$ 余起、零伤亡。
   - **贡献与局限**：为矿用近红外光谱仪器在 $-20\text{–}+60^\circ\text{C}$ 严苛环境下的物理先验自锁波提供了范例；但单波长 DFB 仅测单一 $\text{CH}_4$ 组分，无法同步覆盖煤自燃标志气体 CO 与 $\text{C}_2\text{H}_4$。

### 2. Deep Research 报告核实的国内矿大及煤炭光谱研究文献/专利/法规（经调研报告引证）
5. **田富超. 煤矿采空区火灾气体红外光谱在线分析技术[D]. 徐州: 中国矿业大学, 2019.**（FTIR 在线分析采空区多组分火灾气体）。
6. **梁运涛, 王连聪, 罗海珠, 等. 煤矿煤自燃火灾监测预警技术及发展趋势[J]. 煤炭学报, 2021, 46(6)**（综述煤矿自燃标志气体色谱束管系统 ZS32F/JSG8 地面检测下限 $0.5\text{ ppm}$，及光干涉甲烷仪等井下光学检测技术）。
7. **梁运涛, 田富超, 董浩喆, 等. 一种矿用NDIR气体传感器及浓度定量分析温度补偿方法: CN202110314407.1[P]. 2021.**（双通道红外吸收与温度漂移补偿）。
8. **中国矿业大学相关光学气体检测专利与期刊成果**（调研报告引证）：包括太赫兹时域光谱与光栅光谱仪消高级衍射专利（`CN103698294B`, `CN112362161A`），以及中国矿业大学团队 2023–2024 年发表的超连续光源多通池光谱检测（$1.43\text{–}1.45\ \mu\text{m}$）与光频梳 FTIR（$3.5\ \mu\text{m}$）研究。
9. **应急管理部. 煤矿安全规程（2025年修订，应急管理部令第17号，2026年2月1日施行）[S]. 2025.** 及 **AQ 2031-2011**：规定井下 CO 最高允许浓度/报警限值 **$\le 24\text{ ppm}$**；第 278 条规定封闭火区必须检测 $\text{CH}_4$、$\text{O}_2$、$\text{CO}$、$\text{CO}_2$、$\text{C}_2\text{H}_4$ 及 $\text{C}_2\text{H}_2$。

### 3. 基础光谱数据库、空气折射率与光机物理标准文献
10. **Gordon I E, Rothman L S, Hargreaves R J, et al. The HITRAN2020 molecular spectroscopic database[J]. Journal of Quantitative Spectroscopy and Radiative Transfer, 2022, 277: 107949.**（本文已通过 `HAPI v1.3.0` 实地拉取 $5952\text{–}6452\text{ cm}^{-1}$ 区间 CO 190 条、$\text{CH}_4$ 12,629 条、$\text{H}_2\text{O}$ 3,548 条逐线参数）。
11. **Kochanov R V, Gordon I E, Rothman L S, et al. HITRAN Application Programming Interface (HAPI): A comprehensive approach to working with spectroscopic data[J]. Journal of Quantitative Spectroscopy and Radiative Transfer, 2016, 177: 15-30.**
12. **Ciddor P E. Refractive index of air: new equations for the visible and near infrared[J]. Applied Optics, 1996, 35(9): 1566-1573.**（有效波段 $0.23\text{–}1.69\ \mu\text{m}$、温度 $-40\text{–}+100^\circ\text{C}$、气压 $80\text{–}120\text{ kPa}$）。
13. **Ben Fathallah O, Béguier S, Rey M M, et al. The ethylene absorption spectrum between 6075 and 8050 cm⁻¹: Empirical line list and rovibrational assignments[J]. Journal of Quantitative Spectroscopy and Radiative Transfer / HAL (hal-04771946), 2024.**（阐明 $\text{C}_2\text{H}_4$ $\nu_5+\nu_9$ 组合带位于 $1625\text{ nm}$ / $6150\text{ cm}^{-1}$ 附近，P/Q/R 支密集混叠且未纳入标准 HITRAN 逐线库）。
14. **SCHOTT AG. ZERODUR® Zero Expansion Glass Ceramic Technical Data Sheet[Z]. 2013; Corning Inc. HPFS® 7980 Fused Silica Datasheet[Z]; ASM Handbook / MatWeb Al 6061-T6[Z]; Yoder P R. Fundamentals of Optomechanics[M].**
15. **Ocean Insight. NIRQuest512 OEM Data Sheet[Z]; Avantes. AvaSpec-NIR512-1.7-EVO Manual[Z].**

---

## 二、研究缺口与本文切入点

综合上述文献可见：
1. **国内矿山光栅传感的重心分化**：中国矿业大学（方新秋、梁敏富、邢晓鹏、李辉等）已将 $1510\text{–}1590\text{ nm}$ 光纤光栅（FBG）无源监测体系成功推向高瓦斯矿井应力/姿态感知，清华大学团队（袁宏永等）则实现了 $1653\text{ nm}$ 单波长有源光栅 DFB 激光 $\text{CH}_4$ 芯片产业化；但**面向煤自燃早期 CO 与 $\text{C}_2\text{H}_4$ 多组分协同识别的微型色散光栅光谱仪（Czerny-Turner + InGaAs 线阵）**尚未在井下实现高分辨、抗漂移工程闭环。
2. **三大基础物理瓶颈**：（1）近红外级次重叠与自由光谱范围（FSR）限制；（2）便携微型化（有限光栅宽度 $W$ 与总刻线数 $N$）引发的瑞利分辨极限与微弱 ppm 信号混叠；（3）井下 $20\text{–}50^\circ\text{C}$、$40\%\text{–}95\%\text{ RH}$ 高温高湿引起的基底热膨胀、Ciddor 湿空气折射率漂移与水汽/甲烷强背景交叉干扰。

---

## 三、全文锁定物理参数摘要（对应 `workspace/config.json`）

- **工作波段**：$\lambda \in [1550, 1680]\text{ nm}$（中心 $1615\text{ nm}$，完全覆盖 CO $1568.04\text{ nm}$、$\text{C}_2\text{H}_4$ $1625.0\text{ nm}$、$\text{CH}_4$ $1650.96\text{ / }1653.73\text{ nm}$ 与 $\text{H}_2\text{O}$ 翼部/离散线，且严格在 Ciddor 有效波段 $230\text{–}1690\text{ nm}$ 与标准 InGaAs 响应区 $<1700\text{ nm}$ 内）。
- **基准光学系统（对标商用 NIRQuest / 交叉型 Czerny-Turner）**：$G = 600\text{ lines/mm}$（$d_0 = 1.6667\ \mu\text{m}$），基准光栅宽 $W_0 = 25.0\text{ mm}$（$N_0 = 15{,}000$），衍射级次 $m = +1$，入射角 $\theta_i = 15.0^\circ$，聚焦镜焦距 $f = 100.0\text{ mm}$（$f/4$），$512$ 像元 InGaAs 线阵（像元间距 $p_{\text{pix}} = 25\ \mu\text{m}$，感光总长 $12.80\text{ mm}$），入射狭缝 $w_{\text{slit}} = 25\ \mu\text{m}$。
- **基底材料对比**：铝合金 Al 6061-T6（$\alpha_g = 23.6\times 10^{-6}\text{ K}^{-1}$）、硼硅玻璃 N-BK7（$\alpha_g = 7.1\times 10^{-6}\text{ K}^{-1}$）、熔融石英 Corning 7980（$\alpha_g = 0.52\times 10^{-6}\text{ K}^{-1}$），并附 SCHOTT ZERODUR Class 1（$+0.050\times 10^{-6}\text{ K}^{-1}$）作超低膨胀工程对照参考。
- **井下仿真环境包络**：参考态 $T_0 = 20^\circ\text{C}$、$\text{RH}_0 = 40\%$、$P_0 = 101.325\text{ kPa}$、$x_c = 450\text{ ppm}$ $\text{CO}_2$；工况扫描 $T \in [20, 60]^\circ\text{C}$（核心矿井包络 $20\text{–}50^\circ\text{C}$，延伸至火区近端 $60^\circ\text{C}$）、$\text{RH} \in [40\%, 95\%]$。
