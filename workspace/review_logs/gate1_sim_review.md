# Reviewer Gate 1 Report: Simulation Physics & Visual Inspection

**Project**: 矿井火灾标志气体光栅光谱识别与环境漂移仿真研究  
**Target Directory**: `c:\Users\10679\Desktop\Physics_homework`  
**Verdict**: **PASS**

---

## 1. Physics & Units Audit (`config.json` vs `sim_results.json`)

All four simulation modules (`sim1_diffraction`, `sim2_resolution`, `sim3_env_drift`, `sim4_smart_compensation`) were audited for dimensional consistency, sign conventions, and physical orders of magnitude.

### 1.1 Diffraction Geometry & Detector Mapping (`sim1_diffraction`)
- **Diffraction angles ($\theta_i = 15^\circ$, $d_0 = 1666.667\text{ nm}$, $k=1$)**:
  - 1550 nm: $\theta_1 = 42.158^\circ$; 1615 nm: $\theta_1 = 45.250^\circ$; 1680 nm: $\theta_1 = 48.519^\circ$. All within $[42^\circ, 49^\circ]$.
- **Linear & reciprocal dispersion ($f = 100\text{ mm}$, pitch $= 25\ \mu\text{m}$)**:
  - Angular dispersion: $0.8094$–$0.9058\text{ mrad/nm}$ ($80.94$–$90.58\ \mu\text{m/nm}$ linear dispersion).
  - Reciprocal dispersion: $12.319\text{ nm/mm}$ ($1550\text{ nm}$) to $11.004\text{ nm/mm}$ ($1680\text{ nm}$); $11.734\text{ nm/mm}$ at $1615\text{ nm}$.
  - Pixel sampling: $0.3080\text{ nm/px}$ ($1550\text{ nm}$) to $0.2751\text{ nm/px}$ ($1680\text{ nm}$); $0.2933\text{ nm/px}$ at $1615\text{ nm}$.
- **Detector span**: Active spectral span $= 11.114\text{ mm}$ ($444.55\text{ px}$, utilization $86.83\%$) $< 12.80\text{ mm}$ ($512\text{ px}$), with $1.00\text{ mm}$ left margin and $0.69\text{ mm}$ right margin.
- **FSR & order overlap**:
  - Normal-incidence $k=1$ cutoff at $\lambda_c = d_0 = 1666.67\text{ nm}$ (evanescent for $1666.67$–$1680\text{ nm}$).
  - Oblique-incidence ($\theta_i = 15^\circ$) $k=1$ cutoff $= 2098.03\text{ nm}$; $k=2$ cutoff $= 1049.02\text{ nm}$ ($\sin\theta_2 \in [1.601, 1.757]$ in-band, strictly evanescent).
  - Shortwave $k=2$ overlap $= [775.0, 840.0]\text{ nm}$; $k=3$ overlap $= [516.67, 560.0]\text{ nm}$; $\text{FSR}(k=1) = 1550.0\text{ nm}$. Order-sorting filter $\ge 840\text{ nm}$ (recommended $\ge 1100\text{ nm}$ or $\ge 1500\text{ nm}$).

### 1.2 Rayleigh Resolution & Groove-Count Trade-off (`sim2_resolution`)
- **Rayleigh limit ($\Delta\lambda_R = \lambda / N$)**: At $\lambda = 1615\text{ nm}$ and $N = 15000$, $\Delta\lambda_R = 0.1077\text{ nm}$ ($\approx 0.108\text{ nm}$); effective system FWHM $= 0.3355\text{ nm}$ (slit/pixel-limited).
- **Comparison levels**:
  - $N = 1200$ ($W = 2.0\text{ mm}$): $\Delta\lambda_R = 1.3458\text{ nm}$, $\Delta\lambda_{\text{eff}} = 1.2175\text{ nm}$.
  - $N = 4500$ ($W = 7.5\text{ mm}$): $\Delta\lambda_R = 0.3589\text{ nm}$, $\Delta\lambda_{\text{eff}} = 0.4250\text{ nm}$.
  - $N = 15000$ ($W = 25.0\text{ mm}$): $\Delta\lambda_R = 0.1077\text{ nm}$, $\Delta\lambda_{\text{eff}} = 0.3355\text{ nm}$.
- **Minimum groove counts**:
  - Overall Rayleigh ($\text{VPR} \le 0.81$): $N_{\min} = 2768.3$, $W_{\min} = 4.614\text{ mm}$.
  - $\text{C}_2\text{H}_4$ ($\text{SIR} \ge 20\%$): $N_{\min} = 5945.5$, $W_{\min} = 9.909\text{ mm}$.

### 1.3 Coupled Environmental Drift (`sim3_env_drift`)
- **Ciddor air-index contribution ($\Delta\lambda_{\text{air}}$ at $1615\text{ nm}$, ref $20^\circ\text{C}/40\%\text{ RH}$)**:
  - $45^\circ\text{C}/90\%\text{ RH}$: $-0.03835\text{ nm}$ ($\approx -0.038\text{ nm}$).
  - $55^\circ\text{C}/90\%\text{ RH}$: $-0.05335\text{ nm}$.
  - $60^\circ\text{C}/95\%\text{ RH}$: $-0.06155\text{ nm}$ ($\approx -0.062\text{ nm}$).
- **Substrate comparison at $55^\circ\text{C}/90\%\text{ RH}$ ($\Delta T = 35\text{ K}$, $\lambda_c = 1615\text{ nm}$)**:
  - Al 6061-T6 ($\alpha = 23.6\text{ ppm/K}$): $\Delta\lambda_{\text{CTE}} = +1.3340\text{ nm}$, net $\Delta\lambda = +1.2806\text{ nm}$ ($+4.36\text{ px}$).
  - N-BK7 ($\alpha = 7.1\text{ ppm/K}$): $\Delta\lambda_{\text{CTE}} = +0.4013\text{ nm}$, net $\Delta\lambda = +0.3480\text{ nm}$ ($+1.19\text{ px}$).
  - Fused Silica ($\alpha = 0.52\text{ ppm/K}$): $\Delta\lambda_{\text{CTE}} = +0.0294\text{ nm}$, net $\Delta\lambda = -0.0240\text{ nm}$ ($-0.08\text{ px}$, sign reversal).
  - ZERODUR Class 1 ($\alpha = 0.05\text{ ppm/K}$): $\Delta\lambda_{\text{CTE}} = +0.0028\text{ nm}$, net $\Delta\lambda = -0.0505\text{ nm}$ ($-0.17\text{ px}$, air-index dominated).

### 1.4 Smart Compensation & NNLS Inversion (`sim4_smart_compensation`)
- **Test matrix ($n = 120$, 25-frame average $\sigma_A = 3.0 \times 10^{-6}$)**:
  - **CO**: Fixed-peak RMSE $= 263.93\text{ ppm}$ (MAE $= 222.84\text{ ppm}$, FA $= 83.33\%$, MA $= 16.67\%$); uncompensated NNLS RMSE $= 36.26\text{ ppm}$ (MAE $= 27.50\text{ ppm}$, FA $= 0.0\%$, MA $= 100.0\%$); physics-calibrated NNLS RMSE $= 1.372\text{ ppm}$ (MAE $= 1.028\text{ ppm}$, $R^2 = 0.9965$, FA $= 0.0\%$, MA $= 5.0\%$). Relative RMSE reduction $= 99.48\%$ vs fixed peak and $96.22\%$ vs uncompensated NNLS.
  - **$\text{C}_2\text{H}_4$**: Fixed-peak RMSE $= 82.08\text{ ppm}$ (MAE $= 60.14\text{ ppm}$, FA $= 50.0\%$, MA $= 33.33\%$); uncompensated NNLS RMSE $= 262.55\text{ ppm}$ (MAE $= 224.85\text{ ppm}$, FA $= 83.33\%$, MA $= 0.0\%$); physics-calibrated NNLS RMSE $= 0.01316\text{ ppm}$ (MAE $= 0.01002\text{ ppm}$, $R^2 = 0.999999$, FA $= 0.0\%$, MA $= 0.0\%$). Relative RMSE reduction $= 99.98\%$ vs fixed peak and $99.995\%$ vs uncompensated NNLS.
- Single-scan noise case ($\sigma_A = 1.5 \times 10^{-5}$) also scales consistently ($\text{CO}$ RMSE $= 6.64\text{ ppm}$, $\text{C}_2\text{H}_4$ RMSE $= 0.0767\text{ ppm}$). No division-by-zero or $>100\%$ reduction anomalies.

---

## 2. Visual & Vector File Inspection (`workspace/figures/`)

All 5 figures have corresponding `.png`, `.pdf`, and `.svg` files in `workspace/figures/`:
- `fig1_diffraction_layout.{png,pdf,svg}`: Clean typography, no tofu boxes (`□`), proper minus signs, legible dual axes and callouts.
- `fig2_resolution_limit.{png,pdf,svg}`: Clean 4-panel layout, legible insets and legends, no tofu boxes or minus-sign glitches. *(Minor non-blocking note: in Panel (B), the closing parenthesis of `CO 1566.64 nm (VPR=0.46 @N=4500)` slightly grazes the blue curve near 1567.8 nm, but remains fully readable.)*
- `fig3_env_drift_heatmap.{png,pdf,svg}`: Clean 4-panel 2D heatmaps, crisp contour labels and colorbars, no tofu boxes or minus-sign glitches.
- `fig4_substrate_comparison.{png,pdf,svg}`: Clean 4-panel layout, well-placed zoom insets in (a) and (d), crisp bar labels in (b), no tofu boxes or minus-sign glitches.
- `fig5_smart_compensation.{png,pdf,svg}`: Clean 4-panel layout, legible diagnostic insets in (a)–(b) and scatter/summary boxes in (c)–(d), no tofu boxes or minus-sign glitches.
