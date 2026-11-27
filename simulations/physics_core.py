"""Shared physical optics, Ciddor (1996) air index, and HITRAN spectral modeling core."""
from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
from scipy.special import wofz
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "workspace" / "config.json"

# Ciddor (1996) Appl. Opt. 35(9), 1566-1573 exact constants
CIDDOR = {
    "R_J_mol_K": 8.314510,
    "k0": 238.0185,
    "k1": 5792105.0,
    "k2": 57.362,
    "k3": 167917.0,
    "w0": 295.235,
    "w1": 2.6422,
    "w2": -0.032380,
    "w3": 0.004028,
    "svp_A": 1.2378847e-5,
    "svp_B": -1.9121316e-2,
    "svp_C": 33.93711047,
    "svp_D": -6343.1645,
    "f_alpha": 1.00062,
    "f_beta": 3.14e-8,
    "f_gamma": 5.6e-7,
    "Z_a0": 1.58123e-6,
    "Z_a1": -2.9331e-8,
    "Z_a2": 1.1043e-10,
    "Z_b0": 5.707e-6,
    "Z_b1": -2.051e-8,
    "Z_c0": 1.9898e-4,
    "Z_c1": -2.376e-6,
    "Z_d": 1.83e-11,
    "Z_e": -0.765e-8,
}


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def apply_pub_style() -> None:
    """Apply publication-grade Matplotlib style with verified Windows CJK fonts."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Noto Sans SC", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "font.size": 10.0,
        "axes.titlesize": 11.0,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.0,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 8.5,
        "axes.linewidth": 1.0,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "axes.grid": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


PALETTE = {
    "blue": "#0072B2",
    "vermilion": "#D55E00",
    "green": "#009E73",
    "orange": "#E69F00",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "navy": "#332288",
    "gray": "#5A6570",
}


def save_figure(fig: plt.Figure, stem: str) -> dict[str, str]:
    """Save figure as 300 DPI PNG + vector PDF + vector SVG in workspace/figures/."""
    fig_dir = ROOT / "workspace" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for ext in ("png", "pdf", "svg"):
        p = fig_dir / f"{stem}.{ext}"
        fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.08)
        paths[ext] = str(p)
    return paths


def ciddor_refractive_index(
    lam_um: float | np.ndarray,
    t_c: float,
    p_pa: float = 101325.0,
    rh_pct: float = 40.0,
    xc_ppm: float = 450.0,
) -> float | np.ndarray:
    """Compute humid air refractive index using Ciddor (1996) 5-step equations."""
    c = CIDDOR
    T = t_c + 273.15
    sigma = 1.0 / np.asarray(lam_um, dtype=float)

    n_as_m1 = (c["k1"] / (c["k0"] - sigma**2) + c["k3"] / (c["k2"] - sigma**2)) * 1e-8
    n_axs_m1 = n_as_m1 * (1.0 + 0.534e-6 * (xc_ppm - 450.0))
    n_ws_m1 = 1.022 * (
        c["w0"] + c["w1"] * sigma**2 + c["w2"] * sigma**4 + c["w3"] * sigma**6
    ) * 1e-8

    p_sv = math.exp(c["svp_A"] * T**2 + c["svp_B"] * T + c["svp_C"] + c["svp_D"] / T)
    f_pt = c["f_alpha"] + c["f_beta"] * p_pa + c["f_gamma"] * (t_c**2)
    x_w = f_pt * (rh_pct / 100.0) * (p_sv / p_pa)

    def _Z(Tk: float, tc: float, p: float, xw: float) -> float:
        r = p / Tk
        return (
            1.0
            - r * (
                c["Z_a0"] + c["Z_a1"] * tc + c["Z_a2"] * tc**2
                + (c["Z_b0"] + c["Z_b1"] * tc) * xw
                + (c["Z_c0"] + c["Z_c1"] * tc) * (xw**2)
            )
            + (r**2) * (c["Z_d"] + c["Z_e"] * (xw**2))
        )

    R = c["R_J_mol_K"]
    Ma = 1e-3 * (28.9635 + 12.011e-6 * (xc_ppm - 400.0))
    Mw = 0.018015
    Z = _Z(T, t_c, p_pa, x_w)
    rho_a = (p_pa * Ma * (1.0 - x_w)) / (Z * R * T)
    rho_w = (p_pa * Mw * x_w) / (Z * R * T)

    rho_axs = (101325.0 * Ma) / (_Z(288.15, 15.0, 101325.0, 0.0) * R * 288.15)
    rho_ws = (1333.0 * Mw) / (_Z(293.15, 20.0, 1333.0, 1.0) * R * 293.15)

    n = 1.0 + (rho_a / rho_axs) * n_axs_m1 + (rho_w / rho_ws) * n_ws_m1
    return float(n) if np.ndim(lam_um) == 0 else n


def water_vapor_mole_fraction(t_c: float, rh_pct: float, p_pa: float = 101325.0) -> float:
    """Compute physical H2O mole fraction x_w from (T, RH, P)."""
    c = CIDDOR
    T = t_c + 273.15
    p_sv = math.exp(c["svp_A"] * T**2 + c["svp_B"] * T + c["svp_C"] + c["svp_D"] / T)
    f_pt = c["f_alpha"] + c["f_beta"] * p_pa + c["f_gamma"] * (t_c**2)
    return f_pt * (rh_pct / 100.0) * (p_sv / p_pa)


def load_hitran_lines(gas: str) -> dict[str, np.ndarray]:
    """Load cached HITRAN .data/.header table for CO, CH4, or H2O."""
    import hapi

    db_dir = str((ROOT / "workspace" / "hitran_data").resolve())
    hapi.db_begin(db_dir)
    cols = {}
    for col in ["nu", "sw", "gamma_air", "gamma_self", "elower", "n_air", "delta_air"]:
        cols[col] = np.asarray(hapi.getColumn(gas, col), dtype=float)
    return cols


def voigt_cross_section_cm2(
    nu_grid_cm1: np.ndarray,
    lines: dict[str, np.ndarray],
    mol_mass_g: float,
    T_K: float = 296.0,
    P_atm: float = 1.0,
    wing_cm1: float = 20.0,
    min_sw: float = 1e-27,
) -> np.ndarray:
    """Fast vectorized Voigt absorption cross-section (cm^2/molecule) on uniform nu grid."""
    mask = lines["sw"] >= min_sw
    nu0 = lines["nu"][mask] + lines["delta_air"][mask] * P_atm
    sw0 = lines["sw"][mask]
    gamma_air = lines["gamma_air"][mask]
    n_air = lines["n_air"][mask]
    elower = lines["elower"][mask]

    c2 = 1.4387769
    T_ref = 296.0
    boltz = np.exp(-c2 * elower * (1.0 / T_K - 1.0 / T_ref))
    stim = (1.0 - np.exp(-c2 * nu0 / T_K)) / (1.0 - np.exp(-c2 * nu0 / T_ref))
    sw = sw0 * ((T_ref / T_K) ** 1.5) * boltz * stim

    gamma_L = gamma_air * P_atm * ((T_ref / T_K) ** n_air)
    alpha_D = 3.58116e-7 * nu0 * np.sqrt(T_K / mol_mass_g)

    sigma = np.zeros_like(nu_grid_cm1, dtype=float)
    dnu = abs(nu_grid_cm1[1] - nu_grid_cm1[0])
    half_pts = int(wing_cm1 / dnu)
    n_grid = len(nu_grid_cm1)
    nu_min = nu_grid_cm1[0]

    sqrt_ln2 = math.sqrt(math.log(2.0))
    sqrt_pi = math.sqrt(math.pi)

    for i in range(len(nu0)):
        center = nu0[i]
        idx_c = int(round((center - nu_min) / dnu))
        i0 = max(0, idx_c - half_pts)
        i1 = min(n_grid, idx_c + half_pts + 1)
        if i0 >= i1:
            continue
        x_seg = (nu_grid_cm1[i0:i1] - center) * sqrt_ln2 / alpha_D[i]
        y_val = gamma_L[i] * sqrt_ln2 / alpha_D[i]
        V = np.real(wofz(x_seg + 1j * y_val)) * sqrt_ln2 / (alpha_D[i] * sqrt_pi)
        sigma[i0:i1] += sw[i] * V
    return sigma


def c2h4_cross_section_cm2(lam_nm: np.ndarray, cfg: dict | None = None) -> np.ndarray:
    """Calibrated P/Q/R rovibrational envelope for C2H4 (v5+v9 band, ~1625 nm)."""
    c = (cfg or load_config())["gases"]["C2H4"]
    peak_sigma = c["peak_cross_section_cm2_mol"]
    lam0 = c["peak_wavelength_nm"]
    sig_q = c["q_branch_sigma_nm"]
    lam_p = c["p_branch_center_nm"]
    lam_r = c["r_branch_center_nm"]

    q_branch = 0.72 * np.exp(-0.5 * ((lam_nm - lam0) / sig_q) ** 2)
    q_branch *= 1.0 + 0.14 * np.cos(2.0 * np.pi * (lam_nm - lam0) / 0.52) * np.exp(-0.5 * ((lam_nm - lam0) / 1.8) ** 2)
    r_branch = 0.30 * np.exp(-0.5 * ((lam_nm - lam_r) / 3.2) ** 2)
    p_branch = 0.28 * np.exp(-0.5 * ((lam_nm - lam_p) / 3.4) ** 2)
    tail_band = 0.10 * np.exp(-0.5 * ((lam_nm - 1650.0) / 10.0) ** 2)
    env = q_branch + r_branch + p_branch + tail_band
    return peak_sigma * (env / np.max(env))


def h2o_nir_wing_absorbance_coeff(lam_nm: np.ndarray, x_w: float, P_atm: float = 1.0, T_K: float = 296.0) -> np.ndarray:
    """Physical continuum/wing absorption from 1.34-1.50 um strong H2O band into 1550-1680 nm."""
    n_loschmidt = (P_atm * 101325.0) / (1.380649e-23 * T_K) * 1e-6
    nu_cm1 = 1e7 / lam_nm
    S_eff = 2.5e-18
    gamma_eff = 0.08 * P_atm
    wing_sigma = (S_eff / math.pi) * gamma_eff / ((7180.0 - nu_cm1) ** 2 + gamma_eff**2)
    return n_loschmidt * x_w * wing_sigma


def grating_instrument_kernel(
    dlam_grid: np.ndarray,
    lam_center_nm: float,
    N_grooves: int,
    d_nm: float,
    theta_i_rad: float,
    f_mm: float,
    slit_width_um: float,
    k_order: int = 1,
) -> np.ndarray:
    """
    Normalized grating instrument line shape (ILS) kernel combining:
    1) Multi-slit Fraunhofer diffraction intensity I(theta) ~ sinc^2(alpha) * (sin(N*beta)/sin(beta))^2
    2) Entrance slit geometric boxcar broadening mapped via reciprocal linear dispersion.
    """
    sin_beta0 = k_order * lam_center_nm / d_nm - math.sin(theta_i_rad)
    beta0 = math.asin(np.clip(sin_beta0, -0.9999, 0.9999))
    dtheta = (k_order * dlam_grid) / (d_nm * math.cos(beta0))
    beta = beta0 + dtheta

    phi = math.pi * d_nm * (math.sin(theta_i_rad) + np.sin(beta)) / lam_center_nm
    sin_phi = np.sin(phi)
    with np.errstate(divide="ignore", invalid="ignore"):
        interf = np.where(np.abs(sin_phi) < 1e-9, float(N_grooves) ** 2, (np.sin(N_grooves * phi) / sin_phi) ** 2)
    a_nm = 0.65 * d_nm
    alpha = math.pi * a_nm * (math.sin(theta_i_rad) + np.sin(beta)) / lam_center_nm
    with np.errstate(divide="ignore", invalid="ignore"):
        single_slit = np.where(np.abs(alpha) < 1e-9, 1.0, (np.sin(alpha) / alpha) ** 2)
    diff_psf = single_slit * interf
    diff_psf /= np.sum(diff_psf)

    inv_disp_nm_per_mm = d_nm * math.cos(beta0) / (k_order * f_mm)
    slit_nm = (slit_width_um * 1e-3) * inv_disp_nm_per_mm
    if slit_nm > (dlam_grid[1] - dlam_grid[0]):
        slit_box = np.where(np.abs(dlam_grid) <= 0.5 * slit_nm, 1.0, 0.0)
        slit_box /= np.sum(slit_box)
        ils = np.convolve(diff_psf, slit_box, mode="same")
    else:
        ils = diff_psf
    ils /= np.sum(ils)
    return ils
