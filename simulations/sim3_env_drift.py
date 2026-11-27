"""Sim 3: Coupled Environmental Wavelength Drift & Substrate Comparison in Humid Mine Air.

Models:
1. Coupled humid-air grating equation across T in [20, 60] C, RH in [40%, 95%]:
   n_air(lam_vac, T, P, RH) * d0 * [1 + alpha_g * (T - T0)] * (sin(theta_i) + sin(theta_k)) = k * lam_vac
2. Exact local reciprocal linear dispersion (nm/px) and equivalent detector pixel shift.
3. High-humidity H2O absorption interference (water_vapor_mole_fraction + NIR wing + HITRAN H2O lines).
4. Substrate comparison across Al 6061-T6, N-BK7, Fused Silica, and ZERODUR Class 1:
   - Mechanism transition from CTE-dominated to air-refractive-index-dominated drift
   - Concentration missed-alarm (CO 24 ppm, C2H4 15 ppm) and false-alarm (CH4 5000 ppm + H2O) errors.

Outputs:
- workspace/figures/fig3_env_drift_heatmap.{png,pdf,svg}
- workspace/figures/fig4_substrate_comparison.{png,pdf,svg}
- workspace/sim3_results.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations import physics_core as pc


def solve_coupled_drift(
    lam0_nm: float,
    t_c: float | np.ndarray,
    rh_pct: float | np.ndarray,
    cte_per_k: float,
    t_ref_c: float = 20.0,
    rh_ref_pct: float = 40.0,
    p_pa: float = 101325.0,
    xc_ppm: float = 450.0,
    n_iter: int = 5,
) -> dict[str, np.ndarray | float]:
    """Solve coupled grating equation for vacuum wavelength falling on a fixed pixel."""
    t_arr = np.asarray(t_c, dtype=float)
    rh_arr = np.asarray(rh_pct, dtype=float)
    n0 = pc.ciddor_refractive_index(lam0_nm * 1e-3, t_ref_c, p_pa, rh_ref_pct, xc_ppm)

    lam = np.full(np.broadcast_shapes(t_arr.shape, rh_arr.shape), lam0_nm, dtype=float)
    t_bc, rh_bc = np.broadcast_arrays(t_arr, rh_arr)
    cte_factor = 1.0 + cte_per_k * (t_bc - t_ref_c)

    # Vectorized Ciddor evaluation over flattened grid for speed
    t_flat = t_bc.ravel()
    rh_flat = rh_bc.ravel()
    lam_flat = lam.ravel()
    cte_flat = cte_factor.ravel()

    n_air_grid = np.empty_like(lam_flat)
    for _ in range(n_iter):
        for idx in range(len(lam_flat)):
            n_air_grid[idx] = pc.ciddor_refractive_index(
                lam_flat[idx] * 1e-3, float(t_flat[idx]), p_pa, float(rh_flat[idx]), xc_ppm
            )
        lam_flat = lam0_nm * (n_air_grid / n0) * cte_flat

    lam_out = lam_flat.reshape(lam.shape)
    n_out = n_air_grid.reshape(lam.shape)
    dlam_net = lam_out - lam0_nm
    dlam_cte = lam0_nm * cte_per_k * (t_bc - t_ref_c)

    # Pure air-index contribution (cte = 0)
    lam_air = np.full_like(lam_flat, lam0_nm)
    for _ in range(n_iter):
        for idx in range(len(lam_air)):
            n_val = pc.ciddor_refractive_index(
                lam_air[idx] * 1e-3, float(t_flat[idx]), p_pa, float(rh_flat[idx]), xc_ppm
            )
            lam_air[idx] = lam0_nm * (n_val / n0)
    dlam_air = lam_air.reshape(lam.shape) - lam0_nm
    dlam_cross = dlam_net - (dlam_cte + dlam_air)

    if np.ndim(t_c) == 0 and np.ndim(rh_pct) == 0:
        return {
            "lam_vac_nm": float(lam_out),
            "delta_lam_nm": float(dlam_net),
            "delta_lam_cte_nm": float(dlam_cte),
            "delta_lam_air_nm": float(dlam_air),
            "delta_lam_cross_nm": float(dlam_cross),
            "n_air": float(n_out),
            "n_air_ref": float(n0),
        }
    return {
        "lam_vac_nm": lam_out,
        "delta_lam_nm": dlam_net,
        "delta_lam_cte_nm": dlam_cte,
        "delta_lam_air_nm": dlam_air,
        "delta_lam_cross_nm": dlam_cross,
        "n_air": n_out,
        "n_air_ref": float(n0),
    }


def local_reciprocal_dispersion_nm_per_px(
    lam0_nm: float,
    cfg: dict,
    t_ref_c: float = 20.0,
    rh_ref_pct: float = 40.0,
    p_pa: float = 101325.0,
    xc_ppm: float = 450.0,
) -> dict[str, float]:
    """Compute exact local reciprocal linear dispersion (nm/mm and nm/pixel) at reference state."""
    opt = cfg["optical_system"]
    d0_nm = opt["grating_period_d0_nm"]
    k_order = opt["diffraction_order_m"]
    theta_i = math.radians(opt["incidence_angle_deg"])
    f_mm = opt["focal_length_f_mm"]
    px_mm = opt["pixel_pitch_um"] * 1e-3

    n0 = pc.ciddor_refractive_index(lam0_nm * 1e-3, t_ref_c, p_pa, rh_ref_pct, xc_ppm)
    # Numerical dn_air/dlam_nm for full rigor
    eps = 0.05
    dn_dlam = (
        pc.ciddor_refractive_index((lam0_nm + eps) * 1e-3, t_ref_c, p_pa, rh_ref_pct, xc_ppm)
        - pc.ciddor_refractive_index((lam0_nm - eps) * 1e-3, t_ref_c, p_pa, rh_ref_pct, xc_ppm)
    ) / (2.0 * eps)

    sin_beta = k_order * lam0_nm / (n0 * d0_nm) - math.sin(theta_i)
    beta_rad = math.asin(sin_beta)
    cos_beta = math.cos(beta_rad)

    # Differentiating n(lam)*d0*(sin(theta_i)+sin(beta)) = k*lam w.r.t. lam:
    # dlam/dbeta = n0*d0*cos(beta) / (k - (k*lam/n0)*dn_dlam)
    denom = k_order - (k_order * lam0_nm / n0) * dn_dlam
    dlam_dbeta_nm_rad = (n0 * d0_nm * cos_beta) / denom
    inv_disp_nm_per_mm = dlam_dbeta_nm_rad / f_mm
    disp_nm_per_px = inv_disp_nm_per_mm * px_mm
    return {
        "n_air_ref": float(n0),
        "theta_k_deg": float(math.degrees(beta_rad)),
        "inv_disp_nm_per_mm": float(inv_disp_nm_per_mm),
        "disp_nm_per_px": float(disp_nm_per_px),
    }


def compute_convolved_gas_band(
    lam_grid: np.ndarray,
    lam_center_nm: float,
    cfg: dict,
    co_lines: dict[str, np.ndarray],
    ch4_lines: dict[str, np.ndarray],
    h2o_lines: dict[str, np.ndarray],
    t_c: float,
) -> dict[str, np.ndarray]:
    """Compute ILS-convolved unit-concentration absorbance (per ppm or unit x_w) at temperature t_c."""
    opt = cfg["optical_system"]
    d0_nm = opt["grating_period_d0_nm"]
    theta_i = math.radians(opt["incidence_angle_deg"])
    f_mm = opt["focal_length_f_mm"]
    slit_um = opt["slit_width_um"]
    n_grooves = opt["baseline_grooves_N"]
    k_order = opt["diffraction_order_m"]
    l_cm = opt["multipass_cell_length_m"] * 100.0
    p_pa = cfg["environment"]["P_atm_Pa"]
    p_atm = p_pa / 101325.0

    t_k = t_c + 273.15
    n_mol = p_pa / (1.380649e-23 * t_k) * 1e-6  # molecules/cm^3

    dlam_step = float(lam_grid[1] - lam_grid[0])
    dlam_kernel = np.arange(-1.5, 1.5 + 0.5 * dlam_step, dlam_step)
    ils = pc.grating_instrument_kernel(
        dlam_kernel, lam_center_nm, n_grooves, d0_nm, theta_i, f_mm, slit_um, k_order
    )

    nu = 1e7 / lam_grid
    nu_u = np.linspace(float(nu.min()), float(nu.max()), len(lam_grid) * 2)

    sig_co = np.interp(nu, nu_u, pc.voigt_cross_section_cm2(nu_u, co_lines, 28.010, t_k, p_atm))
    sig_ch4 = np.interp(nu, nu_u, pc.voigt_cross_section_cm2(nu_u, ch4_lines, 16.043, t_k, p_atm))
    sig_h2o = np.interp(nu, nu_u, pc.voigt_cross_section_cm2(nu_u, h2o_lines, 18.015, t_k, p_atm))
    sig_c2h4 = pc.c2h4_cross_section_cm2(lam_grid, cfg)

    # Absorbance per unit mole fraction (x=1) from line absorption:
    a_co_unit = np.convolve(n_mol * sig_co * l_cm, ils, mode="same")
    a_ch4_unit = np.convolve(n_mol * sig_ch4 * l_cm, ils, mode="same")
    a_c2h4_unit = np.convolve(n_mol * sig_c2h4 * l_cm, ils, mode="same")
    # H2O: HITRAN lines + NIR 1.34-1.50 um wing (unit x_w=1)
    wing_unit = pc.h2o_nir_wing_absorbance_coeff(lam_grid, 1.0, p_atm, t_k) * l_cm
    a_h2o_line_unit = np.convolve(n_mol * sig_h2o * l_cm, ils, mode="same")
    a_h2o_wing_unit = np.convolve(wing_unit, ils, mode="same")
    a_h2o_total_unit = a_h2o_line_unit + a_h2o_wing_unit

    return {
        "A_co_per_ppm": a_co_unit * 1e-6,
        "A_c2h4_per_ppm": a_c2h4_unit * 1e-6,
        "A_ch4_per_ppm": a_ch4_unit * 1e-6,
        "A_h2o_line_per_xw": a_h2o_line_unit,
        "A_h2o_wing_per_xw": a_h2o_wing_unit,
        "A_h2o_total_per_xw": a_h2o_total_unit,
    }


def main() -> None:
    pc.apply_pub_style()
    cfg = pc.load_config()
    env = cfg["environment"]
    t_ref = env["T_ref_C"]
    rh_ref = env["RH_ref_pct"]
    p_pa = env["P_atm_Pa"]
    xc_ppm = env["CO2_ppm"]

    substrates = cfg["substrates_cte_per_K"]
    sub_keys = ["Al_6061_T6", "N_BK7", "Fused_Silica", "ZERODUR_Class1"]
    sub_labels_zh = {
        "Al_6061_T6": "6061-T6 铝合金 (α=23.6 ppm/K)",
        "N_BK7": "N-BK7 硼硅玻璃 (α=7.1 ppm/K)",
        "Fused_Silica": "熔融石英 (α=0.52 ppm/K)",
        "ZERODUR_Class1": "ZERODUR 微晶玻璃 (α=0.05 ppm/K)",
    }
    sub_short = {
        "Al_6061_T6": "Al 6061-T6",
        "N_BK7": "N-BK7",
        "Fused_Silica": "Fused Silica",
        "ZERODUR_Class1": "ZERODUR",
    }
    sub_colors = {
        "Al_6061_T6": pc.PALETTE["vermilion"],
        "N_BK7": pc.PALETTE["orange"],
        "Fused_Silica": pc.PALETTE["blue"],
        "ZERODUR_Class1": pc.PALETTE["green"],
    }

    key_wavelengths = {
        "CO": cfg["gases"]["CO"]["peak_wavelength_nm"],
        "Center": cfg["spectral_band"]["lambda_center_nm"],
        "C2H4": cfg["gases"]["C2H4"]["peak_wavelength_nm"],
        "CH4": cfg["gases"]["CH4"]["peak_wavelength_nm"],
    }

    # 1. Exact local reciprocal dispersion at each key wavelength
    dispersions = {
        name: local_reciprocal_dispersion_nm_per_px(lam0, cfg, t_ref, rh_ref, p_pa, xc_ppm)
        for name, lam0 in key_wavelengths.items()
    }

    # 2. Load HITRAN lines
    co_lines = pc.load_hitran_lines("CO")
    ch4_lines = pc.load_hitran_lines("CH4")
    h2o_lines = pc.load_hitran_lines("H2O")

    # 3. 2D Environmental Grid: T in [20, 60] C, RH in [40%, 95%]
    t_grid_2d = np.linspace(20.0, 60.0, 41)  # 1 C step
    rh_grid_2d = np.linspace(40.0, 95.0, 56)  # 1 % step
    TT, RR = np.meshgrid(t_grid_2d, rh_grid_2d)  # shape (56, 41)

    lam_c = key_wavelengths["Center"]
    disp_c = dispersions["Center"]["disp_nm_per_px"]

    drift_2d_nbk7 = solve_coupled_drift(lam_c, TT, RR, substrates["N_BK7"]["cte"], t_ref, rh_ref, p_pa, xc_ppm)
    drift_2d_fs = solve_coupled_drift(lam_c, TT, RR, substrates["Fused_Silica"]["cte"], t_ref, rh_ref, p_pa, xc_ppm)
    drift_2d_al = solve_coupled_drift(lam_c, TT, RR, substrates["Al_6061_T6"]["cte"], t_ref, rh_ref, p_pa, xc_ppm)
    drift_2d_zd = solve_coupled_drift(lam_c, TT, RR, substrates["ZERODUR_Class1"]["cte"], t_ref, rh_ref, p_pa, xc_ppm)

    # Water vapor mole fraction x_w across 2D grid
    xw_2d = np.zeros_like(TT)
    for i in range(TT.shape[0]):
        for j in range(TT.shape[1]):
            xw_2d[i, j] = pc.water_vapor_mole_fraction(float(TT[i, j]), float(RR[i, j]), p_pa)

    # Spectral bands for CO (1568.037 nm) and C2H4 (1625.000 nm)
    lam_co_band = np.arange(1564.0, 1572.0 + 0.002, 0.004)
    lam_c2_band = np.arange(1620.0, 1630.0 + 0.002, 0.005)
    lam_co0 = key_wavelengths["CO"]
    lam_c20 = key_wavelengths["C2H4"]

    # Precompute convolved spectral responses along t_grid_2d (41 temperatures)
    co_ref_spec = compute_convolved_gas_band(lam_co_band, lam_co0, cfg, co_lines, ch4_lines, h2o_lines, t_ref)
    c2_ref_spec = compute_convolved_gas_band(lam_c2_band, lam_c20, cfg, co_lines, ch4_lines, h2o_lines, t_ref)

    a_co_0_at_peak = float(np.interp(lam_co0, lam_co_band, co_ref_spec["A_co_per_ppm"]))
    a_c2_0_at_peak = float(np.interp(lam_c20, lam_c2_band, c2_ref_spec["A_c2h4_per_ppm"]))
    a_ch4_at_c2_0 = float(np.interp(lam_c20, lam_c2_band, c2_ref_spec["A_ch4_per_ppm"]) * 5000.0)
    a_ch4_at_co_0 = float(np.interp(lam_co0, lam_co_band, co_ref_spec["A_ch4_per_ppm"]) * 5000.0)
    xw_ref = pc.water_vapor_mole_fraction(t_ref, rh_ref, p_pa)
    a_h2o_at_c2_0 = float(np.interp(lam_c20, lam_c2_band, c2_ref_spec["A_h2o_total_per_xw"]) * xw_ref)
    a_h2o_at_co_0 = float(np.interp(lam_co0, lam_co_band, co_ref_spec["A_h2o_total_per_xw"]) * xw_ref)

    # Compute H2O 2D baseline interference at nominal CO & C2H4 pixels (no drift vs with FS/NBK7)
    h2o_unit_co_by_T = np.zeros(len(t_grid_2d))
    h2o_wing_co_by_T = np.zeros(len(t_grid_2d))
    h2o_unit_c2_by_T = np.zeros(len(t_grid_2d))
    h2o_wing_c2_by_T = np.zeros(len(t_grid_2d))

    co_specs_by_T = {}
    c2_specs_by_T = {}
    for j, tc in enumerate(t_grid_2d):
        s_co = compute_convolved_gas_band(lam_co_band, lam_co0, cfg, co_lines, ch4_lines, h2o_lines, float(tc))
        s_c2 = compute_convolved_gas_band(lam_c2_band, lam_c20, cfg, co_lines, ch4_lines, h2o_lines, float(tc))
        co_specs_by_T[j] = s_co
        c2_specs_by_T[j] = s_c2
        h2o_unit_co_by_T[j] = float(np.interp(lam_co0, lam_co_band, s_co["A_h2o_total_per_xw"]))
        h2o_wing_co_by_T[j] = float(np.interp(lam_co0, lam_co_band, s_co["A_h2o_wing_per_xw"]))
        h2o_unit_c2_by_T[j] = float(np.interp(lam_c20, lam_c2_band, s_c2["A_h2o_total_per_xw"]))
        h2o_wing_c2_by_T[j] = float(np.interp(lam_c20, lam_c2_band, s_c2["A_h2o_wing_per_xw"]))

    A_h2o_co_2d = xw_2d * h2o_unit_co_by_T[None, :]
    A_h2o_c2_2d = xw_2d * h2o_unit_c2_by_T[None, :]
    A_h2o_wing_c2_2d = xw_2d * h2o_wing_c2_by_T[None, :]
    C_eq_h2o_c2_2d = (A_h2o_c2_2d - a_h2o_at_c2_0) / a_c2_0_at_peak
    C_eq_h2o_co_2d = (A_h2o_co_2d - a_h2o_at_co_0) / a_co_0_at_peak

    # 4. 1D Comparison curves across T in [20, 60] C at RH = 90%
    rh_1d = 90.0
    t_1d = t_grid_2d.copy()
    curves_1d = {}
    co_nom_ppm = cfg["gases"]["CO"]["nominal_fire_ppm"]      # 24.0 ppm
    c2_nom_ppm = cfg["gases"]["C2H4"]["nominal_fire_ppm"]    # 15.0 ppm
    ch4_bg_ppm = cfg["gases"]["CH4"]["typical_mine_ppm"]     # 5000.0 ppm

    for skey in sub_keys:
        cte = substrates[skey]["cte"]
        d_center = solve_coupled_drift(lam_c, t_1d, rh_1d, cte, t_ref, rh_ref, p_pa, xc_ppm)
        d_co = solve_coupled_drift(lam_co0, t_1d, rh_1d, cte, t_ref, rh_ref, p_pa, xc_ppm)
        d_c2 = solve_coupled_drift(lam_c20, t_1d, rh_1d, cte, t_ref, rh_ref, p_pa, xc_ppm)
        d_ch4 = solve_coupled_drift(key_wavelengths["CH4"], t_1d, rh_1d, cte, t_ref, rh_ref, p_pa, xc_ppm)

        co_app_drift_only = np.zeros_like(t_1d)
        co_app_full_T = np.zeros_like(t_1d)
        c2_app_drift_only = np.zeros_like(t_1d)
        c2_app_full_T = np.zeros_like(t_1d)

        c2_fa_ch4_drift_only = np.zeros_like(t_1d)
        c2_fa_ch4_full_T = np.zeros_like(t_1d)
        c2_fa_h2o = np.zeros_like(t_1d)
        co_fa_ch4_drift_only = np.zeros_like(t_1d)
        co_fa_h2o = np.zeros_like(t_1d)

        for j, tc in enumerate(t_1d):
            lam_obs_co = lam_co0 + float(d_co["delta_lam_nm"][j])
            lam_obs_c2 = lam_c20 + float(d_c2["delta_lam_nm"][j])
            xw_j = pc.water_vapor_mole_fraction(float(tc), rh_1d, p_pa)

            # Missed alarm (target nominal fire gas present)
            co_app_drift_only[j] = co_nom_ppm * np.interp(lam_obs_co, lam_co_band, co_ref_spec["A_co_per_ppm"]) / a_co_0_at_peak
            co_app_full_T[j] = co_nom_ppm * np.interp(lam_obs_co, lam_co_band, co_specs_by_T[j]["A_co_per_ppm"]) / a_co_0_at_peak

            c2_app_drift_only[j] = c2_nom_ppm * np.interp(lam_obs_c2, lam_c2_band, c2_ref_spec["A_c2h4_per_ppm"]) / a_c2_0_at_peak
            c2_app_full_T[j] = c2_nom_ppm * np.interp(lam_obs_c2, lam_c2_band, c2_specs_by_T[j]["A_c2h4_per_ppm"]) / a_c2_0_at_peak

            # False alarm (target gas = 0 ppm; CH4 5000 ppm + H2O background)
            a_ch4_c2_d = ch4_bg_ppm * np.interp(lam_obs_c2, lam_c2_band, c2_ref_spec["A_ch4_per_ppm"])
            a_ch4_c2_f = ch4_bg_ppm * np.interp(lam_obs_c2, lam_c2_band, c2_specs_by_T[j]["A_ch4_per_ppm"])
            c2_fa_ch4_drift_only[j] = (a_ch4_c2_d - a_ch4_at_c2_0) / a_c2_0_at_peak
            c2_fa_ch4_full_T[j] = (a_ch4_c2_f - a_ch4_at_c2_0) / a_c2_0_at_peak

            a_h2o_c2_j = xw_j * np.interp(lam_obs_c2, lam_c2_band, c2_specs_by_T[j]["A_h2o_total_per_xw"])
            c2_fa_h2o[j] = (a_h2o_c2_j - a_h2o_at_c2_0) / a_c2_0_at_peak

            a_ch4_co_d = ch4_bg_ppm * np.interp(lam_obs_co, lam_co_band, co_ref_spec["A_ch4_per_ppm"])
            co_fa_ch4_drift_only[j] = (a_ch4_co_d - a_ch4_at_co_0) / a_co_0_at_peak
            a_h2o_co_j = xw_j * np.interp(lam_obs_co, lam_co_band, co_specs_by_T[j]["A_h2o_total_per_xw"])
            co_fa_h2o[j] = (a_h2o_co_j - a_h2o_at_co_0) / a_co_0_at_peak

        curves_1d[skey] = {
            "dlam_center_nm": d_center["delta_lam_nm"],
            "dlam_center_cte_nm": d_center["delta_lam_cte_nm"],
            "dlam_center_air_nm": d_center["delta_lam_air_nm"],
            "dpx_center": d_center["delta_lam_nm"] / disp_c,
            "dlam_co_nm": d_co["delta_lam_nm"],
            "dpx_co": d_co["delta_lam_nm"] / dispersions["CO"]["disp_nm_per_px"],
            "dlam_c2h4_nm": d_c2["delta_lam_nm"],
            "dpx_c2h4": d_c2["delta_lam_nm"] / dispersions["C2H4"]["disp_nm_per_px"],
            "dlam_ch4_nm": d_ch4["delta_lam_nm"],
            "dpx_ch4": d_ch4["delta_lam_nm"] / dispersions["CH4"]["disp_nm_per_px"],
            "co_app_drift_only_ppm": co_app_drift_only,
            "co_app_full_T_ppm": co_app_full_T,
            "c2h4_app_drift_only_ppm": c2_app_drift_only,
            "c2h4_app_full_T_ppm": c2_app_full_T,
            "c2h4_fa_ch4_drift_only_ppm": c2_fa_ch4_drift_only,
            "c2h4_fa_ch4_full_T_ppm": c2_fa_ch4_full_T,
            "c2h4_fa_h2o_ppm": c2_fa_h2o,
            "co_fa_ch4_drift_only_ppm": co_fa_ch4_drift_only,
            "co_fa_h2o_ppm": co_fa_h2o,
        }

    # 5. Mine key operating points table
    mine_points = [
        {"label": "标定基准 (20°C, 40% RH)", "short": "20°C/40%", "T_C": 20.0, "RH_pct": 40.0},
        {"label": "典型高湿矿井 (45°C, 90% RH)", "short": "45°C/90%", "T_C": 45.0, "RH_pct": 90.0},
        {"label": "极端火区高温 (55°C, 90% RH)", "short": "55°C/90%", "T_C": 55.0, "RH_pct": 90.0},
        {"label": "极限边界 (60°C, 95% RH)", "short": "60°C/95%", "T_C": 60.0, "RH_pct": 95.0},
    ]
    key_point_results = {}
    for mp in mine_points:
        tc, rh = mp["T_C"], mp["RH_pct"]
        xw_pt = pc.water_vapor_mole_fraction(tc, rh, p_pa)
        n_pt = pc.ciddor_refractive_index(lam_c * 1e-3, tc, p_pa, rh, xc_ppm)
        pt_dict = {"T_C": tc, "RH_pct": rh, "x_w": float(xw_pt), "n_air_1615": float(n_pt), "substrates": {}}
        j_idx = int(np.argmin(np.abs(t_1d - tc)))
        for skey in sub_keys:
            cte = substrates[skey]["cte"]
            dc = solve_coupled_drift(lam_c, tc, rh, cte, t_ref, rh_ref, p_pa, xc_ppm)
            dco = solve_coupled_drift(lam_co0, tc, rh, cte, t_ref, rh_ref, p_pa, xc_ppm)
            dc2 = solve_coupled_drift(lam_c20, tc, rh, cte, t_ref, rh_ref, p_pa, xc_ppm)
            dch4 = solve_coupled_drift(key_wavelengths["CH4"], tc, rh, cte, t_ref, rh_ref, p_pa, xc_ppm)

            lam_obs_co = lam_co0 + float(dco["delta_lam_nm"])
            lam_obs_c2 = lam_c20 + float(dc2["delta_lam_nm"])
            co_app_d = float(co_nom_ppm * np.interp(lam_obs_co, lam_co_band, co_ref_spec["A_co_per_ppm"]) / a_co_0_at_peak)
            c2_app_d = float(c2_nom_ppm * np.interp(lam_obs_c2, lam_c2_band, c2_ref_spec["A_c2h4_per_ppm"]) / a_c2_0_at_peak)
            c2_fa_ch4_d = float((ch4_bg_ppm * np.interp(lam_obs_c2, lam_c2_band, c2_ref_spec["A_ch4_per_ppm"]) - a_ch4_at_c2_0) / a_c2_0_at_peak)

            s_co_T = compute_convolved_gas_band(lam_co_band, lam_co0, cfg, co_lines, ch4_lines, h2o_lines, tc)
            s_c2_T = compute_convolved_gas_band(lam_c2_band, lam_c20, cfg, co_lines, ch4_lines, h2o_lines, tc)
            co_app_f = float(co_nom_ppm * np.interp(lam_obs_co, lam_co_band, s_co_T["A_co_per_ppm"]) / a_co_0_at_peak)
            c2_app_f = float(c2_nom_ppm * np.interp(lam_obs_c2, lam_c2_band, s_c2_T["A_c2h4_per_ppm"]) / a_c2_0_at_peak)
            c2_fa_h2o_pt = float((xw_pt * np.interp(lam_obs_c2, lam_c2_band, s_c2_T["A_h2o_total_per_xw"]) - a_h2o_at_c2_0) / a_c2_0_at_peak)
            co_fa_h2o_pt = float((xw_pt * np.interp(lam_obs_co, lam_co_band, s_co_T["A_h2o_total_per_xw"]) - a_h2o_at_co_0) / a_co_0_at_peak)

            pt_dict["substrates"][skey] = {
                "dlam_center_nm": float(dc["delta_lam_nm"]),
                "dlam_cte_nm": float(dc["delta_lam_cte_nm"]),
                "dlam_air_nm": float(dc["delta_lam_air_nm"]),
                "dpx_center": float(dc["delta_lam_nm"] / disp_c),
                "dlam_co_nm": float(dco["delta_lam_nm"]),
                "dpx_co": float(dco["delta_lam_nm"] / dispersions["CO"]["disp_nm_per_px"]),
                "dlam_c2h4_nm": float(dc2["delta_lam_nm"]),
                "dpx_c2h4": float(dc2["delta_lam_nm"] / dispersions["C2H4"]["disp_nm_per_px"]),
                "dlam_ch4_nm": float(dch4["delta_lam_nm"]),
                "dpx_ch4": float(dch4["delta_lam_nm"] / dispersions["CH4"]["disp_nm_per_px"]),
                "co_24ppm_app_drift_only": co_app_d,
                "co_24ppm_rel_err_drift_pct": (co_app_d - co_nom_ppm) / co_nom_ppm * 100.0,
                "co_24ppm_app_full_T": co_app_f,
                "c2h4_15ppm_app_drift_only": c2_app_d,
                "c2h4_15ppm_rel_err_drift_pct": (c2_app_d - c2_nom_ppm) / c2_nom_ppm * 100.0,
                "c2h4_15ppm_app_full_T": c2_app_f,
                "c2h4_missed_alarm_below_10ppm": bool(c2_app_d < 10.0),
                "c2h4_fa_ch4_drift_only_ppm": c2_fa_ch4_d,
                "c2h4_fa_h2o_ppm": c2_fa_h2o_pt,
                "co_fa_h2o_ppm": co_fa_h2o_pt,
            }
        key_point_results[mp["short"]] = pt_dict

    # =========================================================================
    # FIGURE 3: fig3_env_drift_heatmap (2x2 Publication-Grade Heatmap)
    # =========================================================================
    fig3, axes3 = plt.subplots(2, 2, figsize=(13.4, 9.8), constrained_layout=True)
    mine_markers = [
        (20.0, 40.0, "20°C, 40% RH\n(标定基准)", (4.0, 6.0)),
        (45.0, 90.0, "45°C, 90% RH\n(典型高温高湿)", (-13.5, -13.0)),
        (55.0, 90.0, "55°C, 90% RH\n(极端火区)", (-8.5, -37.0)),
    ]

    def _plot_mine_markers(ax, text_color="black", marker_edge="white", marker_face="#D55E00"):
        for t_m, r_m, lbl, (dx, dy) in mine_markers:
            ax.scatter(
                t_m, r_m, s=75, c=marker_face, edgecolors=marker_edge,
                linewidths=1.4, zorder=6, marker="o", clip_on=False
            )
            ax.annotate(
                lbl, xy=(t_m, r_m), xytext=(t_m + dx, r_m + dy),
                fontsize=8.0, fontweight="bold", color=text_color,
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", alpha=0.88, edgecolor="#777777", lw=0.7),
                arrowprops=dict(arrowstyle="->", color=text_color, lw=0.9, shrinkA=2, shrinkB=4),
                zorder=7,
            )

    def _style_clabels_light(texts):
        for txt in texts:
            txt.set_bbox(dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.78))

    # Panel (a): N-BK7 Coupled Wavelength Drift + Pixel Shift Contours
    ax = axes3[0, 0]
    dlam_nbk7 = drift_2d_nbk7["delta_lam_nm"]
    dpx_nbk7 = dlam_nbk7 / disp_c
    im_a = ax.pcolormesh(TT, RR, dlam_nbk7, cmap="YlOrRd", shading="auto")
    cb_a = fig3.colorbar(im_a, ax=ax, pad=0.02, shrink=0.95)
    cb_a.set_label(r"总漂移量 $\Delta\lambda$ (nm)", fontsize=9.5)
    cs_a = ax.contour(TT, RR, dpx_nbk7, levels=[0.2, 0.4, 0.6, 0.8, 1.0, 1.2], colors="#1B1B1B", linewidths=1.1, linestyles="-")
    _style_clabels_light(ax.clabel(cs_a, fmt="%+.1f px", fontsize=8.0, inline=True, inline_spacing=3))
    _plot_mine_markers(ax, text_color="#111111", marker_edge="white", marker_face="#0072B2")
    ax.set_title(r"(a) N-BK7 耦合波长漂移 $\Delta\lambda(T, \mathrm{RH})$ 与等效像元偏移" + "\n" + r"(基底热膨胀主导，正漂移 @ $\lambda_c = 1615\ \mathrm{nm}$)", fontsize=10.5)
    ax.set_xlabel("矿井环境温度 T (°C)")
    ax.set_ylabel("相对湿度 RH (%)")

    # Panel (b): Fused Silica Coupled Wavelength Drift + Pixel Shift Contours
    ax = axes3[0, 1]
    dlam_fs = drift_2d_fs["delta_lam_nm"]
    dpx_fs = dlam_fs / disp_c
    im_b = ax.pcolormesh(TT, RR, dlam_fs, cmap="PuBu_r", shading="auto")
    cb_b = fig3.colorbar(im_b, ax=ax, pad=0.02, shrink=0.95)
    cb_b.set_label(r"总漂移量 $\Delta\lambda$ (nm)", fontsize=9.5)
    cs_b = ax.contour(TT, RR, dpx_fs, levels=[-0.08, -0.06, -0.04, -0.02, -0.01], colors="#111111", linewidths=1.1, linestyles="-")
    _style_clabels_light(ax.clabel(cs_b, fmt="%.2f px", fontsize=8.0, inline=True, inline_spacing=3))
    _plot_mine_markers(ax, text_color="#111111", marker_edge="white", marker_face="#D55E00")
    ax.set_title(r"(b) 熔融石英耦合波长漂移 $\Delta\lambda(T, \mathrm{RH})$ 与等效像元偏移" + "\n" + r"(空气折射率主导，符号反转负漂移 @ $\lambda_c = 1615\ \mathrm{nm}$)", fontsize=10.5)
    ax.set_xlabel("矿井环境温度 T (°C)")
    ax.set_ylabel("相对湿度 RH (%)")

    # Panel (c): Pure Air Refractive Index Drift Contribution (alpha_g = 0)
    ax = axes3[1, 0]
    dlam_air = drift_2d_fs["delta_lam_air_nm"]
    dpx_air = dlam_air / disp_c
    im_c = ax.pcolormesh(TT, RR, dlam_air, cmap="GnBu_r", shading="auto")
    cb_c = fig3.colorbar(im_c, ax=ax, pad=0.02, shrink=0.95)
    cb_c.set_label(r"纯空气折射率漂移 $\Delta\lambda_{\mathrm{air}}$ (nm)", fontsize=9.5)
    cs_c = ax.contour(TT, RR, dpx_air, levels=[-0.20, -0.15, -0.10, -0.05, -0.02], colors="#111111", linewidths=1.1)
    _style_clabels_light(ax.clabel(cs_c, fmt="%.2f px", fontsize=8.0, inline=True, inline_spacing=3))
    _plot_mine_markers(ax, text_color="#111111", marker_edge="white", marker_face="#D55E00")
    ax.set_title(r"(c) Ciddor 湿空气折射率变化贡献 $\Delta\lambda_{\mathrm{air}}(T, \mathrm{RH})$" + "\n" + r"(高湿水汽置换效应在 $T > 45^\circ\mathrm{C}$ 显著弯曲等值线)", fontsize=10.5)
    ax.set_xlabel("矿井环境温度 T (°C)")
    ax.set_ylabel("相对湿度 RH (%)")

    # Panel (d): High-Humidity H2O Absorption Baseline Interference + x_w contours
    ax = axes3[1, 1]
    im_d = ax.pcolormesh(TT, RR, A_h2o_c2_2d * 1e3, cmap="magma_r", shading="auto")
    cb_d = fig3.colorbar(im_d, ax=ax, pad=0.02, shrink=0.95)
    cb_d.set_label(r"$\mathrm{H_2O}$ 总吸收度 $A_{\mathrm{H_2O}}\ (\times 10^{-3},\ L=20\ \mathrm{m}\ @\ 1625\ \mathrm{nm})$", fontsize=9.0)
    cs_d = ax.contour(TT, RR, xw_2d * 100.0, levels=[2.0, 5.0, 10.0, 14.0, 18.0], colors="#00E5FF", linewidths=1.35, linestyles="--")
    cl_d = ax.clabel(cs_d, fmt="%.0f%%", fontsize=8.2, inline=True, inline_spacing=3)
    for txt in cl_d:
        txt.set_fontweight("bold")
        txt.set_bbox(dict(boxstyle="round,pad=0.12", fc="#1A1A2E", ec="none", alpha=0.65))
    _plot_mine_markers(ax, text_color="#111111", marker_edge="white", marker_face="#009E73")
    ax.set_title(r"(d) 高湿 $\mathrm{H_2O}$ 吸收干扰基线 (HITRAN 谱线 + 近红外翼)" + "\n" + r"(青色虚线为水汽摩尔分数 $x_w$ 等值线，55°C/90% 达 14.1%)", fontsize=10.5)
    ax.set_xlabel("矿井环境温度 T (°C)")
    ax.set_ylabel("相对湿度 RH (%)")

    fig3.suptitle(
        "矿井高温高湿环境光栅耦合波长漂移与水汽吸收基线二维分布 (P = 101.325 kPa, 参考基准 20°C / 40% RH)",
        fontsize=12.5, fontweight="bold"
    )
    paths3 = pc.save_figure(fig3, "fig3_env_drift_heatmap")
    plt.close(fig3)

    # =========================================================================
    # FIGURE 4: fig4_substrate_comparison (2x2 Publication-Grade Comparison)
    # =========================================================================
    fig4, axes4 = plt.subplots(2, 2, figsize=(13.4, 9.8), constrained_layout=True)

    # Panel (a): Total Drift & Pixel Shift vs T at RH=90% + Zoomed Inset
    ax_a = axes4[0, 0]
    for skey in sub_keys:
        ax_a.plot(
            t_1d, curves_1d[skey]["dlam_center_nm"],
            color=sub_colors[skey], lw=2.2, label=sub_labels_zh[skey]
        )
    ax_a.plot(
        t_1d, curves_1d["Fused_Silica"]["dlam_center_air_nm"],
        color="#444444", lw=1.6, ls="--", label=r"纯空气折射率项 ($\alpha_g=0$)"
    )
    ax_a.axhline(0.0, color="#888888", lw=0.9, ls=":")
    ax_a.axvline(55.0, color="#666666", lw=0.9, ls="-.", alpha=0.6)
    ax_a.set_title(r"(a) 不同基底总波长漂移与等效像元偏移 (RH=90%, $\lambda_c=1615\ \mathrm{nm}$)", fontsize=10.5)
    ax_a.set_xlabel("矿井环境温度 T (°C)")
    ax_a.set_ylabel(r"波长漂移量 $\Delta\lambda$ (nm)")
    ax_a.set_xlim(20, 60)
    ax_a.set_ylim(-0.15, 1.78)
    ax_a.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.94)

    # Secondary y-axis for equivalent pixel shift
    ax_a2 = ax_a.twinx()
    ax_a2.set_ylim(np.array(ax_a.get_ylim()) / disp_c)
    ax_a2.set_ylabel(r"等效像元偏移 $\Delta x_{\mathrm{px}}$ (pixels)", fontsize=9.5)
    ax_a2.spines["top"].set_visible(False)
    ax_a2.grid(False)

    # Zoomed inset placed cleanly in empty middle-left space [0.08, 0.43, 0.31, 0.24]
    ax_ins = ax_a.inset_axes([0.08, 0.43, 0.31, 0.24])
    for skey in ["N_BK7", "Fused_Silica", "ZERODUR_Class1"]:
        ax_ins.plot(t_1d, curves_1d[skey]["dlam_center_nm"], color=sub_colors[skey], lw=1.8)
    ax_ins.plot(t_1d, curves_1d["Fused_Silica"]["dlam_center_air_nm"], color="#444444", lw=1.4, ls="--")
    ax_ins.axhline(0.0, color="#888888", lw=0.8, ls=":")
    ax_ins.set_xlim(20, 60)
    ax_ins.set_ylim(-0.075, 0.04)
    ax_ins.set_title("低膨胀区放大 (符号反转)", fontsize=7.8, pad=2)
    ax_ins.tick_params(labelsize=7.5)
    ax_ins.grid(True, alpha=0.25)

    # Panel (b): Mechanism Decomposition Bar Chart at 55°C, 90% RH
    ax_b = axes4[0, 1]
    x_pos = np.arange(len(sub_keys))
    w_bar = 0.26
    pt55 = key_point_results["55°C/90%"]["substrates"]
    cte_vals = [pt55[k]["dlam_cte_nm"] for k in sub_keys]
    air_vals = [pt55[k]["dlam_air_nm"] for k in sub_keys]
    net_vals = [pt55[k]["dlam_center_nm"] for k in sub_keys]

    ax_b.bar(x_pos - w_bar, cte_vals, width=w_bar, color=pc.PALETTE["orange"], label=r"基底热膨胀贡献 $\Delta\lambda_{\mathrm{CTE}}$", edgecolor="#222222", lw=0.6)
    ax_b.bar(x_pos, air_vals, width=w_bar, color=pc.PALETTE["sky"], label=r"湿空气折射率贡献 $\Delta\lambda_{\mathrm{air}}$", edgecolor="#222222", lw=0.6)
    ax_b.bar(x_pos + w_bar, net_vals, width=w_bar, color=pc.PALETTE["navy"], label=r"耦合净漂移 $\Delta\lambda_{\mathrm{net}}$", edgecolor="#222222", lw=0.6)

    ax_b.axhline(0.0, color="#333333", lw=1.0)
    ax_b.set_xticks(x_pos)
    ax_b.set_xticklabels([sub_short[k] for k in sub_keys], fontsize=9.0, fontweight="bold")
    ax_b.set_ylabel(r"波长漂移量 $\Delta\lambda$ (nm)")
    ax_b.set_ylim(-0.23, 1.65)
    ax_b.set_title("(b) 55°C / 90% RH 漂移机制分解与主导权转换", fontsize=10.5)
    ax_b.legend(loc="upper right", fontsize=8.0, frameon=True)

    for idx_b, k in enumerate(sub_keys):
        net_v = net_vals[idx_b]
        va = "bottom" if net_v >= 0 else "top"
        dy_txt = 0.03 if net_v >= 0 else -0.035
        ax_b.text(
            idx_b + w_bar, net_v + dy_txt, f"{net_v:+.3f}\n({pt55[k]['dpx_center']:+.2f} px)",
            ha="center", va=va, fontsize=7.6, fontweight="bold", color=pc.PALETTE["navy"]
        )
    ax_b.annotate(
        "CTE 主导区 (正漂移)", xy=(0.55, 0.90), xytext=(0.95, 1.05),
        ha="center", fontsize=8.4, fontweight="bold", color=pc.PALETTE["vermilion"],
        bbox=dict(boxstyle="round,pad=0.25", fc="#FFF4EC", ec=pc.PALETTE["vermilion"], lw=0.8)
    )
    ax_b.annotate(
        "空气折射率主导区 (负漂移)\n熔融石英部分抵消 ~45% 空气漂移", xy=(2.25, -0.04), xytext=(2.35, 0.55),
        ha="center", fontsize=8.1, fontweight="bold", color=pc.PALETTE["blue"],
        bbox=dict(boxstyle="round,pad=0.25", fc="#EEF7FC", ec=pc.PALETTE["blue"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=pc.PALETTE["blue"], lw=1.0)
    )

    # Panel (c): Missed-Alarm Error for Target Fire Gases (CO 24 ppm & C2H4 15 ppm) at RH=90%
    ax_c = axes4[1, 0]
    for skey in sub_keys:
        c2_ret = curves_1d[skey]["c2h4_app_drift_only_ppm"] / c2_nom_ppm * 100.0
        co_ret = curves_1d[skey]["co_app_drift_only_ppm"] / co_nom_ppm * 100.0
        ax_c.plot(t_1d, c2_ret, color=sub_colors[skey], lw=2.2, ls="-", label=rf"{sub_short[skey]} ($\mathrm{{C_2H_4}}$ 15 ppm)")
        if skey in ("Al_6061_T6", "N_BK7", "Fused_Silica"):
            ax_c.plot(t_1d, co_ret, color=sub_colors[skey], lw=1.6, ls="--", label=f"{sub_short[skey]} (CO 24 ppm)")

    ax_c.axhline(10.0 / 15.0 * 100.0, color="#B22222", lw=1.3, ls=":")
    ax_c.axhspan(0.0, 10.0 / 15.0 * 100.0, color="#FFECEC", alpha=0.35, zorder=0)
    ax_c.text(
        48.5, 62.5, r"$\mathrm{C_2H_4}$ 10 ppm 预警线 (66.7%)",
        fontsize=7.8, color="#B22222", fontweight="bold", ha="center",
        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#B22222", alpha=0.90, lw=0.6)
    )
    ax_c.set_title("(c) 固定像元漂移引起的火灾气体漏报误差 (RH=90%, 纯光学漂移)", fontsize=10.5)
    ax_c.set_xlabel("矿井环境温度 T (°C)")
    ax_c.set_ylabel(r"名义像元表观浓度保持率 $C_{\mathrm{app}} / C_{\mathrm{true}}$ (%)")
    ax_c.set_xlim(20, 60)
    ax_c.set_ylim(0, 108)
    ax_c.legend(loc="lower left", bbox_to_anchor=(0.01, 0.01), fontsize=6.9, ncol=2, frameon=True, framealpha=0.94)

    # Panel (d): False-Alarm Concentration Error at C2H4 Nominal Pixel (1625 nm) from CH4 5000 ppm + H2O
    ax_d = axes4[1, 1]
    for skey in sub_keys:
        ax_d.plot(
            t_1d, curves_1d[skey]["c2h4_fa_ch4_drift_only_ppm"],
            color=sub_colors[skey], lw=2.2, label=rf"{sub_short[skey]} ($\mathrm{{CH_4}}$ 5000 ppm 漂移串扰)"
        )
    ax_d.plot(
        t_1d, curves_1d["Fused_Silica"]["c2h4_fa_h2o_ppm"],
        color=pc.PALETTE["purple"], lw=2.0, ls="-.", label=r"高湿 $\mathrm{H_2O}$ 基线等效干扰 (90% RH)"
    )
    ax_d.axhline(10.0, color="#B22222", lw=1.3, ls=":")
    ax_d.text(
        21.0, 22.0, r"$\mathrm{C_2H_4}$ 预警阈值 10 ppm",
        fontsize=7.8, color="#B22222", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85)
    )
    ax_d.set_title(r"(d) 零 $\mathrm{C_2H_4}$ 背景下的交叉误报等效浓度 (1625 nm 名义像元)", fontsize=10.5)
    ax_d.set_xlabel("矿井环境温度 T (°C)")
    ax_d.set_ylabel(r"误报等效 $\mathrm{C_2H_4}$ 浓度 $\Delta C_{\mathrm{FA}}$ (ppm)")
    ax_d.set_xlim(20, 60)
    ax_d.set_ylim(-15, 610)
    ax_d.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.94)

    # Zoomed inset placed cleanly in empty upper-left/mid region [0.07, 0.43, 0.32, 0.25]
    ax_d_ins = ax_d.inset_axes([0.07, 0.43, 0.32, 0.25])
    for skey in ["Fused_Silica", "ZERODUR_Class1"]:
        ax_d_ins.plot(t_1d, curves_1d[skey]["c2h4_fa_ch4_drift_only_ppm"], color=sub_colors[skey], lw=1.8)
    ax_d_ins.plot(t_1d, curves_1d["Fused_Silica"]["c2h4_fa_h2o_ppm"], color=pc.PALETTE["purple"], lw=1.8, ls="-.")
    ax_d_ins.axhline(10.0, color="#B22222", lw=1.0, ls=":")
    ax_d_ins.axhline(0.0, color="#888888", lw=0.7, ls=":")
    ax_d_ins.set_xlim(20, 60)
    ax_d_ins.set_ylim(-3.0, 16.0)
    ax_d_ins.set_title(r"低膨胀基底 vs $\mathrm{H_2O}$ 基线放大", fontsize=7.6, pad=2)
    ax_d_ins.tick_params(labelsize=7.5)
    ax_d_ins.grid(True, alpha=0.25)

    fig4.suptitle(
        "光栅基底热膨胀系数对波长漂移、主导机制转换及火灾气体漏报/误报的影响对比 (RH = 90%)",
        fontsize=12.5, fontweight="bold"
    )
    paths4 = pc.save_figure(fig4, "fig4_substrate_comparison")
    plt.close(fig4)

    # 6. Export exact numerical results to workspace/sim3_results.json
    results = {
        "metadata": {
            "T_ref_C": t_ref,
            "RH_ref_pct": rh_ref,
            "P_atm_kPa": env["P_atm_kPa"],
            "CO2_ppm": xc_ppm,
            "T_range_C": [float(t_grid_2d[0]), float(t_grid_2d[-1])],
            "RH_range_pct": [float(rh_grid_2d[0]), float(rh_grid_2d[-1])],
            "multipass_cell_length_m": cfg["optical_system"]["multipass_cell_length_m"],
            "grating_d0_nm": cfg["optical_system"]["grating_period_d0_nm"],
            "focal_length_mm": cfg["optical_system"]["focal_length_f_mm"],
            "pixel_pitch_um": cfg["optical_system"]["pixel_pitch_um"],
        },
        "local_reciprocal_dispersion": dispersions,
        "key_operating_points": key_point_results,
        "h2o_2d_summary": {
            "x_w_at_20C_40RH": float(xw_2d[0, 0]),
            "x_w_at_45C_90RH": float(pc.water_vapor_mole_fraction(45.0, 90.0, p_pa)),
            "x_w_at_55C_90RH": float(pc.water_vapor_mole_fraction(55.0, 90.0, p_pa)),
            "x_w_at_60C_95RH": float(xw_2d[-1, -1]),
            "A_h2o_1625nm_20C_40RH": float(A_h2o_c2_2d[0, 0]),
            "A_h2o_1625nm_55C_90RH": float(A_h2o_c2_2d[np.argmin(np.abs(rh_grid_2d - 90.0)), np.argmin(np.abs(t_grid_2d - 55.0))]),
            "A_h2o_1625nm_60C_95RH": float(A_h2o_c2_2d[-1, -1]),
            "A_h2o_1568nm_20C_40RH": float(A_h2o_co_2d[0, 0]),
            "A_h2o_1568nm_55C_90RH": float(A_h2o_co_2d[np.argmin(np.abs(rh_grid_2d - 90.0)), np.argmin(np.abs(t_grid_2d - 55.0))]),
            "A_h2o_1568nm_60C_95RH": float(A_h2o_co_2d[-1, -1]),
            "C_eq_h2o_c2h4_55C_90RH_ppm": float(C_eq_h2o_c2_2d[np.argmin(np.abs(rh_grid_2d - 90.0)), np.argmin(np.abs(t_grid_2d - 55.0))]),
            "C_eq_h2o_co_55C_90RH_ppm": float(C_eq_h2o_co_2d[np.argmin(np.abs(rh_grid_2d - 90.0)), np.argmin(np.abs(t_grid_2d - 55.0))]),
        },
        "curves_RH90_T20_to_60": {
            "T_C": t_1d.tolist(),
            "substrates": {
                skey: {k: v.tolist() for k, v in curves_1d[skey].items()}
                for skey in sub_keys
            },
        },
        "figures": {
            "fig3_env_drift_heatmap": paths3,
            "fig4_substrate_comparison": paths4,
        },
    }

    out_path = ROOT / "workspace" / "sim3_results.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("Sim 3 completed successfully.")
    print("Saved results:", out_path)
    print("Figures:", paths3, paths4)
    print("\n--- Summary at 55°C, 90% RH ---")
    for skey in sub_keys:
        s = key_point_results["55°C/90%"]["substrates"][skey]
        print(
            f"  {skey:15s}: dlam={s['dlam_center_nm']:+.4f} nm ({s['dpx_center']:+.3f} px) | "
            f"CO(24)->{s['co_24ppm_app_drift_only']:.2f} ppm ({s['co_24ppm_rel_err_drift_pct']:+.1f}%) | "
            f"C2H4(15)->{s['c2h4_15ppm_app_drift_only']:.2f} ppm ({s['c2h4_15ppm_rel_err_drift_pct']:+.1f}%) | "
            f"CH4_FA={s['c2h4_fa_ch4_drift_only_ppm']:+.1f} ppm | H2O_FA={s['c2h4_fa_h2o_ppm']:+.1f} ppm"
        )


if __name__ == "__main__":
    main()
