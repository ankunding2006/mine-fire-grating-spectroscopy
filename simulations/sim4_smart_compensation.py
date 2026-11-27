"""Sim 4: End-to-End Closed-Loop Underground Mine Simulation & Physics-Driven Compensation.

Combines:
1. Forward Physical Spectrum (L = 20.0 m multipass cell):
   - Temperature-dependent HITRAN2020/2024 Voigt cross-sections (CO, CH4, H2O)
     + C2H4 nu5+nu9 P/Q/R band + H2O NIR wing continuum under harsh mine conditions
     (nominal stress case: T = 55.0 C, RH = 90.0%, CH4 = 5000 ppm, CO = 24.0 ppm, C2H4 = 15.0 ppm).
2. Instrument Distortion & Thermal/Humidity Drift:
   - N = 15000 (600 lines/mm, 25 um slit) crossed Czerny-Turner grating ILS convolution.
   - Coupled Ciddor (1996) moist-air refractive index + N-BK7 substrate CTE (7.1e-6 K^-1)
     thermal drift across the 512-pixel InGaAs linear array (Delta T = +35 C, RH: 40% -> 90%).
   - Detector Gaussian absorbance noise: single-scan sigma_A0 = 1.5e-5 and 25-frame coherent
     average (1 Hz mine monitor) sigma_A = 3.0e-6.
3. Physics-Driven Intelligent Compensation & Spectral Unmixing:
   - Step A: Closed-loop inversion of n_air(T,RH,P)*d0*[1+alpha_g*(T-T0)]*(sin(theta_i)+sin(theta_k)) = k*lam
     to map every pixel p to exact true vacuum wavelength lam_true(p).
   - Step B: Temperature-adaptive, ILS-convolved physical basis NNLS unmixing
     (CO, C2H4, CH4, H2O Voigt, H2O NIR wing, broadband baseline) evaluated at lam_true(p)
     to avoid spline aliasing on Nyquist-sampled Voigt peaks, plus 2nd-derivative verification.
4. Quantitative BEFORE vs AFTER comparison across nominal benchmark, 24-scenario x 5-MC test
   matrix (n=120), and 300-trial Monte Carlo benchmarks at both noise levels.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import nnls
from scipy.signal import savgol_filter
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

sys.path.insert(0, str(Path(__file__).resolve().parent))
import physics_core as pc


def solve_pixel_wavelengths(
    t_c: float,
    rh_pct: float,
    p_pa: float,
    alpha_g: float,
    cfg: dict,
) -> np.ndarray:
    """Invert coupled Ciddor (1996) + substrate CTE grating equation for all 512 pixels."""
    opt = cfg["optical_system"]
    env = cfg["environment"]
    d0 = opt["grating_period_d0_nm"]
    k_ord = opt["diffraction_order_m"]
    theta_i = math.radians(opt["incidence_angle_deg"])
    f_mm = opt["focal_length_f_mm"]
    n_pix = opt["detector_pixels"]
    pitch_mm = opt["pixel_pitch_um"] * 1e-3
    lam0 = cfg["spectral_band"]["lambda_center_nm"]

    T0 = env["T_ref_C"]
    RH0 = env["RH_ref_pct"]
    P0 = env["P_atm_Pa"]
    xc = env["CO2_ppm"]

    n0_c = pc.ciddor_refractive_index(lam0 * 1e-3, T0, P0, RH0, xc)
    sin_beta0 = k_ord * lam0 / (n0_c * d0) - math.sin(theta_i)
    beta0 = math.asin(float(np.clip(sin_beta0, -0.9999, 0.9999)))

    x_p = (np.arange(n_pix, dtype=float) - 0.5 * (n_pix - 1)) * pitch_mm
    theta_k = beta0 + np.arctan(x_p / f_mm)

    d_T = d0 * (1.0 + alpha_g * (t_c - T0))
    geom_term = d_T * (math.sin(theta_i) + np.sin(theta_k)) / k_ord

    lam_nm = geom_term.copy()
    for _ in range(6):
        n_air = pc.ciddor_refractive_index(lam_nm * 1e-3, t_c, p_pa, rh_pct, xc)
        lam_nm = n_air * geom_term
    return lam_nm


def build_ils_kernel(lam_fine: np.ndarray, cfg: dict) -> np.ndarray:
    """Build baseline N=15000 (600 l/mm, 25 um slit) grating ILS kernel."""
    opt = cfg["optical_system"]
    dlam = float(lam_fine[1] - lam_fine[0])
    dlam_k = np.arange(-3.0, 3.0 + 0.5 * dlam, dlam)
    return pc.grating_instrument_kernel(
        dlam_grid=dlam_k,
        lam_center_nm=cfg["spectral_band"]["lambda_center_nm"],
        N_grooves=opt["baseline_grooves_N"],
        d_nm=opt["grating_period_d0_nm"],
        theta_i_rad=math.radians(opt["incidence_angle_deg"]),
        f_mm=opt["focal_length_f_mm"],
        slit_width_um=opt["slit_width_um"],
        k_order=opt["diffraction_order_m"],
    )


def compute_temperature_basis(
    t_c: float,
    p_pa: float,
    nu_grid: np.ndarray,
    lam_fine: np.ndarray,
    ils: np.ndarray,
    hitran_tables: dict[str, dict[str, np.ndarray]],
    cfg: dict,
) -> dict[str, np.ndarray]:
    """Compute temperature-exact ILS-convolved unit absorption bases on lam_fine."""
    T_K = t_c + 273.15
    P_atm = p_pa / 101325.0
    L_cm = cfg["optical_system"]["multipass_cell_length_m"] * 100.0
    n_tot = (p_pa / (1.380649e-23 * T_K)) * 1e-6
    lam_nu = 1e7 / nu_grid

    def _voigt_unit(gas: str, mol_mass_g: float) -> np.ndarray:
        sig_nu = pc.voigt_cross_section_cm2(
            nu_grid, hitran_tables[gas], mol_mass_g, T_K=T_K, P_atm=P_atm
        )
        sig_lam = np.interp(lam_fine, lam_nu[::-1], sig_nu[::-1])
        a_1ppm = n_tot * 1e-6 * sig_lam * L_cm
        return np.convolve(a_1ppm, ils, mode="same")

    b_co = _voigt_unit("CO", 28.0101)
    b_ch4 = _voigt_unit("CH4", 16.0425)
    b_h2o = _voigt_unit("H2O", 18.0153)

    sig_c2h4 = pc.c2h4_cross_section_cm2(lam_fine, cfg)
    b_c2h4 = np.convolve(n_tot * 1e-6 * sig_c2h4 * L_cm, ils, mode="same")

    a_wing_unit = pc.h2o_nir_wing_absorbance_coeff(lam_fine, x_w=1.0, P_atm=P_atm, T_K=T_K) * L_cm
    b_wing = np.convolve(a_wing_unit, ils, mode="same")

    return {
        "CO": b_co,
        "C2H4": b_c2h4,
        "CH4": b_ch4,
        "H2O": b_h2o,
        "H2O_wing": b_wing,
    }


def assemble_basis_matrix(
    basis_fine: dict[str, np.ndarray],
    lam_fine: np.ndarray,
    lam_grid: np.ndarray,
    include_poly: bool = True,
) -> np.ndarray:
    """Sample high-res ILS-convolved physical basis onto detector pixel wavelengths."""
    cols = [
        np.interp(lam_grid, lam_fine, basis_fine["CO"]),
        np.interp(lam_grid, lam_fine, basis_fine["C2H4"]),
        np.interp(lam_grid, lam_fine, basis_fine["CH4"]),
        np.interp(lam_grid, lam_fine, basis_fine["H2O"]),
        np.interp(lam_grid, lam_fine, basis_fine["H2O_wing"]),
    ]
    if include_poly:
        z = (lam_grid - 1615.0) / 65.0
        ones = np.ones_like(z)
        cols.extend([ones, -ones, z, -z])
    return np.column_stack(cols)


def simulate_detector_spectrum(
    co_ppm: float,
    c2h4_ppm: float,
    ch4_ppm: float,
    t_c: float,
    rh_pct: float,
    p_pa: float,
    alpha_g: float,
    basis_fine: dict[str, np.ndarray],
    lam_fine: np.ndarray,
    cfg: dict,
    sigma_a: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Generate forward noisy absorbance spectrum sampled on thermally drifted pixel wavelengths."""
    lam_true = solve_pixel_wavelengths(t_c, rh_pct, p_pa, alpha_g, cfg)
    x_w = pc.water_vapor_mole_fraction(t_c, rh_pct, p_pa)
    a_fine_clean = (
        co_ppm * basis_fine["CO"]
        + c2h4_ppm * basis_fine["C2H4"]
        + ch4_ppm * basis_fine["CH4"]
        + (x_w * 1e6) * basis_fine["H2O"]
        + x_w * basis_fine["H2O_wing"]
    )
    a_clean = np.interp(lam_true, lam_fine, a_fine_clean)
    a_noisy = a_clean + rng.normal(0.0, sigma_a, size=len(lam_true))
    return lam_true, a_clean, a_noisy, x_w


def retrieve_before_fixed_peak(
    a_meas: np.ndarray,
    lam_cal: np.ndarray,
    M_ref: np.ndarray,
) -> tuple[float, float]:
    """Uncompensated fixed-pixel single-peak Beer-Lambert retrieval with local side-band baseline."""
    p_co = int(np.argmin(np.abs(lam_cal - 1568.037)))
    p_c2h4 = int(np.argmin(np.abs(lam_cal - 1625.000)))
    co_bg = 0.5 * (a_meas[p_co - 3] + a_meas[p_co + 3])
    c2h4_bg = 0.5 * (a_meas[p_c2h4 - 12] + a_meas[p_c2h4 + 12])
    co_est = (a_meas[p_co] - co_bg) / M_ref[p_co, 0]
    c2h4_est = (a_meas[p_c2h4] - c2h4_bg) / M_ref[p_c2h4, 1]
    return float(max(0.0, co_est)), float(max(0.0, c2h4_est))


def retrieve_before_uncomp_nnls(a_meas: np.ndarray, M_ref: np.ndarray) -> tuple[float, float, float]:
    """Uncompensated NNLS using fixed (T0, RH0) reference basis without drift recalibration."""
    coef, _ = nnls(M_ref, a_meas)
    return float(coef[0]), float(coef[1]), float(coef[2])


def retrieve_after_smart_compensation(
    a_meas: np.ndarray,
    t_c: float,
    rh_pct: float,
    p_pa: float,
    alpha_g: float,
    basis_fine: dict[str, np.ndarray],
    lam_fine: np.ndarray,
    cfg: dict,
) -> dict:
    """Step A + Step B + 2nd-derivative verification closed-loop algorithm."""
    lam_true = solve_pixel_wavelengths(t_c, rh_pct, p_pa, alpha_g, cfg)
    M_true = assemble_basis_matrix(basis_fine, lam_fine, lam_true, include_poly=True)
    coef, _ = nnls(M_true, a_meas)
    a_fit = M_true @ coef

    comp_co = coef[0] * M_true[:, 0]
    comp_c2h4 = coef[1] * M_true[:, 1]
    comp_ch4 = coef[2] * M_true[:, 2]
    comp_h2o = coef[3] * M_true[:, 3]
    comp_wing = coef[4] * M_true[:, 4]
    comp_poly = M_true[:, 5:] @ coef[5:]

    a_iso_co = a_meas - (comp_c2h4 + comp_ch4 + comp_h2o + comp_wing + comp_poly)
    a_iso_c2h4 = a_meas - (comp_co + comp_ch4 + comp_h2o + comp_wing + comp_poly)

    win_co = (lam_true >= 1560.0) & (lam_true <= 1576.0)
    win_c2h4 = (lam_true >= 1612.0) & (lam_true <= 1640.0)
    d2_iso_co = savgol_filter(a_iso_co[win_co], window_length=7, polyorder=2, deriv=2)
    d2_ref_co = savgol_filter(M_true[win_co, 0], window_length=7, polyorder=2, deriv=2)
    d2_iso_c2h4 = savgol_filter(a_iso_c2h4[win_c2h4], window_length=9, polyorder=2, deriv=2)
    d2_ref_c2h4 = savgol_filter(M_true[win_c2h4, 1], window_length=9, polyorder=2, deriv=2)

    corr_co_d2 = float(np.corrcoef(d2_iso_co, d2_ref_co)[0, 1]) if np.std(d2_iso_co) > 0 else 0.0
    corr_c2h4_d2 = float(np.corrcoef(d2_iso_c2h4, d2_ref_c2h4)[0, 1]) if np.std(d2_iso_c2h4) > 0 else 0.0

    return {
        "lam_true": lam_true,
        "co_ppm": float(coef[0]),
        "c2h4_ppm": float(coef[1]),
        "ch4_ppm": float(coef[2]),
        "h2o_ppm": float(coef[3]),
        "h2o_wing_xw": float(coef[4]),
        "a_fit": a_fit,
        "comp_co": comp_co,
        "comp_c2h4": comp_c2h4,
        "comp_ch4": comp_ch4,
        "comp_h2o_total": comp_h2o + comp_wing,
        "comp_poly": comp_poly,
        "a_iso_co": a_iso_co,
        "a_iso_c2h4": a_iso_c2h4,
        "corr_co_d2": corr_co_d2,
        "corr_c2h4_d2": corr_c2h4_d2,
    }


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, threshold: float) -> dict:
    """Compute RMSE, MAE, R2, relative error, and alarm classification rates."""
    err = y_pred - y_true
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    ss_res = float(np.sum(err ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0
    pos_mask = y_true > 0.0
    rel_err_pct = float(np.mean(np.abs(err[pos_mask]) / y_true[pos_mask]) * 100.0) if np.any(pos_mask) else 0.0

    safe_mask = y_true < threshold
    alarm_mask = y_true >= threshold
    fa_rate = float(np.mean(y_pred[safe_mask] >= threshold) * 100.0) if np.any(safe_mask) else 0.0
    ma_rate = float(np.mean(y_pred[alarm_mask] < threshold) * 100.0) if np.any(alarm_mask) else 0.0
    return {
        "rmse_ppm": rmse,
        "mae_ppm": mae,
        "r2": r2,
        "mean_rel_err_pct": rel_err_pct,
        "false_alarm_rate_pct": fa_rate,
        "missed_alarm_rate_pct": ma_rate,
        "n_safe": int(np.sum(safe_mask)),
        "n_alarm": int(np.sum(alarm_mask)),
    }


def run_matrix_evaluation(
    scenarios: list[tuple[float, float, float, float, float]],
    n_mc_per_sc: int,
    sigma_a: float,
    alpha_nbk7: float,
    P0: float,
    lam_cal: np.ndarray,
    M_ref: np.ndarray,
    basis_cache: dict[float, dict[str, np.ndarray]],
    lam_fine: np.ndarray,
    cfg: dict,
    rng: np.random.Generator,
) -> tuple[list[dict], dict]:
    """Run BEFORE vs AFTER retrieval over the full multi-condition mine matrix."""
    records = []
    for s_idx, (tc, rh, ch4, co, c2h4) in enumerate(scenarios):
        for m_idx in range(n_mc_per_sc):
            _, _, y_m, _ = simulate_detector_spectrum(
                co, c2h4, ch4, tc, rh, P0, alpha_nbk7,
                basis_cache[tc], lam_fine, cfg, sigma_a, rng
            )
            bp_co, bp_c2 = retrieve_before_fixed_peak(y_m, lam_cal, M_ref)
            bn_co, bn_c2, _ = retrieve_before_uncomp_nnls(y_m, M_ref)
            af = retrieve_after_smart_compensation(
                y_m, tc, rh, P0, alpha_nbk7, basis_cache[tc], lam_fine, cfg
            )
            records.append({
                "scenario_id": s_idx,
                "mc_id": m_idx,
                "T_C": tc, "RH_pct": rh, "CH4_ppm": ch4,
                "CO_true": co, "C2H4_true": c2h4,
                "CO_before_peak": bp_co, "C2H4_before_peak": bp_c2,
                "CO_before_nnls": bn_co, "C2H4_before_nnls": bn_c2,
                "CO_after": af["co_ppm"], "C2H4_after": af["c2h4_ppm"],
                "CH4_after": af["ch4_ppm"],
                "corr_co_d2": af["corr_co_d2"], "corr_c2h4_d2": af["corr_c2h4_d2"],
            })

    co_true_arr = np.array([r["CO_true"] for r in records])
    c2_true_arr = np.array([r["C2H4_true"] for r in records])
    co_bp_arr = np.array([r["CO_before_peak"] for r in records])
    c2_bp_arr = np.array([r["C2H4_before_peak"] for r in records])
    co_bn_arr = np.array([r["CO_before_nnls"] for r in records])
    c2_bn_arr = np.array([r["C2H4_before_nnls"] for r in records])
    co_af_arr = np.array([r["CO_after"] for r in records])
    c2_af_arr = np.array([r["C2H4_after"] for r in records])

    co_th = cfg["gases"]["CO"]["alarm_threshold_ppm"]
    c2_th = cfg["gases"]["C2H4"]["alarm_threshold_ppm"]

    m_co_bp = compute_metrics(co_true_arr, co_bp_arr, co_th)
    m_co_bn = compute_metrics(co_true_arr, co_bn_arr, co_th)
    m_co_af = compute_metrics(co_true_arr, co_af_arr, co_th)

    m_c2_bp = compute_metrics(c2_true_arr, c2_bp_arr, c2_th)
    m_c2_bn = compute_metrics(c2_true_arr, c2_bn_arr, c2_th)
    m_c2_af = compute_metrics(c2_true_arr, c2_af_arr, c2_th)

    metrics = {
        "n_scenarios": len(scenarios),
        "n_mc_per_scenario": n_mc_per_sc,
        "total_samples": len(records),
        "sigma_a": sigma_a,
        "CO_threshold_ppm": co_th,
        "C2H4_threshold_ppm": c2_th,
        "CO": {
            "before_fixed_peak": m_co_bp,
            "before_uncomp_nnls": m_co_bn,
            "after_smart_compensation": m_co_af,
            "rmse_reduction_vs_fixed_peak_pct": float((1.0 - m_co_af["rmse_ppm"] / m_co_bp["rmse_ppm"]) * 100.0),
            "rmse_reduction_vs_uncomp_nnls_pct": float((1.0 - m_co_af["rmse_ppm"] / m_co_bn["rmse_ppm"]) * 100.0),
        },
        "C2H4": {
            "before_fixed_peak": m_c2_bp,
            "before_uncomp_nnls": m_c2_bn,
            "after_smart_compensation": m_c2_af,
            "rmse_reduction_vs_fixed_peak_pct": float((1.0 - m_c2_af["rmse_ppm"] / m_c2_bp["rmse_ppm"]) * 100.0),
            "rmse_reduction_vs_uncomp_nnls_pct": float((1.0 - m_c2_af["rmse_ppm"] / m_c2_bn["rmse_ppm"]) * 100.0),
        },
    }
    return records, metrics


def main() -> None:
    cfg = pc.load_config()
    pc.apply_pub_style()

    env = cfg["environment"]
    T0, RH0, P0 = env["T_ref_C"], env["RH_ref_pct"], env["P_atm_Pa"]
    alpha_nbk7 = cfg["substrates_cte_per_K"]["N_BK7"]["cte"]

    nu_grid = np.linspace(5930.0, 6480.0, 110001)
    lam_fine = np.arange(1535.0, 1692.0, 0.005)
    ils = build_ils_kernel(lam_fine, cfg)

    print("Loading HITRAN line tables (CO, CH4, H2O)...")
    hitran_tables = {g: pc.load_hitran_lines(g) for g in ("CO", "CH4", "H2O")}

    temps_test = [20.0, 30.0, 40.0, 50.0, 55.0, 60.0]
    basis_cache: dict[float, dict[str, np.ndarray]] = {}
    for t_c in temps_test:
        print(f"Precomputing Voigt + ILS basis at T = {t_c:.1f} C...")
        basis_cache[t_c] = compute_temperature_basis(
            t_c, P0, nu_grid, lam_fine, ils, hitran_tables, cfg
        )

    lam_cal = solve_pixel_wavelengths(T0, RH0, P0, alpha_nbk7, cfg)
    M_ref = assemble_basis_matrix(basis_cache[T0], lam_fine, lam_cal, include_poly=True)

    sigma_a_single = 1.5e-5
    n_avg = 25
    sigma_a_avg = sigma_a_single / math.sqrt(n_avg)  # 3.0e-6 (1 Hz 25-scan avg)
    rng = np.random.default_rng(20250424)

    # 1. Nominal Harsh Mine Benchmark Case (55 C, 90% RH, 5000 ppm CH4, 24 ppm CO, 15 ppm C2H4)
    nom_T, nom_RH = 55.0, 90.0
    nom_CO, nom_C2H4, nom_CH4 = 24.0, 15.0, 5000.0
    lam_nom, a_nom_clean, a_nom_meas, xw_nom = simulate_detector_spectrum(
        nom_CO, nom_C2H4, nom_CH4, nom_T, nom_RH, P0, alpha_nbk7,
        basis_cache[nom_T], lam_fine, cfg, sigma_a_avg, rng
    )
    shift_co_nm = float(np.interp(1568.037, lam_cal, lam_nom - lam_cal))
    shift_c2h4_nm = float(np.interp(1625.000, lam_cal, lam_nom - lam_cal))

    nom_b_peak_co, nom_b_peak_c2h4 = retrieve_before_fixed_peak(a_nom_meas, lam_cal, M_ref)
    nom_b_nnls_co, nom_b_nnls_c2h4, nom_b_nnls_ch4 = retrieve_before_uncomp_nnls(a_nom_meas, M_ref)
    nom_after = retrieve_after_smart_compensation(
        a_nom_meas, nom_T, nom_RH, P0, alpha_nbk7, basis_cache[nom_T], lam_fine, cfg
    )

    # Monte Carlo on Nominal Benchmark (300 trials at BOTH noise levels)
    mc_summary = {}
    for label, sig_val in [("averaged_25x_3e-6", sigma_a_avg), ("single_scan_1.5e-5", sigma_a_single)]:
        mc_co_after, mc_c2h4_after = [], []
        mc_co_b_peak, mc_c2h4_b_peak = [], []
        mc_co_b_nnls, mc_c2h4_b_nnls = [], []
        for _ in range(300):
            y_mc = a_nom_clean + rng.normal(0.0, sig_val, size=len(lam_nom))
            bp_co, bp_c2 = retrieve_before_fixed_peak(y_mc, lam_cal, M_ref)
            bn_co, bn_c2, _ = retrieve_before_uncomp_nnls(y_mc, M_ref)
            af = retrieve_after_smart_compensation(
                y_mc, nom_T, nom_RH, P0, alpha_nbk7, basis_cache[nom_T], lam_fine, cfg
            )
            mc_co_b_peak.append(bp_co); mc_c2h4_b_peak.append(bp_c2)
            mc_co_b_nnls.append(bn_co); mc_c2h4_b_nnls.append(bn_c2)
            mc_co_after.append(af["co_ppm"]); mc_c2h4_after.append(af["c2h4_ppm"])
        mc_summary[label] = {
            "sigma_a": sig_val,
            "co_before_peak_mean_ppm": float(np.mean(mc_co_b_peak)),
            "co_before_nnls_mean_ppm": float(np.mean(mc_co_b_nnls)),
            "co_after_mean_ppm": float(np.mean(mc_co_after)),
            "co_after_rmse_ppm": float(np.sqrt(np.mean((np.array(mc_co_after) - nom_CO) ** 2))),
            "c2h4_before_peak_mean_ppm": float(np.mean(mc_c2h4_b_peak)),
            "c2h4_before_nnls_mean_ppm": float(np.mean(mc_c2h4_b_nnls)),
            "c2h4_after_mean_ppm": float(np.mean(mc_c2h4_after)),
            "c2h4_after_rmse_ppm": float(np.sqrt(np.mean((np.array(mc_c2h4_after) - nom_C2H4) ** 2))),
        }

    # 2. Multi-Condition Harsh Mine Test Matrix (24 scenarios x 5 MC = 120 runs)
    scenarios = [
        (20.0, 40.0, 1000.0,  0.0,  0.0),
        (20.0, 60.0, 3000.0, 12.0,  4.0),
        (30.0, 60.0, 2000.0,  0.0,  2.0),
        (30.0, 75.0, 5000.0, 16.0,  6.0),
        (30.0, 85.0, 5000.0, 30.0, 14.0),
        (30.0, 90.0, 8000.0, 45.0, 22.0),
        (40.0, 60.0, 3000.0,  8.0,  0.0),
        (40.0, 75.0, 5000.0, 18.0,  7.0),
        (40.0, 85.0, 5000.0, 28.0, 12.0),
        (40.0, 90.0, 7500.0, 55.0, 28.0),
        (50.0, 75.0, 3000.0,  5.0,  3.0),
        (50.0, 85.0, 5000.0, 15.0,  6.0),
        (50.0, 90.0, 5000.0, 32.0, 16.0),
        (50.0, 95.0, 8000.0, 65.0, 32.0),
        (55.0, 75.0, 3000.0,  0.0,  4.0),
        (55.0, 85.0, 5000.0, 14.0,  5.0),
        (55.0, 90.0, 5000.0, 24.0, 15.0),
        (55.0, 90.0, 5000.0, 36.0, 20.0),
        (55.0, 95.0, 10000.0, 75.0, 38.0),
        (60.0, 80.0, 5000.0, 10.0,  3.0),
        (60.0, 90.0, 5000.0, 30.0, 13.0),
        (60.0, 90.0, 7500.0, 50.0, 25.0),
        (60.0, 95.0, 10000.0, 16.0, 6.0),
        (60.0, 95.0, 10000.0, 85.0, 44.0),
    ]

    records, matrix_avg = run_matrix_evaluation(
        scenarios, 5, sigma_a_avg, alpha_nbk7, P0, lam_cal, M_ref, basis_cache, lam_fine, cfg, rng
    )
    _, matrix_single = run_matrix_evaluation(
        scenarios, 5, sigma_a_single, alpha_nbk7, P0, lam_cal, M_ref, basis_cache, lam_fine, cfg, rng
    )

    co_true_arr = np.array([r["CO_true"] for r in records])
    c2_true_arr = np.array([r["C2H4_true"] for r in records])
    co_bp_arr = np.array([r["CO_before_peak"] for r in records])
    c2_bp_arr = np.array([r["C2H4_before_peak"] for r in records])
    co_bn_arr = np.array([r["CO_before_nnls"] for r in records])
    c2_bn_arr = np.array([r["C2H4_before_nnls"] for r in records])
    co_af_arr = np.array([r["CO_after"] for r in records])
    c2_af_arr = np.array([r["C2H4_after"] for r in records])

    co_th = matrix_avg["CO_threshold_ppm"]
    c2_th = matrix_avg["C2H4_threshold_ppm"]
    m_co_bp = matrix_avg["CO"]["before_fixed_peak"]
    m_co_bn = matrix_avg["CO"]["before_uncomp_nnls"]
    m_co_af = matrix_avg["CO"]["after_smart_compensation"]
    m_c2_bp = matrix_avg["C2H4"]["before_fixed_peak"]
    m_c2_bn = matrix_avg["C2H4"]["before_uncomp_nnls"]
    m_c2_af = matrix_avg["C2H4"]["after_smart_compensation"]
    co_red_vs_peak = matrix_avg["CO"]["rmse_reduction_vs_fixed_peak_pct"]
    co_red_vs_nnls = matrix_avg["CO"]["rmse_reduction_vs_uncomp_nnls_pct"]
    c2_red_vs_peak = matrix_avg["C2H4"]["rmse_reduction_vs_fixed_peak_pct"]
    c2_red_vs_nnls = matrix_avg["C2H4"]["rmse_reduction_vs_uncomp_nnls_pct"]

    # 3. Publication-Grade Figure 5 (fig5_smart_compensation)
    P = pc.PALETTE
    fig, axes = plt.subplots(2, 2, figsize=(13.8, 10.2))
    fig.subplots_adjust(hspace=0.38, wspace=0.25, top=0.91)

    # Panel (a): CO Window (1560-1576 nm)
    ax = axes[0, 0]
    w_co_cal = (lam_cal >= 1560.0) & (lam_cal <= 1576.0)
    w_co_true = (lam_nom >= 1560.0) & (lam_nom <= 1576.0)

    ax.plot(lam_cal[w_co_cal], a_nom_meas[w_co_cal] * 1e3, color=P["gray"], ls="--", lw=1.2, alpha=0.85,
            label=f"未校准实测谱 (按20°C网格, 漂移+{shift_co_nm:.2f} nm)")
    ax.plot(lam_nom[w_co_true], a_nom_meas[w_co_true] * 1e3, color=P["navy"], lw=1.5,
            label="物理重定标实测谱 ($\\lambda_{\\mathrm{true}}$)")
    ax.plot(lam_nom[w_co_true], nom_after["a_fit"][w_co_true] * 1e3, color=P["vermilion"], ls=":", lw=1.6,
            label="NNLS 全模型重构")
    ax.plot(lam_nom[w_co_true], nom_after["comp_h2o_total"][w_co_true] * 1e3, color=P["sky"], lw=1.1, alpha=0.9,
            label="H$_2$O 线+NIR翼基线 (90% RH)")
    ax.axvline(1568.037, color=P["green"], ls="-.", lw=1.0, alpha=0.75)
    ax.text(1568.25, 1.48, "CO主峰\n1568.04 nm", color=P["green"], fontsize=8.2, fontweight="bold")
    ax.set_xlim(1560.0, 1576.0)
    ax.set_ylim(0.0, 4.90)
    ax.set_xlabel("真空波长 $\\lambda$ (nm)")
    ax.set_ylabel("吸光度 $A \\times 10^3$")
    ax.set_title("(a) CO 诊断窗口 (1560–1576 nm): 热漂移重定标与强水汽解混", pad=10)
    ax.legend(loc="upper left", frameon=True, framealpha=0.92, fontsize=7.6)

    ax_in_co = inset_axes(
        ax, width="42%", height="37%", loc="upper right",
        bbox_to_anchor=(0.0, -0.04, 0.99, 0.97), bbox_transform=ax.transAxes, borderpad=0.6
    )
    w_in_co = (lam_nom >= 1565.5) & (lam_nom <= 1571.0)
    ax_in_co.plot(lam_nom[w_in_co], nom_after["a_iso_co"][w_in_co] * 1e5, "o-", ms=2.4, lw=1.0,
                  color=P["blue"], label="剥离干扰后实测")
    ax_in_co.plot(lam_nom[w_in_co], nom_after["comp_co"][w_in_co] * 1e5, lw=1.3,
                  color=P["green"], label=f"NNLS CO={nom_after['co_ppm']:.1f} ppm")
    ax_in_co.set_title(f"残差剥离CO指纹 ($r_{{\\mathrm{{2nd}}}}$={nom_after['corr_co_d2']:.2f})", fontsize=7.6, pad=3)
    ax_in_co.set_ylabel("$A \\times 10^5$", fontsize=7.5)
    ax_in_co.tick_params(labelsize=7.2)
    ax_in_co.set_xlim(1565.5, 1571.0)
    ax_in_co.set_ylim(-0.35, 2.55)
    ax_in_co.legend(loc="upper right", fontsize=6.8, frameon=True, framealpha=0.9)

    # Panel (b): C2H4 Window (1612-1640 nm)
    ax = axes[0, 1]
    w_c2_cal = (lam_cal >= 1612.0) & (lam_cal <= 1640.0)
    w_c2_true = (lam_nom >= 1612.0) & (lam_nom <= 1640.0)

    ax.plot(lam_cal[w_c2_cal], a_nom_meas[w_c2_cal], color=P["gray"], ls="--", lw=1.2, alpha=0.85,
            label=f"未校准实测谱 (漂移+{shift_c2h4_nm:.2f} nm)")
    ax.plot(lam_nom[w_c2_true], a_nom_meas[w_c2_true], color=P["navy"], lw=1.5,
            label="物理重定标实测谱 ($\\lambda_{\\mathrm{true}}$)")
    ax.plot(lam_nom[w_c2_true], nom_after["comp_ch4"][w_c2_true], color=P["orange"], ls=":", lw=1.5,
            label=f"NNLS CH$_4$ 分量 ({nom_after['ch4_ppm']:.0f} ppm)")
    ax.axvline(1625.0, color=P["purple"], ls="-.", lw=1.0, alpha=0.75)
    ax.text(1624.3, 0.24, "C$_2$H$_4$ Q支\n1625.00 nm", color=P["purple"], fontsize=8.2, ha="right", fontweight="bold")
    ax.set_xlim(1612.0, 1640.0)
    ax.set_ylim(-0.02, 0.62)
    ax.set_xlabel("真空波长 $\\lambda$ (nm)")
    ax.set_ylabel("吸光度 $A$")
    ax.set_title("(b) C$_2$H$_4$ 诊断窗口 (1612–1640 nm): 高瓦斯掩蔽下的 P/Q/R 解混", pad=10)
    ax.legend(loc="upper left", frameon=True, framealpha=0.92, fontsize=7.6)

    ax_in_c2 = inset_axes(
        ax, width="43%", height="39%", loc="upper right",
        bbox_to_anchor=(0.0, -0.04, 0.99, 0.97), bbox_transform=ax.transAxes, borderpad=0.6
    )
    w_in_c2 = (lam_nom >= 1616.0) & (lam_nom <= 1635.0)
    ax_in_c2.plot(lam_nom[w_in_c2], nom_after["a_iso_c2h4"][w_in_c2] * 1e3, "o-", ms=2.1, lw=1.0,
                  color=P["blue"], label="剥离CH$_4$/H$_2$O残差")
    ax_in_c2.plot(lam_nom[w_in_c2], nom_after["comp_c2h4"][w_in_c2] * 1e3, lw=1.4,
                  color=P["purple"], label=f"NNLS C$_2$H$_4$={nom_after['c2h4_ppm']:.2f} ppm")
    ax_in_c2.set_title(f"残差剥离C$_2$H$_4$ Q支 ($r_{{\\mathrm{{2nd}}}}$={nom_after['corr_c2h4_d2']:.2f})", fontsize=7.6, pad=3)
    ax_in_c2.set_ylabel("$A \\times 10^3$", fontsize=7.5)
    ax_in_c2.tick_params(labelsize=7.2)
    ax_in_c2.set_xlim(1616.0, 1635.0)
    ax_in_c2.set_ylim(0.10, 1.48)
    ax_in_c2.legend(loc="upper right", fontsize=6.8, frameon=True, framealpha=0.9)

    # Panel (c): CO True vs Predicted BEFORE vs AFTER
    ax = axes[1, 0]
    co_lim = 112.0
    ax.axvspan(0, co_th, ymin=co_th / co_lim, ymax=1.0, color=P["vermilion"], alpha=0.07)
    ax.axvspan(co_th, co_lim, ymin=0.0, ymax=co_th / co_lim, color=P["orange"], alpha=0.07)
    ax.plot([0, co_lim], [0, co_lim], "k--", lw=1.2, label="理想无偏线 ($y=x$)")
    ax.axvline(co_th, color=P["gray"], ls=":", lw=1.1)
    ax.axhline(co_th, color=P["gray"], ls=":", lw=1.1)

    co_clip_y = 107.0
    co_bp_clip = np.clip(co_bp_arr, 0, co_clip_y)
    co_bp_in = co_bp_arr <= co_clip_y
    ax.scatter(co_true_arr[co_bp_in], co_bp_arr[co_bp_in], marker="x", s=26, color=P["vermilion"], alpha=0.7,
               label=f"BEFORE: 未补偿单峰 (RMSE={m_co_bp['rmse_ppm']:.1f} ppm)")
    if np.any(~co_bp_in):
        ax.scatter(co_true_arr[~co_bp_in], co_bp_clip[~co_bp_in], marker="^", s=28, color=P["vermilion"], alpha=0.85,
                   label=f"  (超限误报点最高 {np.max(co_bp_arr):.0f} ppm, 置顶显示)")
    ax.scatter(co_true_arr, co_bn_arr, marker="s", s=20, facecolors="none", edgecolors=P["orange"], alpha=0.75,
               label=f"BEFORE: 未校准NNLS (RMSE={m_co_bn['rmse_ppm']:.1f} ppm)")
    ax.scatter(co_true_arr, co_af_arr, marker="o", s=26, color=P["blue"], alpha=0.85, zorder=5,
               label=f"AFTER: 物理闭环+NNLS (RMSE={m_co_af['rmse_ppm']:.2f} ppm)")

    ax.text(2.5, 98.5, "误报区 (FA)", fontsize=8.3, color=P["vermilion"], fontweight="bold")
    ax.text(84.0, 5.0, "漏报区 (MA)", fontsize=8.3, color=P["orange"], fontweight="bold")
    ax.text(25.5, 4.0, "报警阈值 24 ppm", fontsize=8.0, color=P["gray"])

    summary_co = (
        f"CO 误差降幅:\n"
        f"  vs 单峰: {co_red_vs_peak:.1f}%\n"
        f"  vs 未校准NNLS: {co_red_vs_nnls:.1f}%\n"
        f"误报/漏报率 (AFTER): {m_co_af['false_alarm_rate_pct']:.1f}% / {m_co_af['missed_alarm_rate_pct']:.1f}%"
    )
    ax.text(0.97, 0.05, summary_co, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=8.0, bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=P["blue"], alpha=0.92))

    ax.set_xlim(0, co_lim)
    ax.set_ylim(0, co_lim)
    ax.set_xlabel("真实 CO 浓度 (ppm)")
    ax.set_ylabel("反演 CO 浓度 (ppm)")
    ax.set_title("(c) 恶劣矿井矩阵 (n=120) CO 反演对比: 补偿前 vs 物理闭环后", pad=10)
    ax.legend(loc="upper left", bbox_to_anchor=(0.01, 0.87), frameon=True, framealpha=0.92, fontsize=7.4)

    # Panel (d): C2H4 True vs Predicted BEFORE vs AFTER
    ax = axes[1, 1]
    c2_lim = 58.0
    ax.axvspan(0, c2_th, ymin=c2_th / c2_lim, ymax=1.0, color=P["vermilion"], alpha=0.07)
    ax.axvspan(c2_th, c2_lim, ymin=0.0, ymax=c2_th / c2_lim, color=P["orange"], alpha=0.07)
    ax.plot([0, c2_lim], [0, c2_lim], "k--", lw=1.2, label="理想无偏线 ($y=x$)")
    ax.axvline(c2_th, color=P["gray"], ls=":", lw=1.1)
    ax.axhline(c2_th, color=P["gray"], ls=":", lw=1.1)

    c2_clip_y = 55.2
    c2_bp_clip = np.clip(c2_bp_arr, 0, c2_clip_y)
    c2_bp_in = c2_bp_arr <= c2_clip_y
    c2_bn_clip = np.clip(c2_bn_arr, 0, c2_clip_y)
    c2_bn_in = c2_bn_arr <= c2_clip_y

    ax.scatter(c2_true_arr[c2_bp_in], c2_bp_arr[c2_bp_in], marker="x", s=26, color=P["vermilion"], alpha=0.7,
               label=f"BEFORE: 未补偿单峰 (RMSE={m_c2_bp['rmse_ppm']:.1f} ppm)")
    if np.any(~c2_bp_in):
        ax.scatter(c2_true_arr[~c2_bp_in], c2_bp_clip[~c2_bp_in], marker="^", s=28, color=P["vermilion"], alpha=0.85,
                   label=f"  (单峰超限最高 {np.max(c2_bp_arr):.0f} ppm, 置顶)")
    ax.scatter(c2_true_arr[c2_bn_in], c2_bn_arr[c2_bn_in], marker="s", s=20, facecolors="none", edgecolors=P["orange"], alpha=0.75,
               label=f"BEFORE: 未校准NNLS (RMSE={m_c2_bn['rmse_ppm']:.1f} ppm)")
    if np.any(~c2_bn_in):
        ax.scatter(c2_true_arr[~c2_bn_in], c2_bn_clip[~c2_bn_in], marker="^", s=26, facecolors="none", edgecolors=P["orange"], alpha=0.85,
                   label=f"  (未校准NNLS最高 {np.max(c2_bn_arr):.0f} ppm, 置顶)")
    ax.scatter(c2_true_arr, c2_af_arr, marker="o", s=26, color=P["green"], alpha=0.88, zorder=5,
               label=f"AFTER: 物理闭环+NNLS (RMSE={m_c2_af['rmse_ppm']:.3f} ppm)")

    ax.text(1.2, 51.0, "误报区 (FA)", fontsize=8.3, color=P["vermilion"], fontweight="bold")
    ax.text(44.0, 2.5, "漏报区 (MA)", fontsize=8.3, color=P["orange"], fontweight="bold")
    ax.text(11.0, 2.0, "预警阈值 10 ppm", fontsize=8.0, color=P["gray"])

    summary_c2 = (
        f"C$_2$H$_4$ 误差降幅:\n"
        f"  vs 单峰: {c2_red_vs_peak:.2f}%\n"
        f"  vs 未校准NNLS: {c2_red_vs_nnls:.2f}%\n"
        f"误报/漏报率 (AFTER): {m_c2_af['false_alarm_rate_pct']:.1f}% / {m_c2_af['missed_alarm_rate_pct']:.1f}%"
    )
    ax.text(0.97, 0.05, summary_c2, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=8.0, bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=P["green"], alpha=0.92))

    ax.set_xlim(0, c2_lim)
    ax.set_ylim(0, c2_lim)
    ax.set_xlabel("真实 C$_2$H$_4$ 浓度 (ppm)")
    ax.set_ylabel("反演 C$_2$H$_4$ 浓度 (ppm)")
    ax.set_title("(d) 恶劣矿井矩阵 (n=120) C$_2$H$_4$ 反演对比: 补偿前 vs 物理闭环后", pad=10)
    ax.legend(loc="upper left", bbox_to_anchor=(0.01, 0.87), frameon=True, framealpha=0.92, fontsize=7.3)

    fig.suptitle(
        "图5 物理驱动闭环漂移校准与 NNLS 联合光谱解混仿真验证 (N-BK7, N=15000, L=20 m, 25帧平均 $\\sigma_A=3.0\\times 10^{-6}$)",
        fontsize=12.6, fontweight="bold", y=0.975
    )

    fig_paths = pc.save_figure(fig, "fig5_smart_compensation")
    plt.close(fig)

    results = {
        "simulation": "sim4_smart_compensation",
        "configuration": {
            "substrate": "N_BK7",
            "cte_per_K": alpha_nbk7,
            "N_grooves": cfg["optical_system"]["baseline_grooves_N"],
            "groove_density_l_mm": cfg["optical_system"]["groove_density_l_mm"],
            "slit_width_um": cfg["optical_system"]["slit_width_um"],
            "detector_pixels": cfg["optical_system"]["detector_pixels"],
            "multipass_cell_length_m": cfg["optical_system"]["multipass_cell_length_m"],
            "T_ref_C": T0,
            "RH_ref_pct": RH0,
            "sigma_a_single_scan": sigma_a_single,
            "n_co_averages": n_avg,
            "sigma_a_effective": sigma_a_avg,
        },
        "nominal_harsh_case": {
            "conditions": {
                "T_C": nom_T, "RH_pct": nom_RH, "P_Pa": P0,
                "H2O_mole_fraction_pct": float(xw_nom * 100.0),
                "CH4_true_ppm": nom_CH4, "CO_true_ppm": nom_CO, "C2H4_true_ppm": nom_C2H4,
            },
            "thermal_drift_nm": {
                "at_1568_nm": shift_co_nm,
                "at_1625_nm": shift_c2h4_nm,
            },
            "single_realization_comparison": {
                "before_fixed_peak": {"CO_ppm": nom_b_peak_co, "C2H4_ppm": nom_b_peak_c2h4},
                "before_uncomp_nnls": {"CO_ppm": nom_b_nnls_co, "C2H4_ppm": nom_b_nnls_c2h4, "CH4_ppm": nom_b_nnls_ch4},
                "after_smart_compensation": {
                    "CO_ppm": nom_after["co_ppm"],
                    "C2H4_ppm": nom_after["c2h4_ppm"],
                    "CH4_ppm": nom_after["ch4_ppm"],
                    "H2O_ppm": nom_after["h2o_ppm"],
                    "CO_2nd_deriv_corr": nom_after["corr_co_d2"],
                    "C2H4_2nd_deriv_corr": nom_after["corr_c2h4_d2"],
                },
            },
            "monte_carlo_300_trials": mc_summary,
        },
        "test_matrix_summary": matrix_avg,
        "test_matrix_single_scan_1.5e-5": matrix_single,
        "figure_paths": fig_paths,
        "test_matrix_records": records,
    }

    out_json = pc.ROOT / "workspace" / "sim4_results.json"
    with out_json.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("\n=== Sim 4 Summary ===")
    print(f"Nominal (55C, 90%RH, 5000 CH4, 24 CO, 15 C2H4): shift={shift_co_nm:.3f}/{shift_c2h4_nm:.3f} nm")
    print(f"  BEFORE Fixed-Peak:  CO={nom_b_peak_co:.2f} ppm, C2H4={nom_b_peak_c2h4:.2f} ppm")
    print(f"  BEFORE Uncomp NNLS: CO={nom_b_nnls_co:.2f} ppm, C2H4={nom_b_nnls_c2h4:.2f} ppm")
    print(f"  AFTER Smart Comp:   CO={nom_after['co_ppm']:.2f} ppm (r2={nom_after['corr_co_d2']:.3f}), "
          f"C2H4={nom_after['c2h4_ppm']:.2f} ppm (r2={nom_after['corr_c2h4_d2']:.3f})")
    print(f"Test Matrix 25-avg (sigma_A=3.0e-6, n=120):")
    print(f"  CO RMSE:   {m_co_bp['rmse_ppm']:.2f} / {m_co_bn['rmse_ppm']:.2f} -> {m_co_af['rmse_ppm']:.3f} ppm "
          f"(-{co_red_vs_peak:.2f}% / -{co_red_vs_nnls:.2f}%)")
    print(f"  C2H4 RMSE: {m_c2_bp['rmse_ppm']:.2f} / {m_c2_bn['rmse_ppm']:.2f} -> {m_c2_af['rmse_ppm']:.4f} ppm "
          f"(-{c2_red_vs_peak:.3f}% / -{c2_red_vs_nnls:.3f}%)")
    print(f"Test Matrix Single-Scan (sigma_A=1.5e-5, n=120):")
    s_co = matrix_single["CO"]
    s_c2 = matrix_single["C2H4"]
    print(f"  CO RMSE:   {s_co['before_fixed_peak']['rmse_ppm']:.2f} / {s_co['before_uncomp_nnls']['rmse_ppm']:.2f} -> "
          f"{s_co['after_smart_compensation']['rmse_ppm']:.2f} ppm (-{s_co['rmse_reduction_vs_fixed_peak_pct']:.2f}%)")
    print(f"  C2H4 RMSE: {s_c2['before_fixed_peak']['rmse_ppm']:.2f} / {s_c2['before_uncomp_nnls']['rmse_ppm']:.2f} -> "
          f"{s_c2['after_smart_compensation']['rmse_ppm']:.4f} ppm (-{s_c2['rmse_reduction_vs_fixed_peak_pct']:.3f}%)")
    print(f"Saved results to {out_json}")


if __name__ == "__main__":
    main()
