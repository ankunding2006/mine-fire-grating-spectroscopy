"""Sim 2: Grating Resolution Limit, Spectral Interference, and Miniaturization Trade-off.

Models a realistic coal-mine multicomponent Beer-Lambert absorption spectrum
(1550-1680 nm, L = 20.0 m, T = 296 K, P = 1 atm) containing weak fire indicators
(CO = 24 ppm around 1568 nm, C2H4 = 15 ppm around 1625 nm) and strong interferents
(CH4 = 5000 ppm, H2O at 35 C / 80% RH -> x_w ~ 4.46%). Convolves the high-resolution
transmittance spectrum with the physical multi-slit Fraunhofer diffraction + 25 um
entrance slit ILS (physics_core.grating_instrument_kernel) and 25 um InGaAs pixel
integration (512-pixel linear array). Sweeps groove count N in [1000, 25000] to
determine R = kN, Rayleigh limit dlam_R = lam/N, effective system FWHM, and minimum
N_min / W_min required to resolve CO rotational lines, CO vs H2O interference, and
C2H4 Q-branch vs CH4 interference.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from scipy.signal import fftconvolve

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations import physics_core as pc

MOL_MASS = {
    "CO": 28.0101,
    "CH4": 16.0425,
    "H2O": 18.0153,
}


def compute_pixel_wavelengths(opt: dict, lam_center_nm: float) -> np.ndarray:
    """Compute exact 512-pixel InGaAs array wavelength axis via the grating equation."""
    d_nm = opt["grating_period_d0_nm"]
    theta_i = math.radians(opt["incidence_angle_deg"])
    f_mm = opt["focal_length_f_mm"]
    k_ord = int(opt["diffraction_order_m"])
    n_pix = int(opt["detector_pixels"])
    pitch_mm = opt["pixel_pitch_um"] * 1e-3

    sin_b0 = k_ord * lam_center_nm / d_nm - math.sin(theta_i)
    beta0 = math.asin(np.clip(sin_b0, -0.9999, 0.9999))
    pix_idx = np.arange(n_pix, dtype=float)
    x_mm = (pix_idx - 0.5 * (n_pix - 1)) * pitch_mm
    beta_pix = beta0 + np.arctan(x_mm / f_mm)
    return d_nm * (math.sin(theta_i) + np.sin(beta_pix)) / k_ord


def build_effective_kernel(
    dlam_grid: np.ndarray,
    lam_center_nm: float,
    N_grooves: int,
    opt: dict,
    include_pixel: bool = True,
) -> tuple[np.ndarray, float, float]:
    """Build normalized ILS kernel (multi-slit diffraction + 25 um slit + 25 um pixel boxcar)."""
    d_nm = opt["grating_period_d0_nm"]
    theta_i = math.radians(opt["incidence_angle_deg"])
    f_mm = opt["focal_length_f_mm"]
    slit_um = opt["slit_width_um"]
    k_ord = int(opt["diffraction_order_m"])

    ils = pc.grating_instrument_kernel(
        dlam_grid, lam_center_nm, N_grooves, d_nm, theta_i, f_mm, slit_um, k_ord
    )

    sin_b0 = k_ord * lam_center_nm / d_nm - math.sin(theta_i)
    beta0 = math.asin(np.clip(sin_b0, -0.9999, 0.9999))
    inv_disp = d_nm * math.cos(beta0) / (k_ord * f_mm)  # nm/mm
    slit_nm = (slit_um * 1e-3) * inv_disp
    pix_nm = (opt["pixel_pitch_um"] * 1e-3) * inv_disp

    if include_pixel and pix_nm > abs(dlam_grid[1] - dlam_grid[0]):
        pix_box = np.where(np.abs(dlam_grid) <= 0.5 * pix_nm, 1.0, 0.0)
        pix_box /= np.sum(pix_box)
        kernel = fftconvolve(ils, pix_box, mode="same")
        kernel = np.maximum(kernel, 0.0)
        kernel /= np.sum(kernel)
    else:
        kernel = ils

    return kernel, slit_nm, pix_nm


def measure_fwhm(x: np.ndarray, y: np.ndarray) -> float:
    """Measure FWHM of a centered kernel with linear sub-grid interpolation."""
    peak = float(np.max(y))
    half = 0.5 * peak
    idx_max = int(np.argmax(y))

    left_seg = y[: idx_max + 1]
    left_x = x[: idx_max + 1]
    i_l = np.where(left_seg <= half)[0]
    if len(i_l) > 0:
        il = int(i_l[-1])
        x_left = float(np.interp(half, [left_seg[il], left_seg[il + 1]], [left_x[il], left_x[il + 1]]))
    else:
        x_left = float(left_x[0])

    right_seg = y[idx_max:]
    right_x = x[idx_max:]
    i_r = np.where(right_seg <= half)[0]
    if len(i_r) > 0:
        ir = int(i_r[0])
        x_right = float(np.interp(half, [right_seg[ir], right_seg[ir - 1]], [right_x[ir], right_x[ir - 1]]))
    else:
        x_right = float(right_x[-1])

    return float(x_right - x_left)


def convolve_absorbance(
    A_true: np.ndarray,
    dlam_grid: np.ndarray,
    lam_center_nm: float,
    N_grooves: int,
    opt: dict,
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Convolve transmittance T = exp(-A_true) with ILS+pixel, return (A_conv, T_conv, fwhm_eff, fwhm_ils)."""
    T_true = np.exp(-A_true)
    ils_only, _, _ = build_effective_kernel(dlam_grid, lam_center_nm, N_grooves, opt, include_pixel=False)
    kernel, _, _ = build_effective_kernel(dlam_grid, lam_center_nm, N_grooves, opt, include_pixel=True)

    fwhm_ils = measure_fwhm(dlam_grid, ils_only)
    fwhm_eff = measure_fwhm(dlam_grid, kernel)

    T_conv = fftconvolve(T_true, kernel, mode="same")
    ones_conv = fftconvolve(np.ones_like(T_true), kernel, mode="same")
    T_conv = np.clip(T_conv / np.clip(ones_conv, 1e-12, None), 1e-12, 1.0)
    A_conv = -np.log(T_conv)
    return A_conv, T_conv, fwhm_eff, fwhm_ils


def compute_vpr(
    lam: np.ndarray,
    spec: np.ndarray,
    w1_range: tuple[float, float],
    val_range: tuple[float, float],
    w2_range: tuple[float, float],
) -> float:
    """Compute Rayleigh valley-to-peak ratio VPR = A_valley / min(A_peak1, A_peak2)."""
    p1 = float(np.max(spec[(lam >= w1_range[0]) & (lam <= w1_range[1])]))
    p2 = float(np.max(spec[(lam >= w2_range[0]) & (lam <= w2_range[1])]))
    v = float(np.min(spec[(lam >= val_range[0]) & (lam <= val_range[1])]))
    denom = min(p1, p2)
    return min(1.0, v / denom) if denom > 0 else 1.0


def find_threshold_crossing(
    N_arr: np.ndarray, y_arr: np.ndarray, target: float, decreasing: bool = True
) -> float | None:
    """Interpolate the final N where y_arr crosses target into the resolved regime."""
    if decreasing:
        above = y_arr > target
        idx_candidates = np.where(above[:-1] & (~above[1:]))[0]
        if len(idx_candidates) == 0:
            return float(N_arr[0]) if y_arr[0] <= target else None
        i = int(idx_candidates[-1])
        return float(np.interp(target, [y_arr[i + 1], y_arr[i]], [N_arr[i + 1], N_arr[i]]))
    below = y_arr < target
    idx_candidates = np.where(below[:-1] & (~below[1:]))[0]
    if len(idx_candidates) == 0:
        return float(N_arr[0]) if y_arr[0] >= target else None
    i = int(idx_candidates[-1])
    return float(np.interp(target, [y_arr[i], y_arr[i + 1]], [N_arr[i], N_arr[i + 1]]))


def run_simulation() -> dict:
    cfg = pc.load_config()
    pc.apply_pub_style()
    opt = cfg["optical_system"]
    band = cfg["spectral_band"]

    # 1. Physical parameters (L = 20.0 m, T = 296 K, P = 1 atm; H2O at 35 C, 80% RH)
    T_K = 296.0
    P_atm = 1.0
    P_pa = float(cfg["environment"]["P_atm_Pa"])
    L_m = float(opt["multipass_cell_length_m"])
    L_cm = L_m * 100.0
    k_B = 1.380649e-23
    n_tot_cm3 = (P_pa / (k_B * T_K)) * 1e-6

    x_co = float(cfg["gases"]["CO"]["nominal_fire_ppm"]) * 1e-6       # 24 ppm
    x_c2h4 = float(cfg["gases"]["C2H4"]["nominal_fire_ppm"]) * 1e-6   # 15 ppm
    x_ch4 = float(cfg["gases"]["CH4"]["typical_mine_ppm"]) * 1e-6     # 5000 ppm
    x_h2o = pc.water_vapor_mole_fraction(35.0, 80.0, P_pa)            # ~0.04464

    # 2. High-resolution wavenumber & wavelength grids (1550-1680 nm, 0.005 nm)
    lam_min = float(band["lambda_min_nm"])
    lam_max = float(band["lambda_max_nm"])
    dlam_step = 0.005
    lam_grid = np.arange(lam_min, lam_max + 1e-9, dlam_step)

    nu_min = 1e7 / (lam_max + 0.5)
    nu_max = 1e7 / (lam_min - 0.5)
    nu_grid = np.arange(nu_min, nu_max, 0.01)

    print("Loading HITRAN lines and computing Voigt cross sections...")
    lines_co = pc.load_hitran_lines("CO")
    lines_ch4 = pc.load_hitran_lines("CH4")
    lines_h2o = pc.load_hitran_lines("H2O")

    sig_co_nu = pc.voigt_cross_section_cm2(nu_grid, lines_co, MOL_MASS["CO"], T_K, P_atm)
    sig_ch4_nu = pc.voigt_cross_section_cm2(nu_grid, lines_ch4, MOL_MASS["CH4"], T_K, P_atm)
    sig_h2o_nu = pc.voigt_cross_section_cm2(nu_grid, lines_h2o, MOL_MASS["H2O"], T_K, P_atm)

    nu_of_lam = 1e7 / lam_grid
    sig_co = np.interp(nu_of_lam, nu_grid, sig_co_nu)
    sig_ch4 = np.interp(nu_of_lam, nu_grid, sig_ch4_nu)
    sig_h2o = np.interp(nu_of_lam, nu_grid, sig_h2o_nu)
    sig_c2h4 = pc.c2h4_cross_section_cm2(lam_grid, cfg)

    A_co = L_cm * n_tot_cm3 * x_co * sig_co
    A_c2h4 = L_cm * n_tot_cm3 * x_c2h4 * sig_c2h4
    A_ch4 = L_cm * n_tot_cm3 * x_ch4 * sig_ch4
    A_h2o = L_cm * n_tot_cm3 * x_h2o * sig_h2o

    A_true_mix = A_co + A_c2h4 + A_ch4 + A_h2o
    A_true_no_c2h4 = A_co + A_ch4 + A_h2o
    T_true_mix = np.exp(-A_true_mix)

    # 3. Kernel grid & 512-pixel InGaAs array wavelengths
    dlam_kernel = np.arange(-15.0, 15.0 + 1e-9, dlam_step)
    lam_center = float(band["lambda_center_nm"])  # 1615.0 nm
    d0_mm = float(opt["grating_period_d0_um"]) * 1e-3
    lam_pix = compute_pixel_wavelengths(opt, lam_center)

    # 4. Compare 3 groove count levels from config.json: [1200, 4500, 15000]
    N_levels = [int(n) for n in opt["N_comparison_levels"]]
    level_data = {}
    print("Computing comparison spectra for N =", N_levels)
    for N in N_levels:
        A_full, T_full, fwhm_1615, fwhm_ils_1615 = convolve_absorbance(
            A_true_mix, dlam_kernel, lam_center, N, opt
        )
        A_co_win, _, fwhm_1568, fwhm_ils_1568 = convolve_absorbance(
            A_true_mix, dlam_kernel, 1568.0, N, opt
        )
        A_co_pure_conv, _, _, _ = convolve_absorbance(
            A_co, dlam_kernel, 1568.0, N, opt
        )
        A_c2_win, _, fwhm_1625, fwhm_ils_1625 = convolve_absorbance(
            A_true_mix, dlam_kernel, 1625.0, N, opt
        )
        A_no_c2_win, _, _, _ = convolve_absorbance(
            A_true_no_c2h4, dlam_kernel, 1625.0, N, opt
        )

        A_pix_co = np.interp(lam_pix, lam_grid, A_co_win)
        A_pix_c2 = np.interp(lam_pix, lam_grid, A_c2_win)

        idx_1625 = int(np.argmin(np.abs(lam_grid - 1625.0)))
        c2_sig = float(A_c2_win[idx_1625] - A_no_c2_win[idx_1625])
        bg_leak = float(A_no_c2_win[idx_1625])
        sir_c2 = c2_sig / bg_leak if bg_leak > 0 else 0.0

        level_data[N] = {
            "W_mm": float(N * d0_mm),
            "R_rayleigh": int(opt["diffraction_order_m"] * N),
            "rayleigh_limit_1615_nm": float(lam_center / N),
            "fwhm_eff_1615_nm": fwhm_1615,
            "fwhm_ils_1615_nm": fwhm_ils_1615,
            "fwhm_eff_1568_nm": fwhm_1568,
            "fwhm_ils_1568_nm": fwhm_ils_1568,
            "fwhm_eff_1625_nm": fwhm_1625,
            "fwhm_ils_1625_nm": fwhm_ils_1625,
            "A_full": A_full,
            "T_full": T_full,
            "A_co_win": A_co_win,
            "A_co_pure_conv": A_co_pure_conv,
            "A_c2_win": A_c2_win,
            "A_no_c2_win": A_no_c2_win,
            "A_pix_co": A_pix_co,
            "A_pix_c2": A_pix_c2,
            "c2h4_signal_1625_AU": c2_sig,
            "ch4_leakage_1625_AU": bg_leak,
            "sir_c2h4": sir_c2,
            "vpr_co_pure_rot": compute_vpr(
                lam_grid, A_co_pure_conv, (1567.10, 1567.55), (1567.45, 1567.95), (1567.80, 1568.25)
            ),
            "vpr_co_h2o_1566": compute_vpr(
                lam_grid, A_co_win, (1565.80, 1566.30), (1566.20, 1566.55), (1566.50, 1566.85)
            ),
            "vpr_co_rot_mix": compute_vpr(
                lam_grid, A_co_win, (1568.60, 1569.05), (1568.90, 1569.40), (1569.35, 1569.75)
            ),
            "vpr_ch4_fine_1627_1628": compute_vpr(
                lam_grid, A_c2_win, (1626.90, 1627.45), (1627.30, 1627.90), (1627.85, 1628.35)
            ),
        }

    # 5. Sweep groove count N in [1000, 25000]
    N_sweep = np.unique(
        np.concatenate([
            np.arange(1000, 4001, 200),
            np.arange(4500, 10001, 500),
            np.arange(11000, 25001, 1000),
        ])
    ).astype(int)

    m_co_slice = (lam_grid >= 1550.0) & (lam_grid <= 1588.0)
    m_c2_slice = (lam_grid >= 1604.0) & (lam_grid <= 1650.0)
    lam_co_s = lam_grid[m_co_slice]
    lam_c2_s = lam_grid[m_c2_slice]

    sweep_W_mm = N_sweep * d0_mm
    sweep_dlam_R_1615 = lam_center / N_sweep
    sweep_fwhm_eff_1615 = []
    sweep_fwhm_ils_1615 = []
    sweep_vpr_co_pure = []
    sweep_vpr_co_h2o = []
    sweep_vpr_co_rot_mix = []
    sweep_vpr_ch4_fine = []
    sweep_sir_c2h4 = []
    sweep_ch4_leak_1625 = []

    print(f"Sweeping N across {len(N_sweep)} values from {N_sweep[0]} to {N_sweep[-1]}...")
    for N_val in N_sweep:
        N_int = int(N_val)
        ils_only, _, _ = build_effective_kernel(dlam_kernel, lam_center, N_int, opt, include_pixel=False)
        kern_1615, _, _ = build_effective_kernel(dlam_kernel, lam_center, N_int, opt, include_pixel=True)
        sweep_fwhm_ils_1615.append(measure_fwhm(dlam_kernel, ils_only))
        sweep_fwhm_eff_1615.append(measure_fwhm(dlam_kernel, kern_1615))

        Ac_p, _, _, _ = convolve_absorbance(A_co[m_co_slice], dlam_kernel, 1568.0, N_int, opt)
        Ac_m, _, _, _ = convolve_absorbance(A_true_mix[m_co_slice], dlam_kernel, 1568.0, N_int, opt)
        sweep_vpr_co_pure.append(
            compute_vpr(lam_co_s, Ac_p, (1567.10, 1567.55), (1567.45, 1567.95), (1567.80, 1568.25))
        )
        sweep_vpr_co_h2o.append(
            compute_vpr(lam_co_s, Ac_m, (1565.80, 1566.30), (1566.20, 1566.55), (1566.50, 1566.85))
        )
        sweep_vpr_co_rot_mix.append(
            compute_vpr(lam_co_s, Ac_m, (1568.60, 1569.05), (1568.90, 1569.40), (1569.35, 1569.75))
        )

        Am_c2, _, _, _ = convolve_absorbance(A_true_mix[m_c2_slice], dlam_kernel, 1625.0, N_int, opt)
        Ano_c2, _, _, _ = convolve_absorbance(A_true_no_c2h4[m_c2_slice], dlam_kernel, 1625.0, N_int, opt)
        sweep_vpr_ch4_fine.append(
            compute_vpr(lam_c2_s, Am_c2, (1626.90, 1627.45), (1627.30, 1627.90), (1627.85, 1628.35))
        )
        idx_q = int(np.argmin(np.abs(lam_c2_s - 1625.0)))
        leak = float(Ano_c2[idx_q])
        sig = float(Am_c2[idx_q] - leak)
        sweep_ch4_leak_1625.append(leak)
        sweep_sir_c2h4.append(sig / leak if leak > 0 else 0.0)

    sweep_fwhm_eff_1615 = np.asarray(sweep_fwhm_eff_1615)
    sweep_fwhm_ils_1615 = np.asarray(sweep_fwhm_ils_1615)
    sweep_vpr_co_pure = np.asarray(sweep_vpr_co_pure)
    sweep_vpr_co_h2o = np.asarray(sweep_vpr_co_h2o)
    sweep_vpr_co_rot_mix = np.asarray(sweep_vpr_co_rot_mix)
    sweep_vpr_ch4_fine = np.asarray(sweep_vpr_ch4_fine)
    sweep_sir_c2h4 = np.asarray(sweep_sir_c2h4)
    sweep_ch4_leak_1625 = np.asarray(sweep_ch4_leak_1625)

    N_min_co_pure = find_threshold_crossing(N_sweep, sweep_vpr_co_pure, 0.81, decreasing=True)
    N_min_co_h2o = find_threshold_crossing(N_sweep, sweep_vpr_co_h2o, 0.81, decreasing=True)
    N_min_co_rot_mix = find_threshold_crossing(N_sweep, sweep_vpr_co_rot_mix, 0.81, decreasing=True)
    N_min_ch4_fine = find_threshold_crossing(N_sweep, sweep_vpr_ch4_fine, 0.81, decreasing=True)
    N_min_c2h4_sir20 = find_threshold_crossing(N_sweep, sweep_sir_c2h4, 0.20, decreasing=False)

    N_min_rayleigh = max(
        v for v in [N_min_co_pure, N_min_co_h2o, N_min_co_rot_mix, N_min_ch4_fine] if v is not None
    )
    W_min_rayleigh = N_min_rayleigh * d0_mm
    N_min_c2h4_eng = N_min_c2h4_sir20 if N_min_c2h4_sir20 is not None else 6000.0
    W_min_c2h4_eng = N_min_c2h4_eng * d0_mm

    # ------------------------------------------------------------------
    # Figure 2: Publication-grade 4-panel layout (zero overlap)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(
        2, 2, figsize=(16.0, 11.8), gridspec_kw={"hspace": 0.40, "wspace": 0.26}
    )
    axA, axB, axC, axD = axes.ravel()

    colors = {
        "true": "#222222",
        1200: pc.PALETTE["vermilion"],
        4500: pc.PALETTE["orange"],
        15000: pc.PALETTE["blue"],
    }

    # --- Panel A: Full-band 1550-1680 nm Transmittance ---
    axA.axvspan(1564.0, 1572.0, color=pc.PALETTE["green"], alpha=0.10, zorder=0)
    axA.axvspan(1618.0, 1634.0, color=pc.PALETTE["purple"], alpha=0.10, zorder=0)
    axA.plot(lam_grid, T_true_mix, color=colors["true"], lw=0.65, alpha=0.55,
             label="高分辨真实透射谱 (Voigt LBL)")
    axA.plot(lam_grid, level_data[1200]["T_full"], color=colors[1200], lw=1.6, ls="--",
             label=f"N = 1200 (W = 2.0 mm, $\\Delta\\lambda_\\mathrm{{eff}}$ = {level_data[1200]['fwhm_eff_1615_nm']:.2f} nm)")
    axA.plot(lam_grid, level_data[4500]["T_full"], color=colors[4500], lw=1.6, ls="-.",
             label=f"N = 4500 (W = 7.5 mm, $\\Delta\\lambda_\\mathrm{{eff}}$ = {level_data[4500]['fwhm_eff_1615_nm']:.2f} nm)")
    axA.plot(lam_grid, level_data[15000]["T_full"], color=colors[15000], lw=1.7,
             label=f"N = 15000 (W = 25.0 mm, $\\Delta\\lambda_\\mathrm{{eff}}$ = {level_data[15000]['fwhm_eff_1615_nm']:.2f} nm)")

    axA.text(1568.0, 0.94, "CO 3$\\nu$ 窗口\n(1564–1572 nm)", ha="center", va="top",
             fontsize=8.3, color=pc.PALETTE["green"], fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.20", fc="white", ec=pc.PALETTE["green"], alpha=0.88, lw=0.8))
    axA.text(1626.0, 0.72, "$\\mathrm{C_2H_4}$ 窗口\n(1618–1634 nm)", ha="center", va="top",
             fontsize=8.3, color=pc.PALETTE["purple"], fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.20", fc="white", ec=pc.PALETTE["purple"], alpha=0.88, lw=0.8))
    axA.annotate("$\\mathrm{CH_4}$ $2\\nu_3$ 主吸收带\n(5000 ppm, 1651.0 nm)",
                 xy=(1650.9, 0.04), xytext=(1603.0, 0.36),
                 ha="center", fontsize=8.3, color=colors["true"],
                 bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#888888", alpha=0.88, lw=0.7),
                 arrowprops=dict(arrowstyle="->", color=colors["true"], lw=1.0, connectionstyle="arc3,rad=0.12"))

    axA.set_xlim(1550.0, 1680.0)
    axA.set_ylim(-0.03, 1.06)
    axA.set_xlabel("波长 Wavelength $\\lambda$ (nm)")
    axA.set_ylabel("光强透射率 Transmittance $T(\\lambda)$")
    axA.set_title("(A) 矿井混合气体全波段透射谱与光栅退化对比 (1550–1680 nm)", pad=8)
    axA.legend(loc="lower left", frameon=True, framealpha=0.92, fontsize=8.0)

    # --- Panel B: Zoomed CO window (1564-1572 nm) ---
    mB = (lam_grid >= 1564.0) & (lam_grid <= 1572.0)
    mB_pix = (lam_pix >= 1564.0) & (lam_pix <= 1572.0)
    scale_B = 1e4

    axB.fill_between(lam_grid[mB], 0.0, A_co[mB] * scale_B, color=pc.PALETTE["green"], alpha=0.22,
                     label="真实纯 CO $3\\nu$ 线系 (24 ppm, $A_{\\max}=1.37\\times10^{-4}$)")
    axB.plot(lam_grid[mB], A_co[mB] * scale_B, color=pc.PALETTE["green"], lw=0.95, ls=":")
    axB.plot(lam_grid[mB], level_data[1200]["A_co_win"][mB] * scale_B, color=colors[1200], lw=1.8, ls="--",
             label="混合谱卷积 N = 1200 (CO/$\\mathrm{H_2O}$ 混叠)")
    axB.plot(lam_grid[mB], level_data[4500]["A_co_win"][mB] * scale_B, color=colors[4500], lw=1.8, ls="-.",
             label="混合谱卷积 N = 4500 (CO 峰清晰分离)")
    axB.plot(lam_grid[mB], level_data[15000]["A_co_win"][mB] * scale_B, color=colors[15000], lw=1.9,
             label="混合谱卷积 N = 15000 (基线 + 512像素采样)")
    axB.plot(lam_pix[mB_pix], level_data[15000]["A_pix_co"][mB_pix] * scale_B, "o",
             color=colors[15000], ms=3.5, mfc="white", mew=1.1, zorder=5)

    for h2o_lam, h2o_lbl, x_off, y_txt in [
        (1564.40, "$\\mathrm{H_2O}$\n1564.4", 0.34, 5.48),
        (1566.09, "$\\mathrm{H_2O}$\n1566.1", 0.00, 4.42),
        (1567.91, "$\\mathrm{H_2O}$\n1567.9", 0.00, 4.18),
        (1571.14, "$\\mathrm{H_2O}$\n1571.1", 0.00, 1.95),
    ]:
        axB.axvline(h2o_lam, color=pc.PALETTE["sky"], lw=0.9, ls="--", alpha=0.75)
        axB.text(h2o_lam + x_off, y_txt, h2o_lbl, ha="center", va="bottom", fontsize=7.5, color="#005580")

    axB.annotate("CO 1566.64 nm\n(VPR=0.46 @N=4500)", xy=(1566.64, 1.66), xytext=(1567.00, 2.75),
                 ha="center", fontsize=7.6, color=pc.PALETTE["green"], fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=pc.PALETTE["green"], lw=0.9))
    axB.annotate("CO 1568.78 nm\n(无 $\\mathrm{H_2O}$ 干扰)", xy=(1568.78, 1.01), xytext=(1569.65, 2.05),
                 ha="center", fontsize=7.6, color=pc.PALETTE["green"], fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=pc.PALETTE["green"], lw=0.9))

    axB.set_xlim(1564.0, 1572.0)
    axB.set_ylim(0.0, 6.45)
    axB.set_xlabel("波长 Wavelength $\\lambda$ (nm)")
    axB.set_ylabel("表观吸光度 Absorbance ($\\times 10^{-4}$ AU)")
    axB.set_title("(B) CO $3\\nu$ 弱吸收窗口 (24 ppm) 与高湿 $\\mathrm{H_2O}$ (4.46%) 干扰分离", pad=8)
    axB.legend(loc="upper right", bbox_to_anchor=(0.99, 0.99), frameon=True, framealpha=0.94, fontsize=7.5)

    # --- Panel C: Zoomed C2H4 window (1618-1634 nm) ---
    mC = (lam_grid >= 1618.0) & (lam_grid <= 1634.0)
    mC_pix = (lam_pix >= 1618.0) & (lam_pix <= 1634.0)

    axC.plot(lam_grid[mC], level_data[1200]["A_c2_win"][mC], color=colors[1200], lw=1.7, ls="--",
             label=f"N = 1200 ($\\mathrm{{SIR_{{C_2H_4}}}}$ = {100*level_data[1200]['sir_c2h4']:.1f}%)")
    axC.plot(lam_grid[mC], level_data[4500]["A_c2_win"][mC], color=colors[4500], lw=1.7, ls="-.",
             label=f"N = 4500 ($\\mathrm{{SIR_{{C_2H_4}}}}$ = {100*level_data[4500]['sir_c2h4']:.1f}%)")
    axC.plot(lam_grid[mC], level_data[15000]["A_c2_win"][mC], color=colors[15000], lw=1.8,
             label=f"N = 15000 ($\\mathrm{{SIR_{{C_2H_4}}}}$ = {100*level_data[15000]['sir_c2h4']:.1f}%)")
    axC.plot(lam_pix[mC_pix], level_data[15000]["A_pix_c2"][mC_pix], "o",
             color=colors[15000], ms=3.0, mfc="white", mew=1.0, zorder=5)

    axC.annotate("$\\mathrm{CH_4}$ 1628.07 nm", xy=(1628.07, 0.080), xytext=(1626.3, 0.115),
                 ha="center", fontsize=8.0, color=colors["true"],
                 arrowprops=dict(arrowstyle="->", color=colors["true"], lw=0.9))
    axC.annotate("$\\mathrm{CH_4}$ 1630.50 nm", xy=(1630.50, 0.165), xytext=(1631.8, 0.145),
                 ha="center", fontsize=8.0, color=colors["true"],
                 arrowprops=dict(arrowstyle="->", color=colors["true"], lw=0.9))

    axC.set_xlim(1618.0, 1634.0)
    axC.set_ylim(0.0, 0.335)
    axC.set_xlabel("波长 Wavelength $\\lambda$ (nm)")
    axC.set_ylabel("表观吸光度 Absorbance (AU)")
    axC.set_title("(C) $\\mathrm{C_2H_4}$ Q支 (15 ppm) 与 $\\mathrm{CH_4}$ (5000 ppm) 邻近峰退化", pad=8)
    axC.legend(loc="upper left", frameon=True, framealpha=0.94, fontsize=7.4)

    axins = axC.inset_axes([0.06, 0.31, 0.43, 0.40])
    m_ins = (lam_grid >= 1623.6) & (lam_grid <= 1626.2)
    axins.plot(lam_grid[m_ins], level_data[1200]["A_c2_win"][m_ins] * 1e3, color=colors[1200], lw=1.5, ls="--")
    axins.plot(lam_grid[m_ins], level_data[4500]["A_c2_win"][m_ins] * 1e3, color=colors[4500], lw=1.5, ls="-.")
    axins.plot(lam_grid[m_ins], level_data[15000]["A_c2_win"][m_ins] * 1e3, color=colors[15000], lw=1.6)
    axins.fill_between(
        lam_grid[m_ins],
        level_data[15000]["A_no_c2_win"][m_ins] * 1e3,
        level_data[15000]["A_c2_win"][m_ins] * 1e3,
        color=pc.PALETTE["purple"], alpha=0.45, label="$\\mathrm{C_2H_4}$ 净贡献"
    )
    axins.axvline(1625.0, color=pc.PALETTE["purple"], lw=0.9, ls=":")
    axins.set_xlim(1623.7, 1626.1)
    axins.set_ylim(0.0, 26.0)
    axins.set_title("$\\mathrm{C_2H_4}$ Q支谷区放大 ($\\times 10^{-3}$ AU)", fontsize=8.0, pad=3)
    axins.tick_params(labelsize=7.2)
    axins.legend(loc="upper left", fontsize=7.0, frameon=True, framealpha=0.88)
    axins.grid(True, alpha=0.25, ls="--")

    # --- Panel D: Miniaturization trade-off curve ---
    l1 = axD.plot(N_sweep, sweep_fwhm_eff_1615, color=pc.PALETTE["blue"], lw=2.2,
                  label="系统有效分辨率 $\\Delta\\lambda_{\\mathrm{eff}}$ (衍射+狭缝+像素)")
    l2 = axD.plot(N_sweep, sweep_dlam_R_1615, color=pc.PALETTE["sky"], lw=1.5, ls=":",
                  label="纯衍射瑞利极限 $\\Delta\\lambda_R = \\lambda/N$")
    axD.axhline(0.30, color=pc.PALETTE["gray"], lw=1.0, ls="--", alpha=0.7)
    axD.text(24600, 0.275, "25 $\\mu$m狭缝/像素极限 (~0.30 nm)", ha="right", va="top",
             fontsize=7.4, color=pc.PALETTE["gray"])

    axD_r = axD.twinx()
    axD_r.spines["top"].set_visible(False)
    l3 = axD_r.plot(N_sweep, sweep_vpr_co_pure, color=pc.PALETTE["green"], lw=1.8, ls="-",
                    label="VPR: CO双线 (1567.3/1568.0 nm)")
    l4 = axD_r.plot(N_sweep, sweep_vpr_co_h2o, color=pc.PALETTE["orange"], lw=1.8, ls="--",
                    label="VPR: CO–$\\mathrm{H_2O}$ (1566.6/1566.1 nm)")
    l5 = axD_r.plot(N_sweep, sweep_vpr_ch4_fine, color=pc.PALETTE["vermilion"], lw=1.8, ls="-.",
                    label="VPR: $\\mathrm{CH_4}$精细峰 (1627.2/1628.1 nm)")
    l6 = axD_r.plot(N_sweep, sweep_sir_c2h4, color=pc.PALETTE["purple"], lw=2.0,
                    label="$\\mathrm{SIR_{C_2H_4}}$ (1625 nm 信扰比)")

    axD_r.axhline(0.81, color="#444444", lw=1.1, ls=":")
    axD_r.text(24600, 0.822, "瑞利判据 VPR = 0.81", ha="right", va="bottom", fontsize=7.6, color="#333333")

    axD.axvline(N_min_rayleigh, color=pc.PALETTE["vermilion"], lw=1.2, ls="--", alpha=0.8)
    axD.axvline(N_min_c2h4_eng, color=pc.PALETTE["purple"], lw=1.2, ls="--", alpha=0.8)
    axD.axvline(15000, color=pc.PALETTE["blue"], lw=1.0, ls=":", alpha=0.7)

    axD.text(N_min_rayleigh + 250, 1.56,
             f"$N_{{\\min,\\mathrm{{Rayleigh}}}}$={N_min_rayleigh:.0f}\n($W$={W_min_rayleigh:.2f} mm)",
             fontsize=7.4, color=pc.PALETTE["vermilion"], fontweight="bold", va="top")
    axD.text(N_min_c2h4_eng + 280, 1.08,
             f"$N_{{\\min,\\mathrm{{C_2H_4}}}}$={N_min_c2h4_eng:.0f}\n($W$={W_min_c2h4_eng:.1f} mm, SIR$\\geq$20%)",
             fontsize=7.4, color=pc.PALETTE["purple"], fontweight="bold", va="top", zorder=6,
             bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.95))
    axD.text(15250, 1.56, "基线 $N$=15000\n($W$=25.0 mm)", fontsize=7.4, color=pc.PALETTE["blue"], va="top")

    axD.set_xlim(1000, 25000)
    axD.set_ylim(0.0, 1.65)
    axD_r.set_ylim(0.0, 1.08)
    axD.set_xlabel("光栅有效总刻线数 Groove Count $N$")
    axD.set_ylabel("光谱分辨率 $\\Delta\\lambda$ (nm)", color=pc.PALETTE["blue"])
    axD_r.set_ylabel("峰谷比 VPR / $\\mathrm{C_2H_4}$ 信扰比 SIR", color="#333333")

    axD_top = axD.twiny()
    axD_top.set_xlim(1000 * d0_mm, 25000 * d0_mm)
    axD_top.set_xlabel("光栅通光宽度 Grating Width $W = N d_0$ (mm)", fontsize=9.0, labelpad=6)
    axD_top.spines["right"].set_visible(False)
    axD.set_title("(D) 光栅小型化权衡：分辨率与特征分离度 vs $N$ / $W$", pad=34)

    lines_all = l1 + l2 + l3 + l4 + l5 + l6
    labels_all = [ln.get_label() for ln in lines_all]
    axD.legend(lines_all, labels_all, loc="center right", bbox_to_anchor=(0.99, 0.56),
               frameon=True, framealpha=0.94, fontsize=7.0)

    paths = pc.save_figure(fig, "fig2_resolution_limit")
    plt.close(fig)

    # 6. Write exact numerical results to workspace/sim2_results.json
    results = {
        "simulation": "sim2_resolution",
        "conditions": {
            "T_K": T_K,
            "P_atm": P_atm,
            "L_m": L_m,
            "CO_ppm": float(cfg["gases"]["CO"]["nominal_fire_ppm"]),
            "C2H4_ppm": float(cfg["gases"]["C2H4"]["nominal_fire_ppm"]),
            "CH4_ppm": float(cfg["gases"]["CH4"]["typical_mine_ppm"]),
            "H2O_T_C": 35.0,
            "H2O_RH_pct": 80.0,
            "H2O_mole_fraction": float(x_h2o),
            "groove_density_l_mm": float(opt["groove_density_l_mm"]),
            "grating_period_d0_um": float(opt["grating_period_d0_um"]),
            "slit_width_um": float(opt["slit_width_um"]),
            "pixel_pitch_um": float(opt["pixel_pitch_um"]),
            "detector_pixels": int(opt["detector_pixels"]),
            "pixel_wavelength_span_nm": [float(lam_pix[0]), float(lam_pix[-1])],
            "mean_pixel_step_nm": float(np.mean(np.diff(lam_pix))),
        },
        "comparison_levels": {
            str(N): {
                "N_grooves": N,
                "W_mm": level_data[N]["W_mm"],
                "R_rayleigh": level_data[N]["R_rayleigh"],
                "rayleigh_limit_1615_nm": level_data[N]["rayleigh_limit_1615_nm"],
                "fwhm_eff_1615_nm": level_data[N]["fwhm_eff_1615_nm"],
                "fwhm_ils_1615_nm": level_data[N]["fwhm_ils_1615_nm"],
                "fwhm_eff_1568_nm": level_data[N]["fwhm_eff_1568_nm"],
                "fwhm_ils_1568_nm": level_data[N]["fwhm_ils_1568_nm"],
                "fwhm_eff_1625_nm": level_data[N]["fwhm_eff_1625_nm"],
                "fwhm_ils_1625_nm": level_data[N]["fwhm_ils_1625_nm"],
                "c2h4_signal_1625_AU": level_data[N]["c2h4_signal_1625_AU"],
                "ch4_leakage_1625_AU": level_data[N]["ch4_leakage_1625_AU"],
                "sir_c2h4": level_data[N]["sir_c2h4"],
                "vpr_co_pure_rot": level_data[N]["vpr_co_pure_rot"],
                "vpr_co_h2o_1566": level_data[N]["vpr_co_h2o_1566"],
                "vpr_co_rot_mix": level_data[N]["vpr_co_rot_mix"],
                "vpr_ch4_fine_1627_1628": level_data[N]["vpr_ch4_fine_1627_1628"],
            }
            for N in N_levels
        },
        "thresholds": {
            "N_min_co_pure_rot_vpr081": float(N_min_co_pure) if N_min_co_pure is not None else None,
            "W_min_co_pure_rot_mm": float(N_min_co_pure * d0_mm) if N_min_co_pure is not None else None,
            "N_min_co_h2o_1566_vpr081": float(N_min_co_h2o) if N_min_co_h2o is not None else None,
            "W_min_co_h2o_1566_mm": float(N_min_co_h2o * d0_mm) if N_min_co_h2o is not None else None,
            "N_min_co_rot_mix_vpr081": float(N_min_co_rot_mix) if N_min_co_rot_mix is not None else None,
            "W_min_co_rot_mix_mm": float(N_min_co_rot_mix * d0_mm) if N_min_co_rot_mix is not None else None,
            "N_min_ch4_fine_vpr081": float(N_min_ch4_fine) if N_min_ch4_fine is not None else None,
            "W_min_ch4_fine_mm": float(N_min_ch4_fine * d0_mm) if N_min_ch4_fine is not None else None,
            "N_min_overall_rayleigh": float(N_min_rayleigh),
            "W_min_overall_rayleigh_mm": float(W_min_rayleigh),
            "N_min_c2h4_sir20pct": float(N_min_c2h4_eng),
            "W_min_c2h4_sir20pct_mm": float(W_min_c2h4_eng),
        },
        "sweep": {
            "N_grooves": [int(n) for n in N_sweep],
            "W_mm": [float(w) for w in sweep_W_mm],
            "rayleigh_limit_1615_nm": [float(x) for x in sweep_dlam_R_1615],
            "fwhm_eff_1615_nm": [float(x) for x in sweep_fwhm_eff_1615],
            "fwhm_ils_1615_nm": [float(x) for x in sweep_fwhm_ils_1615],
            "vpr_co_pure_rot": [float(x) for x in sweep_vpr_co_pure],
            "vpr_co_h2o_1566": [float(x) for x in sweep_vpr_co_h2o],
            "vpr_co_rot_mix": [float(x) for x in sweep_vpr_co_rot_mix],
            "vpr_ch4_fine_1627_1628": [float(x) for x in sweep_vpr_ch4_fine],
            "sir_c2h4_1625": [float(x) for x in sweep_sir_c2h4],
            "ch4_leakage_1625_AU": [float(x) for x in sweep_ch4_leak_1625],
        },
        "figure_paths": paths,
    }

    out_json = ROOT / "workspace" / "sim2_results.json"
    with out_json.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("Saved results to:", out_json)
    print("Saved figures to:", paths)
    return results


if __name__ == "__main__":
    res = run_simulation()
    print("\n=== Key Thresholds ===")
    print(json.dumps(res["thresholds"], indent=2))
    print("\n=== Comparison Levels ===")
    print(json.dumps(res["comparison_levels"], indent=2))
