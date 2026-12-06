// 矿井火灾标志气体光栅光谱识别与环境漂移仿真研究 — 学术论文手稿
#set page(
  paper: "a4",
  margin: (top: 18mm, bottom: 18mm, left: 15.5mm, right: 15.5mm),
  header: context {
    if counter(page).get().first() > 1 [
      #set text(font: ("Times New Roman", "SimSun"), size: 8pt, fill: luma(90))
      #grid(
        columns: (1fr, auto),
        [大学物理2（周三周五班）课外思考及知识拓展 · 矿井火灾标志气体光栅光谱识别],
        [第29组（独立完成） 肖弋洋（04242912）],
      )
      #v(-4pt)
      #line(length: 100%, stroke: 0.4pt + luma(150))
    ]
  },
  footer: context {
    set text(font: ("Times New Roman", "SimSun"), size: 8.5pt, fill: luma(80))
    align(center)[第 #counter(page).display() 页 / 共 #counter(page).final().first() 页]
  },
)

#set text(
  font: ("Times New Roman", "SimSun"),
  size: 9.2pt,
  lang: "zh",
  region: "cn",
  cjk-latin-spacing: auto,
)

#set par(
  justify: true,
  leading: 0.58em,
  first-line-indent: (amount: 2em, all: true),
  spacing: 0.50em,
)

#set heading(numbering: "1.1")
#set math.equation(numbering: "(1)")
#show heading.where(level: 1): it => {
  v(0.55em)
  set text(font: ("Times New Roman", "SimHei"), size: 10.5pt, weight: "bold")
  set par(first-line-indent: 0pt)
  block(above: 0.2em, below: 0.35em)[#it]
}
#show heading.where(level: 2): it => {
  v(0.35em)
  set text(font: ("Times New Roman", "SimHei"), size: 9.5pt, weight: "bold")
  set par(first-line-indent: 0pt)
  block(above: 0.15em, below: 0.25em)[#it]
}

#show figure.caption: it => {
  set text(font: ("Times New Roman", "KaiTi"), size: 8.2pt)
  set par(first-line-indent: 0pt, leading: 0.5em)
  it
}

#show table: set text(font: ("Times New Roman", "SimSun"), size: 7.8pt)

// 全宽标题与中英文摘要区
#align(center)[
  #text(font: ("Times New Roman", "SimHei"), size: 15.5pt, weight: "bold")[
    矿井火灾标志气体光栅光谱识别与环境漂移仿真研究
  ]
  #v(0.35em)
  #text(font: ("Times New Roman", "SimSun"), size: 9.5pt)[
    肖弋洋#super[1] \
    #text(size: 8.5pt, fill: luma(60))[
      （1. 课程：大学物理2（周三周五班）课外思考及知识拓展；学号：04242912；组别：第29组（独立完成）；指导教师：黄志敏）
    ]
  ]
]

#v(0.3em)
#line(length: 100%, stroke: 0.8pt + black)
#v(0.2em)

#block(inset: (x: 4pt, y: 2pt))[
  #set par(first-line-indent: 0pt, leading: 0.55em)
  #text(font: ("Times New Roman", "SimHei"), size: 8.8pt, weight: "bold")[摘 要：]
  #text(font: ("Times New Roman", "KaiTi"), size: 8.8pt)[
    针对煤矿采空区及密闭火区早期煤自燃标志气体（#text(font: "Times New Roman")[CO] 报警限值 #text(font: "Times New Roman")[24 ppm]、#text(font: "Times New Roman")[C#sub[2]H#sub[4]] 预警参考限值 #text(font: "Times New Roman")[10 ppm]）在高浓度瓦斯（#text(font: "Times New Roman")[CH#sub[4] \~5000 ppm]）与高温高湿（#text(font: "Times New Roman")[20–60 °C, 40%–95% RH]）背景下难以同步精确识别的工程难题，本文基于交叉型 Czerny-Turner 微型光栅光谱仪的物理模型和 HITRAN2020 逐线光谱参数，在#text(font: "Times New Roman")[1550–1680 nm]近红外短波窗口开展了光栅衍射定位、分辨本领极限、热-湿耦合漂移及物理闭环解混仿真。研究发现：使用#text(font: "Times New Roman")[600 lines/mm]光栅结合#text(font: "Times New Roman")[15°]斜入射的方式可以在#text(font: "Times New Roman")[1666.67 nm]位置避免正入射时出现的倏逝截止现象，实现 #text(font: "Times New Roman")[512] 元 InGaAs 线阵 #text(font: "Times New Roman")[86.83%] 利用率与 #text(font: "Times New Roman")[1550 nm] 自由光谱范围；受 #text(font: "Times New Roman")[25 μm] 狭缝/像元约 #text(font: "Times New Roman")[0.30 nm] 极限限制，满足瑞利判据与 #text(font: "Times New Roman")[C#sub[2]H#sub[4]] 有效信扰比（#text(font: "Times New Roman")[≥20%]）需有效刻线数分别达 #text(font: "Times New Roman")[2768] 与 #text(font: "Times New Roman")[5945]；在#text(font: "Times New Roman")[55 °C / 90% RH]这种严格的条件下，N-BK7材质的光学基底会因为热膨胀和湿空气中折射率的变化而产生#text(font: "Times New Roman")[+0.348 nm]（#text(font: "Times New Roman")[+1.19 px]）的正向漂移；而在熔融石英基底上，则会出现相反的现象，即符号反转为#text(font: "Times New Roman")[−0.024 nm]（部分抵消 #text(font: "Times New Roman")[\~45%] 空气折射率漂移）。进一步建立“环境传感驱动的波长重新校正加上非负最小二乘（NNLS）”的物理闭合解构模型，在#text(font: "Times New Roman")[120]组恶劣工况样本中使用反演方法后，#text(font: "Times New Roman")[CO] 与 #text(font: "Times New Roman")[C#sub[2]H#sub[4]]的均方根误差从原来的#text(font: "Times New Roman")[263.93 ppm] 和 #text(font: "Times New Roman")[82.08 ppm]降到了现在的#text(font: "Times New Roman")[1.37 ppm]（降幅 #text(font: "Times New Roman")[99.48%]）和 #text(font: "Times New Roman")[0.013 ppm]（降幅 #text(font: "Times New Roman")[99.98%]），验证了基础物理学原理在矿业智能化感知中的核心支持作用。
  ]
  #v(0.2em)
  #text(font: ("Times New Roman", "SimHei"), size: 8.8pt, weight: "bold")[关键词：]
  #text(font: ("Times New Roman", "SimSun"), size: 8.8pt)[
    矿井火灾；微型光栅光谱仪；分辨本领；Ciddor 湿空气折射率；热-湿耦合漂移；非负最小二乘解混
  ]
]

#v(0.25em)
#align(center)[
  #text(font: "Times New Roman", size: 11pt, weight: "bold")[
    Grating Spectroscopic Identification and Environmental Drift Simulation of Mine Fire Indicator Gases
  ]
  #v(0.15em)
  #text(font: "Times New Roman", size: 8.8pt, style: "italic")[
    XIAO Yiyang (Student ID: 04242912, Group 29, Advisor: HUANG Zhimin)
  ]
]
#block(inset: (x: 4pt, y: 2pt))[
  #set par(first-line-indent: 0pt, leading: 0.52em)
  #text(font: "Times New Roman", size: 8.5pt, weight: "bold")[Abstract: ]
  #text(font: "Times New Roman", size: 8.5pt)[
    Early warning of coal spontaneous combustion in underground mines requires simultaneous quantification of trace indicator gases (CO ≤ 24 ppm, C#sub[2]H#sub[4] \~ 10 ppm) amid strong CH#sub[4] (\~5000 ppm) and hot-humid (20–60 °C, 40%–95% RH) interferences. Based on a crossed Czerny-Turner micro-grating spectrometer model and HITRAN2020 line-by-line parameters in the 1550–1680 nm band, this study quantifies diffraction layout, resolving power limits, coupled thermo-hygric drift, and physics-informed spectral unmixing. Oblique incidence (15°) on a 600 lines/mm grating eliminates the normal-incidence evanescent cutoff at 1666.67 nm, achieving 86.83% utilization of a 512-pixel InGaAs array and a 1550 nm free spectral range. Limited by a \~0.30 nm slit/pixel ceiling, Rayleigh separation and a 20% C#sub[2]H#sub[4] signal-to-interference ratio require at least 2768 and 5945 grooves, respectively. At 55 °C / 90% RH, coupling of substrate thermal expansion and Ciddor moist-air refractive index shifts produces +0.348 nm (+1.19 px) drift on N-BK7, whereas fused silica reverses sign to −0.024 nm by offsetting \~45% of the air-index shift. Integrating physics-driven wavelength recalibration with non-negative least squares (NNLS) reduces CO and C#sub[2]H#sub[4] RMSE across 120 harsh test cases from 263.93 ppm and 82.08 ppm (fixed-peak readout) to 1.37 ppm (99.48% reduction) and 0.013 ppm (99.98% reduction), eliminating false alarms and achieving 100% C#sub[2]H#sub[4] and 95% CO alarm accuracy.
  ]
  #v(0.15em)
  #text(font: "Times New Roman", size: 8.5pt, weight: "bold")[Key words: ]
  #text(font: "Times New Roman", size: 8.5pt)[
    mine fire; micro-grating spectrometer; resolving power; Ciddor refractive index; coupled environmental drift; NNLS unmixing
  ]
]
#v(0.2em)
#line(length: 100%, stroke: 0.6pt + black)
#v(0.4em)

// 双栏正文开始
#columns(2, gutter: 1.6em)[

= 引言与矿用微型光栅光谱仪研究进展

煤炭自燃是矿井里一个很大的问题，在开采后的空区内或者封闭的火灾区域，初期低温氧化过程中会先后释放出一氧化碳（#text(font: "Times New Roman")[CO]）和乙烯（#text(font: "Times New Roman")[C#sub[2]H#sub[4]]）这类指示气体#super[[1]]。按照最新的《煤矿安全规程》(2025年版)和AQ 2031-2011标准,#super[[3]] 井下的最高允许浓度是#text(font: "Times New Roman")[CO]#text(font: "Times New Roman")[24 ppm]，第278条明确规定，封闭火区后必须检测#text(font: "Times New Roman")[CH#sub[4]]、#text(font: "Times New Roman")[O#sub[2]]、#text(font: "Times New Roman")[CO]、#text(font: "Times New Roman")[CO#sub[2]]、#text(font: "Times New Roman")[C#sub[2]H#sub[4]] 与 #text(font: "Times New Roman")[C#sub[2]H#sub[2]]。然而，传统束管色谱系统（如 ZS32F/JSG8 地面检测下限约 #text(font: "Times New Roman")[0.5 ppm]）存在采样管路长、响应滞后数十分钟及水汽冷凝堵塞等缺陷#super[[1]]，亟需发展本安防爆、多组分同步原位监测的井下光学/光谱传感装备。

近二十年来，中国矿业大学和其他国内矿山研究团队在井下的光栅和光谱传感技术上做了很多工作，积累了丰富的经验。李辉等（2006）#super[[4]]系统分析了矿井光谱吸收型光纤气体传感器遵循的 Beer–Lambert 定律及石英光纤低损耗传输窗口（#text(font: "Times New Roman")[0.8–1.7 μm]）与气体中红外基频吸收带（#text(font: "Times New Roman")[4–10 μm]）的波段失配问题，指出矿用光纤气体检测需依托近红外泛频吸收与长光程差分光路。随后，中国矿业大学方新秋团队在 #text(font: "Times New Roman")[1510–1590 nm] 波段成功推进了无源本安光纤布拉格光栅（FBG）井下工程化：邢晓鹏（2017）#super[[5]]研制了双光栅温补式 FBG 钻孔应力计并应用于沙曲矿高瓦斯突出煤层；梁敏富（2019）#super[[6]]构建了煤矿开采多参量 FBG 智能感知理论（栅长 #text(font: "Times New Roman")[10 mm]、温敏 #text(font: "Times New Roman")[11.701 pm/°C]、波分/空分混合复用），在阳煤一矿、沙曲矿与隆德矿实现工业化应用，并明确指出了海量光学监测数据向智能融合算法深化的迫切需求。在矿井气体光谱检测方面，田富超在2019年进行了关于采空区火灾气体的傅里叶变换红外（FTIR）在线分析的研究#super[[7]]；梁运涛等人在2021年的研究中，详细总结了煤炭自燃的预警技术，并提出了一种双通道NDIR温度漂移补偿的方法#super[[1,2]]；中国矿业大学的团队最近也在研究超连续光源多通池光谱（#text(font: "Times New Roman")[1.43–1.45 μm]），以及光频梳 FTIR 和光栅光谱仪消高级衍射专利（包括 CN103698294B 和 CN112362161A）方面做了不少工作#super[[9]]。另外，清华大学的袁宏永等人在2026年#super[[8]]针对#text(font: "Times New Roman")[CH#sub[4]]在#text(font: "Times New Roman")[1653.7 nm]中的吸收特性，他们开发了一种基于有源光栅激发的双段DFB激光芯片（边模抑制比 #text(font: "Times New Roman")[>45 dB]）。这种设计结合了非制冷单向控温技术#text(font: "Times New Roman")[60–70 °C]和内置的标准气室进行实时自锁定波长控制（精度 #text(font: "Times New Roman")[\<10 pm]），累计稳定运行接近#text(font: "Times New Roman")[80,000 h]。

虽然这些进展挺不错，但当前的技术还是有一些不足。（1）光纤布拉格光栅(FBG)主要通过调节纤芯的周期性折射率来反射特定波长的光线来检测应变或温度变化，但它不能直接探测到气体分子的吸收特征；（2）TDLAS/DFB芯片因为单激光器的窄调谐范围（只有几纳米），很难同时涵盖#text(font: "Times New Roman")[CO] 与 #text(font: "Times New Roman")[C#sub[2]H#sub[4]]宽带内的多种气体成分；（3）面向井下高温高湿（#text(font: "Times New Roman")[20–50 °C]、#text(font: "Times New Roman")[40%–95% RH]，火区近端可达 #text(font: "Times New Roman")[60 °C]）与高浓度甲烷（#text(font: "Times New Roman")[\~5000 ppm]）背景的**微型色散光栅光谱仪**（交叉型 Czerny-Turner + InGaAs 线阵），其几何衍射极限、有限通光宽度引起的分辨本领退化，以及基底热膨胀与湿空气折射率耦合漂移机理尚缺乏定量的物理闭环建模。

因此，本文选择了#text(font: "Times New Roman")[1550–1680 nm]（中心 #text(font: "Times New Roman")[1615 nm]）作为矿用近红外短波的工作窗口。这个波段满足四个物理条件：首先是第一个条件，完整覆盖了 #text(font: "Times New Roman")[CO] 二次泛频组合带 （#text(font: "Times New Roman")[3←0]，主峰 #text(font: "Times New Roman")[1568.037 nm]）、#text(font: "Times New Roman")[C#sub[2]H#sub[4]] #text(font: "Times New Roman")[ν#sub[5]+ν#sub[9]] 组合带 Q 支 （#text(font: "Times New Roman")[1625.000 nm]）与 #text(font: "Times New Roman")[CH#sub[4]] #text(font: "Times New Roman")[2ν#sub[3]] 强吸收带 （#text(font: "Times New Roman")[1650.958 / 1653.729 nm]）；第二个关键点是，这个设备完全工作在标准热电制冷型InGaAs线阵探测器的高响应区域（截止波长 #text(font: "Times New Roman")[\~1700 nm]）#super[[10]]；第三，它正好落在石英光纤的低损耗传输范围内（#text(font: "Times New Roman")[0.8–1.7 μm]），能够与矿井里的全光传输网络完美兼容#super[[4,6]]；第四，这个数据落在Ciddor（1996）湿空气折射率公式适用的范围内（#text(font: "Times New Roman")[230–1690 nm]）#super[[11]]。根据HITRAN2020数据库#super[[12,13]]和光学衍射理论，我们定量分析了这个波段内微型光栅光谱仪面临的三大物理限制，并探讨了相应的智能补偿方法。

= 光栅衍射建模与标志气体谱线定量定位

== 斜入射 Czerny-Turner 衍射方程与色散映射

在刻线密度为$G = 600" lines/mm"$（光栅常数 $d_0 = 1/G = 1666.667" nm"$）的反射式平面闪耀光栅上，当它处于折射率是$n_("air")$的空气中时，入射角是$theta_i$、$k$，级衍射角是$theta_k$时，一般光栅方程是这样的：
$ d (sin theta_i + sin theta_k) = (k lambda_("vac"))/(n_("air")(T, "RH", P)) $ <eq:grating>
其中$lambda_("vac")$表示的是真空波长。在经典正入射构型（$theta_i = 0^degree$，$k = +1$）下，式（@eq:grating）简化为 $sin theta_1 = lambda / d_0$。当$lambda >= d_0 = 1666.67" nm"$时，$sin theta_1 >= 1$，衍射波就会转变成在光栅表面逐渐减弱的倏逝波，从而不能从外部观察到。对于工作波段上限附近的 $"H"_2"O"$ 强线（$1675.494" nm"$，$sin theta_1 = 1.0053$）及 $1666.67"–"1680" nm"$ 区间（$sin theta_1$ 达 $1.0080$），正入射构型将发生严格截止，$1650"–"1666" nm"$ 处的 $"CH"_4$ 谱线因为 $theta_1 -> 90^degree$ 的影响而出现了剧烈的扭曲。

采用交叉型Czerny-Turner光学结构，并引入斜入射角$theta_i = 15.0^degree$后，$k=+1$ 级衍射截止波长由 $lambda_c = d_0(1 + sin 15^degree)$ 扩展至 $2098.03" nm"$，让 $1550"–"1680" nm"$ 在所有波段都保持在稳定的衍射角度范围内 （$theta_1 in [42.16^degree, 48.52^degree]$）。对式（@eq:grating）求导后可以得到光栅的角色散率：
$ D_theta(lambda) = (dif theta_k)/(dif lambda) = (k)/(n_("air")  d  cos theta_k) $ <eq:ang_disp>
让中心波长 $lambda_c = 1615.0" nm"$ 的位置对准聚焦镜（焦距 $f = 100.0" mm"$，$f/4$）的光轴方向 $theta_c = 45.250^degree$，那么，对于任意波长，在$512$元InGaAs线阵的（像元间距 $p_("pix") = 25 mu"m"$，感光总长 $L_("det") = 12.80" mm"$）焦面上的位置与其线色散倒数之间的关系是这样的：
$ x(lambda) &= f tan(theta_k(lambda) - theta_c), \
  (dif lambda)/(dif x) &= (n_("air")  d  cos theta_k)/(k  f) cos^2(theta_k - theta_c) $ <eq:lin_disp>

// 图1跨双栏置顶
#place(
  top + center,
  scope: "parent",
  float: true,
  [#figure(
    image("../workspace/figures/fig1_diffraction_layout.png", width: 96%),
    caption: [斜入射光栅衍射角分布、级次重叠（FSR）及 512 元 InGaAs 焦面色散定量定位结果。],
  ) <fig1>],
)

== 自由光谱范围、高级次重叠与像元定量映射

由式（@eq:grating）可知，当短波段的二级衍射$lambda_2$和工作波段的一级衍射（$k=2$）$lambda_1 in [1550, 1680]" nm"$符合特定条件（$k=1$）$2lambda_2 = lambda_1$时，两者会以完全相同的衍射角度$theta_k$落在同一个探测器像素上并产生重叠。从图@fig1(a)可以看出，一级无混叠自由光谱范围是从$lambda_(min) = 1550" nm"$开始的，一直持续到$"FSR"_(k=1) = lambda_(min) = 1550" nm"$（覆盖 $1550"–"3100" nm"$）；而在这个波段里，$k=2$级、（$775"–"840" nm"$）与 $k=3$级和（$516.67"–"560" nm"$）级的短波辐射会直接叠加在一起。所以，光路的前面需要装一个截止波长为$>= 840" nm"$的消除高阶衍射的长通滤光片（工程上推荐采用标准 $"LP">= 1100" nm"$ 或 $1500" nm"$ 长通滤光片）。另外，如果把$1550"–"1680" nm"$辐射单独拿出来看，当作$k=2$级来评估的话，它就对应着$k lambda = 3100"–"3360" nm"$，在 $d_0=1666.67" nm"$、$theta_i=15^degree$ 条件下 $sin theta_2 in [1.601, 1.757] > 1$，信号是严格瞬态的，不会出现带内自混叠现象。

图@fig1(b)和表@tab1 展示了各种标志气体以及主要干扰峰在$512$元InGaAs线阵上的定量定位情况。全波段的有效成像范围是$11.114" mm"$（像元索引 $39.47"–"484.03$，共 $444.55$ 个像元），探测器的使用率达到了$86.83\%$，两边各留出了$1.00" mm"$（$tilde.op 40" px"$）与 $0.69" mm"$（$tilde.op 27.5" px"$）的空间用于安装和应对热漂移带来的影响。因为随着波长的增加，$cos theta_k$ 会逐渐减少，线色散倒数在$1550" nm"$位置时是$12.319" nm/mm"$（$0.308" nm/px"$），然后逐渐降到$1680" nm"$位置时变成了$11.004" nm/mm"$（$0.275" nm/px"$），中心 $1615" nm"$ 处约为 $0.293" nm/px"$。

#figure(
  table(
    columns: (auto, auto, auto, auto, auto, auto),
    stroke: (x: none, y: 0.4pt + luma(140)),
    align: (left, right, right, right, right, right),
    table.header(
      [*特征谱线*], [*$lambda_("vac")$ (nm)*], [*$theta_1$ (°)*], [*$D_theta$ (mrad/nm)*], [*线色散倒数 (nm/mm)*], [*焦面 $x$ (mm) / 像元*],
    ),
    [波段下限], [1550.000], [42.158], [0.8094], [12.319], [−5.401 / 39.47],
    [H#sub[2]O (近 CO)], [1566.092], [42.909], [0.8192], [12.187], [−4.087 / 92.00],
    [CO 主峰 (3←0)], [1568.037], [43.000], [0.8204], [12.170], [−3.928 / 98.39],
    [波段中心], [1615.000], [45.250], [0.8522], [11.734], [0.000 / 255.50],
    [C#sub[2]H#sub[4] Q 支], [1625.000], [45.740], [0.8597], [11.631], [+0.856 / 289.74],
    [CH#sub[4] 主峰 1], [1650.958], [47.034], [0.8803], [11.348], [+3.115 / 380.10],
    [CH#sub[4] 主峰 2], [1653.729], [47.174], [0.8826], [11.317], [+3.359 / 389.88],
    [H#sub[2]O 强峰], [1675.494], [48.286], [0.9017], [11.059], [+5.305 / 467.69],
    [波段上限], [1680.000], [48.519], [0.9058], [11.004], [+5.713 / 484.03],
  ),
  caption: [斜入射（$theta_i=15^degree$，$k=+1$）Czerny-Turner 光谱仪关键特征谱线定量定位参数],
) <tab1>

= 光栅分辨本领对微弱火灾信号的物理限制

== 多缝衍射强度分布与仪器线型函数（ILS）

便携式矿用光谱仪为了缩小体积，通常会减小光栅的通光宽度$W = N d_0$，但这样做有个限制，那就是容易受到多缝夫琅禾费衍射能力的极限影响。$N$ 表示，在焦面处，由等间距狭缝产生的归一化衍射光强分布是这样的：
$ I(theta) = I_0 ( (sin beta)/(beta) )^2 ( (sin(N gamma))/(N sin gamma) )^2 $ <eq:multislit>
其中$beta = (pi a / lambda)(sin theta_i + sin theta)$是单缝衍射的因子，$gamma = (pi d / lambda)(sin theta_i + sin theta)$是多缝干涉的因子。根据瑞利判据，当光源的第一级主极大刚好对准衍射光栅的第二级零级极小时，光栅的分辨能力以及瑞利分辨率就是这样的。具体来说，$lambda + Delta lambda_R$ 的主极大正好落在 $lambda$ 的第一极小（$N Delta gamma = pi$）时，这就是它们之间的关系：
$ R_("Rayleigh") = (lambda)/(Delta lambda_R) = k N, quad quad Delta lambda_R = (lambda)/(k N) $ <eq:rayleigh>

在实际微型光谱仪中，最终观测到的光谱是由真实高分辨分子透射谱决定的。这个谱基于HITRAN2020中的逐线Voigt线型，并结合了Ben Fathallah等（2024）#super[[14]]报道的P/Q/R支组合带结构$"C"_2"H"_4 nu_5+nu_9$，取气体的温度$296" K"$、气压$1" atm"$、以及多通池的光程$L=20" m"$，然后与仪器线型函数(ILS)进行卷积，并通过$25 mu"m"$InGaAs像素进行积分采样获得。其中 $"ILS"$ 受到三个因素的影响：光栅多缝的衍射效果 （半高宽 $Delta lambda_("diff") approx 0.886 lambda / (k N)$）、入射狭缝的宽度 （$w_("slit") = 25 mu"m"$，对应 $Delta lambda_("slit") = w_("slit")dot dif lambda/dif x approx 0.293" nm"$） 以及像素的矩形积分反应。

// 图2跨双栏置顶
#place(
  top + center,
  scope: "parent",
  float: true,
  [#figure(
    image("../workspace/figures/fig2_resolution_limit.png", width: 96%),
    caption: [光栅有效总刻线数 $N$ 对矿井混合气体透射谱、CO/H#sub[2]O 弱吸收分离及 C#sub[2]H#sub[4]/CH#sub[4] 邻近峰混叠的物理限制。],
  ) <fig2>],
)

== 微弱火灾信号退化、瑞利阈值与狭缝极限

选择了一个典型的矿井早期火灾样本（#text(font: "Times New Roman")[CO = 24 ppm]、#text(font: "Times New Roman")[C#sub[2]H#sub[4] = 15 ppm]、#text(font: "Times New Roman")[CH#sub[4] = 5000 ppm]、高湿 #text(font: "Times New Roman")[H#sub[2]O = 4.46%] 即 #text(font: "Times New Roman")[35 °C / 80% RH]），然后比较了三个不同尺寸光栅的退化特征$N = 1200$（$W=2.0" mm"$）、$4500$（$W=7.5" mm"$）与 $15,000$（$W=25.0" mm"$）（图 @fig2 及表 @tab2）。

在全球透射谱（图 @fig2(a)）里，$5000" ppm"$ 甲烷的峰值吸收截面（$1.844times 10^(-20)" cm"^2/"mol"$）比 $"CO"$ 主峰（$1.160times 10^(-22)" cm"^2/"mol"$）高出 $2.2$ 个数量级，比$"C"_2"H"_4$Q支（$1.800times 10^(-21)" cm"^2/"mol"$）高出了大约$10$倍。在 $"CO" 3nu$ 弱吸收窗口（图 @fig2(b)，$24" ppm"$ 净吸光度仅 $1.37times 10^(-4)" AU"$）：当 $N=1200$（$Delta lambda_("eff")=1.217" nm"$）时，$"CO"$ 旋转精细峰（间隔 $tilde.op 0.70" nm"$）后，它和旁边的干扰峰$"H"_2"O"$（$1566.09" nm"$、$1567.89" nm"$）完全重合在一起了，峰谷比（VPR）高达 $0.995$；提高到 $N=4500$ 后，$"CO"$ $1566.64" nm"$ 与 $1568.78" nm"$ 的峰就开始分开 （纯转动 VPR 降至 $0.358$）；到基准$N=15,000$的时候，VPR又下降到了$0.120$。

在 $"C"_2"H"_4$ 诊断窗口（图 @fig2(c)），虽然 $"C"_2"H"_4$ Q 支中心（$1625.00" nm"$）与最近邻的 $"CH"_4$ 强线（$1628.07" nm"$）相距 $3.07" nm"$，但当 $N=1200$ 时，仪器展宽会导致信号在$"CH"_4$处的部分泄漏到$1625" nm"$位置，产生假性的吸收峰，强度达到$1.207times 10^(-2)" AU"$，而 $15" ppm" "C"_2"H"_4$ 净信号仅 $1.024times 10^(-3)" AU"$，信扰比 $"SIR"_("C"_2"H"_4)$ 低至 $8.48\%$；当 $N$ 增至 $4500$ 与 $15,000$ 时，泄漏后背景压力从$4.665times 10^(-3)" AU"$，$"SIR"_("C"_2"H"_4)$降到了$25.98\%$。

图 @fig2(d) 连续扫描 $N in [500, 25,000]$ 揭示了微型化设计的两条定量下限与一条物理天花板：
1. **瑞利分辨下限**：以 $"VPR" <= 0.81$ 为判据，满足 $"CO"$ 转动双线、$"CO–H"_2"O"$ 及 $"CH"_4$ 精细峰全部分离的最小刻线数为 $N_(min,"Rayleigh") = 2768$（对应通光宽度 $W_(min) = 4.61" mm"$）；
2. **微弱标志气体信扰比下限**：确保 $"C"_2"H"_4$ Q 支 $"SIR" >= 20\%$ 上的最小刻度是 $N_(min,"C"_2"H"_4) = 5945$（$W_(min) = 9.91" mm"$） 个；
3. **狭缝与像元极限天花板**：当$N > 10,000$之后，纯衍射极限$Delta lambda_R$已经降到$0.16" nm"$以下了，但是系统的实际有效分辨率$Delta lambda_("ILS")$逐渐接近并趋于稳定在$tilde.op 0.30" nm"$（$N=15,000$ 时 $Delta lambda_("ILS")=0.299" nm"$、$Delta lambda_("eff")=0.336" nm"$）。这意味着仅仅增加光栅尺寸到$W > 15" mm"$后效果会逐渐减弱，现在遇到的限制已经从衍射变成了狭缝和像素采样的宽度$25 mu"m"$。

#figure(
  table(
    columns: (auto, auto, auto, auto, auto, auto),
    stroke: (x: none, y: 0.4pt + luma(140)),
    align: (left, right, right, right, right, right),
    table.header(
      [*刻线数 $N$ / 宽度 $W$*], [*$Delta lambda_R$ (nm)*], [*$Delta lambda_("ILS")$ (nm)*], [*$Delta lambda_("eff")$ (nm)*], [*VPR (CO双线)*], [*$"SIR"_("C"_2"H"_4)$ (%)*],
    ),
    [1200 / 2.0 mm], [1.346], [1.205], [1.217], [0.995], [8.48],
    [4500 / 7.5 mm], [0.359], [0.373], [0.425], [0.358], [17.82],
    [15000 / 25.0 mm], [0.108], [0.299], [0.336], [0.120], [25.98],
  ),
  caption: [不同光栅刻线数 $N$ 下中心波长 $1615" nm"$ 分辨率与标志气体特征分离度对比],
) <tab2>

= 高温高湿环境耦合光谱漂移机理与材料选型

== 基底热膨胀与 Ciddor 湿空气折射率耦合模型

煤矿井下的常规温度是$20"–"50^degree"C"$、$40\%"–"95\%" RH"$，而在靠近采空区或者火区的地方可能会达到$60^degree"C"$。以标定参考态（$T_0 = 20^degree"C"$，$"RH"_0 = 40\%$，$P_0 = 101.325" kPa"$，$x_("CO"_2)=450" ppm"$）作为基准，当环境温湿度发生变化时，光栅光学系统会受到温度和湿度这两个物理因素的共同影响。具体来说，光栅基底会发生线性热膨胀，使得光栅常数变为 $d(T) = d_0 [1 + alpha_g (T - T_0)]$，其中 $alpha_g$ 是基底线膨胀系数；另一方面，随着温度升高，湿空气的密度会下降，同时饱和水蒸气压以指数形式上升。在高温高湿的情况下，多出来的水分分子会替换掉一部分干空气分子，根据Ciddor（1996）提出的湿空气折射率方程#super[[11]]，这会导致空气的折射率$n_("air")(T,"RH",P)$显著降低（由 20 °C / 40% RH 的 $1.00026819$ 降至 60 °C / 95% RH 的 $1.00023006$）。

在探测器上的固定像素要对应固定的衍射角度 $theta_k$ 下，通过对式（@eq:grating）进行全微分可以得到反演出真空波长的耦合漂移解析式：
$ Delta lambda_("net")(T, "RH") &= Delta lambda_("CTE") + Delta lambda_("air") \
  &approx lambda_0 [ alpha_g (T - T_0) + (n_("air")(T, "RH") - n_("air",0))/(n_("air",0)) ] $ <eq:drift>
式（@eq:drift） 显示了热膨胀项$Delta lambda_("CTE") > 0$和湿空气折射率项$Delta lambda_("air") < 0$之间存在一种符号上的竞争关系。本文选取工程中四种典型基底材料进行定量对比#super[[15]]：6061-T6 铝合金（$alpha_g = 23.6times 10^(-6)" K"^(-1)$）、N-BK7 硼硅玻璃（$alpha_g = 7.1times 10^(-6)" K"^(-1)$）、Corning 7980 熔融石英（$alpha_g = 0.52times 10^(-6)" K"^(-1)$）及 SCHOTT ZERODUR Class 1 微晶玻璃（$alpha_g = 0.05times 10^(-6)" K"^(-1)$）。

// 图3跨双栏置顶
#place(
  top + center,
  scope: "parent",
  float: true,
  [#figure(
    image("../workspace/figures/fig3_env_drift_heatmap.png", width: 96%),
    caption: [高温高湿（$20"–"60^degree"C"$，$40\%"–"95\%" RH"$）二维耦合波长漂移及高湿 $"H"_2"O"$ 吸收基线分布。],
  ) <fig3>],
)

// 图4跨双栏置顶
#place(
  top + center,
  scope: "parent",
  float: true,
  [#figure(
    image("../workspace/figures/fig4_substrate_comparison.png", width: 96%),
    caption: [不同光栅基底材料在 $"RH"=90\%$ 下的波长漂移分解、主导权反转及标志气体漏报/误报定量对比。],
  ) <fig4>],
)

== 漂移符号反转效应与漏报/误报定量评估

图@fig3 显示了在温度和湿度两个维度上的耦合漂移场以及水汽的吸收基线。对于N-BK7基底来说（图 @fig3(a)），等漂移线几乎呈垂直状态，主要是由于热膨胀的影响。在55°C/90%RH的条件下，净漂移量达到了$+0.348" nm"$（$+1.19" px"$）；而对于熔融石英（图 @fig3(b)），由于 $alpha_g$ 极低，Ciddor 湿空气折射率负漂移项（图 @fig3(c)，55 °C / 90% RH 达 $-0.053" nm"$）成为主导，发生了**漂移符号反转**事件，总的漂移量是$-0.024" nm"$（$-0.08" px"$）。特别值得关注的是，熔融石英微弱的正热膨胀（$+0.029" nm"$）恰好部分抵消了约 $45\%$ 的负空气折射率变化，这样在 55 °C / 90% RH 条件下，它的净漂移绝对值甚至小于超低膨胀的 ZERODUR（$-0.051" nm"$，$-0.17" px"$）（图 @fig4(a)–(b)）。另外，当$T > 45^degree"C"$和$"RH" > 80\%$成立时，空气湿度等值线明显偏向高湿的一侧，反映出饱和水汽摩尔分数在某些情况下会以非线性的形式突然增加，这种变化会对折射率和水汽背景吸收产生放大效应。$x_w$（55 °C / 90% RH 达 $14.08\%$，60 °C / 95% RH 达 $18.81\%$）（图 @fig3(d)）

如果传感器还是按照20°C/40%湿度的标准来读取固定的像素值，可能会导致严重的安全误判。（图 @fig4(c)–(d) 及表 @tab3）：
1. **漏报风险**：在 55 °C / 90% RH 下，Al 6061-T6 在$+1.281" nm"$（$+4.36" px"$）条件下出现了大的波动，导致$24" ppm" "CO"$的表现浓度下降到了$1.73" ppm"$，$15" ppm" "C"_2"H"_4$和$6.19" ppm"$（已低于 $10" ppm"$ 预警线，发生直接漏报）；N-BK7 上 $"CO"$ 亦跌至 $1.30" ppm"$；
2. **交叉误报风险**：在零$"C"_2"H"_4$条件下，Al 6061-T6和N-BK7的波长漂移导致相邻$5000" ppm" "CH"_4$谱峰移动并进入了名义像元$1625" nm"$，在55°C和90%的湿度条件下，分别产生了$182.58" ppm"$ 和 $145.63" ppm"$的假阳性误报$"C"_2"H"_4$（45 °C / 90% RH 时 Al 6061-T6 甚至高达 $521.57" ppm"$）；
3. **高湿 $"H"_2"O"$ 基线干扰**：即使使用熔融石英来控制光学漂移，高湿下 $x_w = 14.08\%$ 的 $"H"_2"O"$ 线翼在 $1625" nm"$ 和 $1568" nm"$ 处的吸光度分别等效于 $11.16" ppm" "C"_2"H"_4$ 和 $1756.6" ppm" "CO"$，单纯依赖硬件上的低膨胀材料并不能完全解决水汽串扰的问题，还需要结合多组分光谱解混算法一起使用。

#place(
  bottom + center,
  scope: "parent",
  float: true,
  [#figure(
    table(
      columns: (auto, auto, auto, auto, auto, auto, auto),
      stroke: (x: none, y: 0.4pt + luma(140)),
      align: (left, right, right, right, right, right, right),
      table.header(
        [*基底材料*], [*$alpha_g$ ($10^(-6)" K"^(-1)$)*], [*$Delta lambda_("CTE")$ (nm)*], [*$Delta lambda_("air")$ (nm)*], [*$Delta lambda_("net")$ (nm / px)*], [*CO 表观 (ppm)*], [*CH#sub[4] 串扰 C#sub[2]H#sub[4] (ppm)*],
      ),
      [Al 6061-T6], [23.60], [+1.334], [−0.053], [+1.281 / +4.36], [1.73], [182.58],
      [N-BK7], [7.10], [+0.401], [−0.053], [+0.348 / +1.19], [1.30], [145.63],
      [熔融石英], [0.52], [+0.029], [−0.053], [−0.024 / −0.08], [19.20], [−1.35],
      [ZERODUR], [0.05], [+0.003], [−0.053], [−0.051 / −0.17], [19.03], [−2.14],
    ),
    caption: [55 °C / 90% RH 严苛工况下四种基底材料漂移分解与未补偿读数误差（真值 CO=24 ppm, C#sub[2]H#sub[4]=15 ppm / 零背景串扰）],
  ) <tab3>],
)

= 基础物理对矿业智能化发展的支撑作用

== 物理驱动闭环漂移校准与 NNLS 联合解混架构

矿山智能化感知的关键难题是井下的传感器工作环境与设定标准不一样。井下的温度和湿度变化很大，而且还有强烈的瓦斯存在，这使得预设的模型在实际应用中失效了。在第四节的基础上建立了精确的物理前向模型后，我们提出了一个“环境传感驱动波长重定标+非负最小二乘（NNLS）”的物理闭环解混框架。这样就不用为每种温湿度组合做大量的标定试验了：
1. **实时物理重定标**：通过井下的低成本温湿度和气压传感器获取的数据$(T, "RH", P)$，可以实时计算出光栅热胀冷缩的变化周期$d(T)$，以及Ciddor湿空气折射率$n_("air")(T,"RH",P)$，通过式（@eq:grating）精确地把当前时刻的$512$个像素转换成真实真空波长的网格$bold(lambda)_("true")(T,"RH")$；
2. **物理基矩阵动态投影与 NNLS 解混**：将HITRAN2020逐线数据库与$"C"_2"H"_4$结合起来，经过标准截面处理和当前仪器线型卷积后重新采样到$bold(lambda)_("true")(T,"RH")$，构建动态吸收截面基矩阵$bold(A)_("lib")(T,"RH") in RR^(512 times 4)$（对应 $"CO", "C"_2"H"_4, "CH"_4, "H"_2"O"$ 四组分及线性基线）。然后求解一个带有物理非负约束的凸优化问题：
$ min_(bold(c) >= 0) norm( bold(A)_("obs") - L_("eff")  bold(A)_("lib")(T,"RH")  bold(c) )_2^2 $ <eq:nnls>

// 图5跨双栏置顶
#place(
  top + center,
  scope: "parent",
  float: true,
  [#figure(
    image("../workspace/figures/fig5_smart_compensation.png", width: 96%),
    caption: [物理驱动闭环漂移校准与 NNLS 联合解混仿真验证（N-BK7 基底，$N=15,000$，$L=20" m"$，25 帧平均 $sigma_A = 3.0times 10^(-6)$）。],
  ) <fig5>],
)

== 极端工况解混与多场景消融对比验证

以工程常用且成本可控的 N-BK7 基底（$N=15,000$，$L=20" m"$，单帧噪声 $sigma_A = 1.5times 10^(-5)$ 经 25 帧平均降至 $sigma_A = 3.0times 10^(-6)$）为例，在55°C和90%相对湿度的严格条件下，我们进行了一次反演测试，并进行了多次蒙特卡洛测试（真值 $"CO"=24" ppm"$、$"C"_2"H"_4=15" ppm"$、$"CH"_4=5000" ppm"$、$"H"_2"O"=14.08\%$）$300$（图 @fig5(a)–(b)）。在一次实际测试中，物理闭环方案成功地去除了水分和瓦斯的影响，使得残差谱与真实指纹图谱的二阶导数值的相关性分别达到了$r_("2nd")("CO") = 0.780$ 与 $r_("2nd")("C"_2"H"_4) = 0.9997$，而反演得到的结果是$"CO" = 24.12" ppm"$、$"C"_2"H"_4 = 14.98" ppm"$、$"CH"_4 = 5000.00" ppm"$；$300$ 次蒙特卡洛统计均值分别为 $23.94 plus.minus 1.44" ppm"$（CO）与 $15.00 plus.minus 0.015" ppm"$（$"C"_2"H"_4$）。

为了测试算法在各种实际条件下的稳定性，并确认物理知识的重要性，我们需要进行相关的实验和分析，我们构建了一个包含$24$种温度和湿度以及气体浓度组合的测试矩阵，每种组合进行了$5$次蒙特卡洛采样，总共形成了$120$个恶劣矿山环境的测试方案（图 @fig5(c)–(d) 与表 @tab4）。对比结果显示，**“无物理校准的纯数据 NNLS”消融实验的灾难性失效**如果直接用固定的$20^degree"C"$基矩阵来做NNLS拟合而不接入热-湿波长重定标的话，会出现大约$0.35" nm"$的错位，优化器会把高浓度的$"CH"_4$错配成$"C"_2"H"_4$，导致$"C"_2"H"_4$反演RMSE恶化到了$262.55" ppm"$（误报率 $83.3\%$），同时要把 $"CO"$ 完全吸收并将其值设为零，然后再处理 （RMSE $=36.26" ppm"$，漏报率高达 $100\%$）。相比之前的方法，采用物理驱动的闭环重定标结合NNLS联合反演之后：
- $"CO"$ 反演 RMSE 由固定单峰法的 $263.93" ppm"$ 与未校准 NNLS 的 $36.26" ppm"$ 大幅降至 $1.37" ppm"$（降幅分别达 $99.48\%$ 与 $96.22\%$），决定系数$R^2 = 0.9965$显示效果不错，误报率降到了$0\%$，报警的准确性提高到$95\%$；
- $"C"_2"H"_4$ 反演 RMSE 由固定单峰法的 $82.08" ppm"$ 与未校准 NNLS 的 $262.55" ppm"$ 降至 $0.013" ppm"$（降幅分别达 $99.98\%$ 与 $99.99\%$），$R^2 = 0.999999$，实现了对 $0\%$ 误报和 $0\%$ 漏报的控制 （$100\%$ 报警准确率）。

上述定量对比显示，基础物理方程（包括光栅衍射、Ciddor 折射率和Beer–Lambert 定律）并不是智能算法的附属部分，而是决定在复杂矿井环境下多组分光谱反演能否准确得出真实物理结果的关键前提。

#figure(
  table(
    columns: (auto, auto, auto, auto, auto, auto),
    stroke: (x: none, y: 0.4pt + luma(140)),
    align: (left, left, right, right, right, right),
    table.header(
      [*目标气体*], [*反演方法*], [*RMSE (ppm)*], [*$R^2$*], [*误报率 (%)*], [*漏报率 (%)*],
    ),
    [CO (阈值 24 ppm)], [未补偿固定单峰], [263.93], [−127.14], [83.3], [16.7],
    [CO (阈值 24 ppm)], [未校准 NNLS (消融)], [36.26], [−1.42], [0.0], [100.0],
    [CO (阈值 24 ppm)], [物理闭环 + NNLS], [1.37], [0.9965], [0.0], [5.0],
    [C#sub[2]H#sub[4] (阈值 10 ppm)], [未补偿固定单峰], [82.08], [−44.91], [50.0], [33.3],
    [C#sub[2]H#sub[4] (阈值 10 ppm)], [未校准 NNLS (消融)], [262.55], [−468.74], [83.3], [0.0],
    [C#sub[2]H#sub[4] (阈值 10 ppm)], [物理闭环 + NNLS], [0.013], [0.999999], [0.0], [0.0],
  ),
  caption: [120 组恶劣矿井测试矩阵（24 工况 × 5 MC）下三种反演策略的定量性能对比],
) <tab4>

= 结论

本文探讨了矿井中早期煤炭自燃标志气体（$"CO"$、$"C"_2"H"_4$）在近红外短波窗口（$1550"–"1680" nm"$）的光栅光谱识别问题。我们从光学衍射建模开始，分析了分辨本领极限，研究了温湿耦合漂移机理，并最终进行了物理闭环智能解混的系统仿真。主要结论是这样的：
1. **斜入射定位与消级次设计**：$600" lines/mm"$光栅在$theta_i=15^degree$斜入射时可以消除正入射$1666.67" nm"$处的倏逝截止现象，把$1550"–"1680" nm"$精确地对应到$512$元InGaAs线阵（利用率 $86.83\%$，中心色散 $0.293" nm/px"$）上，需要配合使用$>= 840" nm"$长通滤光片来阻挡$775"–"840" nm"$二级衍射产生的混叠现象；
2. **分辨率权衡与物理天花板**：要满足瑞利分离和$"C"_2"H"_4$ $20\%$信噪比的要求，有效总刻线数的最低值分别是$N=2768$（$W=4.61" mm"$）与 $N=5945$（$W=9.91" mm"$）；由于受到$25 mu"m"$狭缝或像素的限制，系统的实际分辨率有一个物理上的最高限度$tilde.op 0.30" nm"$；
3. **热-湿漂移反转与材料选型**：高膨胀金属基底（Al 6061-T6）与常规玻璃（N-BK7）在 55 °C / 90% RH 下产生 $+1.281" nm"$ 与 $+0.348" nm"$ 正漂移，引发严重漏报与 $"CH"_4$ 交叉误报；熔融石英在潮湿空气中会发生折射率的符号反转，主要是由Ciddor效应引起的（$-0.024" nm"$）。这种变化能部分抵消大约 $45\%$ 的空气折射率漂移现象；
4. **物理驱动智能闭环**：通过温湿度传感器调整波长网格，并结合NNLS联合解混技术，在中低预算N-BK7材料上可以消除$99.48\%$（$"CO"$）与 $99.98\%$（$"C"_2"H"_4$）的漂移误差，达到$100\% "C"_2"H"_4$ 与 $95\% "CO"$的报警准确率。这证明了物理模型和算法融合在矿业智能化监测中的重要作用。

// 参考文献（严格 GB/T 7714，仅引用核实文献）
#heading(level: 1, numbering: none)[参考文献]
#block[
  #set text(font: ("Times New Roman", "SimSun"), size: 8.0pt)
  #set par(first-line-indent: 0pt, hanging-indent: 1.8em, leading: 0.52em, spacing: 0.3em)
  [1] 梁运涛, 王连聪, 罗海珠, 等. 煤矿煤自燃火灾监测预警技术及发展趋势[J]. 煤炭学报, 2021, 46(6). \
  [2] 梁运涛, 田富超, 董浩喆, 等. 一种矿用NDIR气体传感器及浓度定量分析温度补偿方法: CN202110314407.1[P]. 2021. \
  [3] 应急管理部. 煤矿安全规程（2025年修订，应急管理部令第17号，2026年2月1日施行）[S]. 2025. \
  [4] 李辉, 郝建军, 何秋生. 光纤传感技术在矿井安全监测中的应用[J]. 煤矿安全, 2006(4): 37-40. \
  [5] 邢晓鹏. 基于光纤光栅钻孔应力计的巷道围岩采动应力监测系统开发与应用[D]. 徐州: 中国矿业大学, 2017. \
  [6] 梁敏富. 煤矿开采多参量光纤光栅智能感知理论及关键技术[D]. 徐州: 中国矿业大学, 2019. \
  [7] 田富超. 煤矿采空区火灾气体红外光谱在线分析技术[D]. 徐州: 中国矿业大学, 2019. \
  [8] 袁宏永, 国伟华, 郑晓亮, 等. 矿用激光甲烷传感芯片与器件研发及应用[J]. 智能矿山, 2026(5): 44-48. \
  [9] 中国矿业大学. 一种消除光栅光谱仪高级衍射的方法及装置: CN112362161A[P]; 一种太赫兹时域光谱气体检测系统: CN103698294B[P]. \
  [10] Ocean Insight. NIRQuest512 OEM Data Sheet[Z]; Avantes. AvaSpec-NIR512-1.7-EVO Manual[Z]. \
  [11] Ciddor P E. Refractive index of air: new equations for the visible and near infrared[J]. Applied Optics, 1996, 35(9): 1566-1573. \
  [12] Gordon I E, Rothman L S, Hargreaves R J, et al. The HITRAN2020 molecular spectroscopic database[J]. Journal of Quantitative Spectroscopy and Radiative Transfer, 2022, 277: 107949. \
  [13] Kochanov R V, Gordon I E, Rothman L S, et al. HITRAN Application Programming Interface (HAPI): A comprehensive approach to working with spectroscopic data[J]. Journal of Quantitative Spectroscopy and Radiative Transfer, 2016, 177: 15-30. \
  [14] Ben Fathallah O, Béguier S, Rey M M, et al. The ethylene absorption spectrum between 6075 and 8050 cm#super[-1]: Empirical line list and rovibrational assignments[J]. Journal of Quantitative Spectroscopy and Radiative Transfer / HAL (hal-04771946), 2024. \
  [15] SCHOTT AG. ZERODUR Zero Expansion Glass Ceramic Technical Data Sheet[Z]. 2013; Corning Inc. HPFS 7980 Fused Silica Datasheet[Z].
]

// 附录
#heading(level: 1, numbering: none)[附录：核心物理仿真代码与交互式模拟器说明]
#set text(font: ("Times New Roman", "SimSun"), size: 8.2pt)
1. **光栅衍射、Ciddor 湿空气折射率与物理闭环 NNLS 核心代码片段**：
```python
def grating_wavelength(theta_k, theta_i_deg, d_T, n_air, k=1):
    """斜入射光栅方程反演真空波长 (nm)"""
    sin_i = np.sin(np.deg2rad(theta_i_deg))
    return n_air * d_T * (sin_i + np.sin(theta_k)) / k

def recalibrate_and_unmix(A_obs, T_C, RH_pct, alpha_g, L_m):
    """环境传感驱动波长重定标 + NNLS 联合解混"""
    n_air = ciddor_n_air(T_C, RH_pct, P_Pa=101325.0)
    d_T = d0_nm * (1.0 + alpha_g * (T_C - 20.0))
    lam_true = grating_wavelength(theta_pix_ref, 15.0, d_T, n_air)
    A_lib = project_hitran_to_grid(lam_true, T_C, RH_pct)
    c_hat, _ = nnls(L_m * A_lib, A_obs)
    return c_hat  # [CO, C2H4, CH4, H2O, baseline...]
```
2. **交互式仿真器使用说明（`output/grating_simulator.html`）**：这个文件是一个独立的静态HTML5和JavaScript的小工具，不需要上网或者后台服务，只要用最新的浏览器打开就能用了。界面可以实时调整光栅刻线的密度和有效刻线数$N$，支持使用6061-T6铝合金、N-BK7、熔融石英和ZERODUR等基底材料，还能监测井下的温湿度$(T, "RH")$及气体浓度$("CO", "C"_2"H"_4, "CH"_4)$。它可以动态对比真实光谱、退化卷积谱与物理闭环NNLS反演误差。
]
