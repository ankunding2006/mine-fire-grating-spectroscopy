"""Sim 1: Diffraction grating kinematics, normal-incidence evanescent cutoff,
k=2 order-overlap / Free Spectral Range (FSR), and 512-pixel InGaAs focal-plane
mapping for the crossed Czerny-Turner mine-fire NIR spectrograph (1550-1680 nm).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from physics_core import PALETTE, ROOT, apply_pub_style, load_config, save_figure


def grating_sin_theta(
    lam_nm: np.ndarray | float,
    d_nm: float,
    theta_i_deg: float,
    k_order: int,
) -> np.ndarray | float:
    """Compute sin(theta_k) = k * lam / d - sin(theta_i)."""
    sin_ti = math.sin(math.radians(theta_i_deg))
    return (k_order * np.asarray(lam_nm, dtype=float)) / d_nm - sin_ti


def compute_oblique_metrics(
    lam_nm: float,
    d_nm: float,
    theta_i_deg: float,
    f_mm: float,
    pixel_pitch_um: float,
    n_pixels: int,
    theta_center_rad: float,
    k_order: int = 1,
) -> dict:
    """Compute exact diffraction and flat focal-plane metrics at one wavelength."""
    sin_tk = float(grating_sin_theta(lam_nm, d_nm, theta_i_deg, k_order))
    if abs(sin_tk) >= 1.0:
        return {
            "wavelength_nm": float(lam_nm),
            "sin_theta_k": round(sin_tk, 6),
            "evanescent": True,
            "theta_k_deg": None,
            "angular_dispersion_rad_per_nm": None,
            "angular_dispersion_mrad_per_nm": None,
            "angular_dispersion_deg_per_nm": None,
            "reciprocal_linear_dispersion_nm_per_mm": None,
            "reciprocal_linear_dispersion_nm_per_pixel": None,
            "focal_plane_x_mm": None,
            "pixel_index": None,
            "pixel_index_rounded": None,
            "within_detector": False,
        }

    tk_rad = math.asin(sin_tk)
    tk_deg = math.degrees(tk_rad)

    # Angular dispersion: d(theta_k)/d(lambda) = k / (d * cos(theta_k))
    dtheta_dlam_rad_nm = k_order / (d_nm * math.cos(tk_rad))
    dtheta_dlam_mrad_nm = dtheta_dlam_rad_nm * 1000.0
    dtheta_dlam_deg_nm = math.degrees(dtheta_dlam_rad_nm)

    # Flat focal plane perpendicular to central ray (theta_center_rad): x = f * tan(theta_k - theta_c)
    delta_theta = tk_rad - theta_center_rad
    x_mm = f_mm * math.tan(delta_theta)

    # Exact reciprocal linear dispersion on flat detector plane:
    # dx/dlambda = (f / cos^2(delta_theta)) * dtheta/dlambda
    dlam_dx_nm_mm = (d_nm * math.cos(tk_rad) / (k_order * f_mm)) * (math.cos(delta_theta) ** 2)
    pitch_mm = pixel_pitch_um * 1e-3
    dlam_dpx_nm_px = dlam_dx_nm_mm * pitch_mm

    # Pixel coordinate (0..511, midpoint between 255 and 256 at x=0)
    px_idx = x_mm / pitch_mm + 0.5 * (n_pixels - 1)
    half_det_mm = 0.5 * n_pixels * pitch_mm
    within_det = (-half_det_mm) <= x_mm <= half_det_mm

    return {
        "wavelength_nm": float(lam_nm),
        "sin_theta_k": round(sin_tk, 6),
        "evanescent": False,
        "theta_k_deg": round(tk_deg, 5),
        "angular_dispersion_rad_per_nm": float(f"{dtheta_dlam_rad_nm:.8e}"),
        "angular_dispersion_mrad_per_nm": round(dtheta_dlam_mrad_nm, 5),
        "angular_dispersion_deg_per_nm": round(dtheta_dlam_deg_nm, 6),
        "reciprocal_linear_dispersion_nm_per_mm": round(dlam_dx_nm_mm, 5),
        "reciprocal_linear_dispersion_nm_per_pixel": round(dlam_dpx_nm_px, 6),
        "focal_plane_x_mm": round(x_mm, 5),
        "pixel_index": round(px_idx, 3),
        "pixel_index_rounded": int(round(px_idx)),
        "within_detector": bool(within_det),
    }


def compute_normal_metrics(lam_nm: float, d_nm: float, k_order: int = 1) -> dict:
    """Compute normal-incidence (theta_i = 0 deg) grating metrics for comparison."""
    sin_tk = float(grating_sin_theta(lam_nm, d_nm, 0.0, k_order))
    if abs(sin_tk) >= 1.0:
        return {
            "wavelength_nm": float(lam_nm),
            "sin_theta_k": round(sin_tk, 6),
            "evanescent": True,
            "theta_k_deg": None,
            "angular_dispersion_mrad_per_nm": None,
            "angular_dispersion_deg_per_nm": None,
            "note": "sin(theta_k) >= 1: evanescent cutoff (cannot propagate)",
        }
    tk_rad = math.asin(sin_tk)
    tk_deg = math.degrees(tk_rad)
    dtheta_rad_nm = k_order / (d_nm * math.cos(tk_rad))
    return {
        "wavelength_nm": float(lam_nm),
        "sin_theta_k": round(sin_tk, 6),
        "evanescent": False,
        "theta_k_deg": round(tk_deg, 5),
        "angular_dispersion_mrad_per_nm": round(dtheta_rad_nm * 1000.0, 5),
        "angular_dispersion_deg_per_nm": round(math.degrees(dtheta_rad_nm), 6),
        "note": "Propagating" if tk_deg < 80.0 else "Near-grazing (>80 deg), severe nonlinearity",
    }


def main() -> None:
    cfg = load_config()
    opt = cfg["optical_system"]
    band = cfg["spectral_band"]
    gases = cfg["gases"]

    G_l_mm = float(opt["groove_density_l_mm"])      # 600.0 lines/mm
    d0_nm = 1.0e6 / G_l_mm                          # 1666.666667 nm
    theta_i_deg = float(opt["incidence_angle_deg"]) # 15.0 deg
    f_mm = float(opt["focal_length_f_mm"])          # 100.0 mm
    k_order = int(opt["diffraction_order_m"])       # +1
    n_pixels = int(opt["detector_pixels"])          # 512
    pitch_um = float(opt["pixel_pitch_um"])         # 25.0 um
    pitch_mm = pitch_um * 1e-3                      # 0.025 mm
    det_len_mm = float(opt["detector_length_mm"])   # 12.8 mm

    lam_min = float(band["lambda_min_nm"])          # 1550.0 nm
    lam_center = float(band["lambda_center_nm"])    # 1615.0 nm
    lam_max = float(band["lambda_max_nm"])          # 1680.0 nm

    sin_tc = float(grating_sin_theta(lam_center, d0_nm, theta_i_deg, k_order))
    theta_c_rad = math.asin(sin_tc)

    # All 9 required wavelengths
    target_items = [
        ("Band_min", lam_min, "1550 nm 波段下限"),
        ("H2O_near_CO", float(gases["H2O"]["interference_near_CO_nm"]), "H2O 干扰线 (近CO)"),
        ("CO_peak", float(gases["CO"]["peak_wavelength_nm"]), "CO 3←0 主峰"),
        ("Band_center", lam_center, "1615 nm 中心波长"),
        ("C2H4_peak", float(gases["C2H4"]["peak_wavelength_nm"]), "C2H4 ν5+ν9 Q支"),
        ("CH4_peak1", float(gases["CH4"]["peak_wavelength_nm"]), "CH4 2ν3 主峰"),
        ("CH4_peak2", float(gases["CH4"]["secondary_peaks_nm"][1]), "CH4 2ν3 次峰"),
        ("H2O_peak", float(gases["H2O"]["peak_wavelength_nm"]), "H2O 1675 nm 峰"),
        ("Band_max", lam_max, "1680 nm 波段上限"),
    ]

    oblique_points = {}
    normal_points = {}
    for key, lam_val, desc in target_items:
        m_obl = compute_oblique_metrics(
            lam_val, d0_nm, theta_i_deg, f_mm, pitch_um, n_pixels, theta_c_rad, k_order=k_order
        )
        m_obl["label"] = desc
        oblique_points[key] = m_obl

        m_norm = compute_normal_metrics(lam_val, d0_nm, k_order=k_order)
        m_norm["label"] = desc
        normal_points[key] = m_norm

    # Cutoff & FSR / Order-overlap analysis
    cutoff_k1_normal_nm = d0_nm
    cutoff_k1_oblique_nm = d0_nm * (1.0 + math.sin(math.radians(theta_i_deg)))
    cutoff_k2_oblique_nm = (d0_nm / 2.0) * (1.0 + math.sin(math.radians(theta_i_deg)))

    k2_inband_min_sin = float(grating_sin_theta(lam_min, d0_nm, theta_i_deg, 2))
    k2_inband_max_sin = float(grating_sin_theta(lam_max, d0_nm, theta_i_deg, 2))
    k2_alias_min_nm = lam_min / 2.0  # 775.0 nm
    k2_alias_max_nm = lam_max / 2.0  # 840.0 nm
    k3_alias_min_nm = lam_min / 3.0  # 516.667 nm
    k3_alias_max_nm = lam_max / 3.0  # 560.0 nm

    # Detector mapping summary
    x_min_mm = oblique_points["Band_min"]["focal_plane_x_mm"]
    x_max_mm = oblique_points["Band_max"]["focal_plane_x_mm"]
    span_mm = x_max_mm - x_min_mm
    px_min = oblique_points["Band_min"]["pixel_index"]
    px_max = oblique_points["Band_max"]["pixel_index"]
    px_span = px_max - px_min
    left_margin_mm = x_min_mm - (-0.5 * det_len_mm)
    right_margin_mm = (0.5 * det_len_mm) - x_max_mm
    left_margin_px = left_margin_mm / pitch_mm
    right_margin_px = right_margin_mm / pitch_mm

    results = {
        "grating_and_geometry": {
            "configuration": opt["configuration"],
            "groove_density_l_mm": G_l_mm,
            "grating_period_d0_nm": round(d0_nm, 6),
            "grating_period_d0_um": round(d0_nm * 1e-3, 6),
            "incidence_angle_deg": theta_i_deg,
            "focal_length_f_mm": f_mm,
            "diffraction_order_k": k_order,
            "detector_pixels": n_pixels,
            "pixel_pitch_um": pitch_um,
            "detector_length_mm": det_len_mm,
            "theta_center_1615nm_deg": round(math.degrees(theta_c_rad), 5),
        },
        "cutoff_and_order_overlap_analysis": {
            "normal_incidence_k1_cutoff_nm": round(cutoff_k1_normal_nm, 4),
            "normal_incidence_cutoff_explanation": (
                "At theta_i = 0 deg, d*sin(theta_1) = lambda gives sin(theta_1) >= 1 for lambda >= d0 = 1666.667 nm. "
                "Near-1666 nm CH4 lines suffer extreme grazing dispersion (theta_1 -> 90 deg), while H2O (1675.494 nm, "
                "sin=1.0053) and the upper band (1666.67-1680 nm, sin=1.0080) are strictly evanescent."
            ),
            "oblique_incidence_k1_cutoff_nm": round(cutoff_k1_oblique_nm, 4),
            "oblique_incidence_k2_cutoff_nm": round(cutoff_k2_oblique_nm, 4),
            "inband_k2_sin_theta_range": [round(k2_inband_min_sin, 5), round(k2_inband_max_sin, 5)],
            "inband_k2_evanescent": True,
            "k2_shortwave_overlap_band_nm": [round(k2_alias_min_nm, 3), round(k2_alias_max_nm, 3)],
            "k3_shortwave_overlap_band_nm": [round(k3_alias_min_nm, 3), round(k3_alias_max_nm, 3)],
            "free_spectral_range_k1_from_1550nm_range_nm": [lam_min, 2.0 * lam_min],
            "free_spectral_range_k1_nm": lam_min,
            "free_spectral_range_k2_octave_nm": [k2_alias_min_nm, lam_min],
            "order_sorting_filter_min_cutoff_nm": k2_alias_max_nm,
            "order_sorting_filter_recommended_nm": "LP >= 1100 nm (standard Si/InGaAs long-pass) or LP >= 1500 nm / BP 1550-1680 nm",
        },
        "detector_mapping_summary": {
            "band_min_x_mm": x_min_mm,
            "band_max_x_mm": x_max_mm,
            "active_spectral_span_mm": round(span_mm, 5),
            "band_min_pixel": px_min,
            "band_max_pixel": px_max,
            "active_pixel_span": round(px_span, 3),
            "detector_utilization_pct": round(100.0 * span_mm / det_len_mm, 2),
            "left_margin_mm": round(left_margin_mm, 5),
            "right_margin_mm": round(right_margin_mm, 5),
            "left_margin_pixels": round(left_margin_px, 2),
            "right_margin_pixels": round(right_margin_px, 2),
        },
        "oblique_incidence_points": oblique_points,
        "normal_incidence_comparison": normal_points,
    }

    out_json = ROOT / "workspace" / "sim1_results.json"
    with out_json.open("w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # Publication-grade Figure 1: 2-row spacious layout (zero overlap!)
    # ------------------------------------------------------------------
    apply_pub_style()
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(11.2, 10.4), gridspec_kw={"height_ratios": [1.0, 1.16], "hspace": 0.56}
    )

    # === Panel A: Diffraction Angle vs Wavelength (Normal vs Oblique + k=2 Overlap) ===
    lam_grid_k1_norm = np.linspace(1000.0, d0_nm - 1e-4, 1500)
    theta_k1_norm = np.degrees(np.arcsin(grating_sin_theta(lam_grid_k1_norm, d0_nm, 0.0, 1)))

    lam_grid_k1_obl = np.linspace(1000.0, 1715.0, 1000)
    theta_k1_obl = np.degrees(np.arcsin(grating_sin_theta(lam_grid_k1_obl, d0_nm, theta_i_deg, 1)))

    lam_grid_k2_obl = np.linspace(740.0, cutoff_k2_oblique_nm - 1e-4, 1000)
    theta_k2_obl = np.degrees(np.arcsin(grating_sin_theta(lam_grid_k2_obl, d0_nm, theta_i_deg, 2)))

    th_win_min = oblique_points["Band_min"]["theta_k_deg"]
    th_win_max = oblique_points["Band_max"]["theta_k_deg"]

    # Shaded regions behind curves
    ax1.axhspan(th_win_min, th_win_max, color=PALETTE["sky"], alpha=0.18, zorder=0)
    ax1.axhline(th_win_min, color=PALETTE["sky"], lw=0.9, ls=":", alpha=0.8)
    ax1.axhline(th_win_max, color=PALETTE["sky"], lw=0.9, ls=":", alpha=0.8)
    ax1.axvspan(k2_alias_min_nm, k2_alias_max_nm, color=PALETTE["orange"], alpha=0.20, zorder=0)
    ax1.axvspan(lam_min, lam_max, color=PALETTE["green"], alpha=0.14, zorder=0)
    ax1.axvspan(d0_nm, 1730.0, color=PALETTE["vermilion"], alpha=0.12, zorder=0)

    # Curves
    ax1.plot(lam_grid_k1_obl, theta_k1_obl, color=PALETTE["blue"], lw=2.3,
             label=r"斜入射 $k=+1$ ($\theta_i=15^\circ$, Czerny-Turner)")
    ax1.plot(lam_grid_k1_norm, theta_k1_norm, color=PALETTE["vermilion"], lw=2.1, ls="--",
             label=r"正入射 $k=+1$ ($\theta_i=0^\circ$, 截止 $\lambda_c=d_0=1666.7\ \mathrm{nm}$)")
    ax1.plot(lam_grid_k2_obl, theta_k2_obl, color=PALETTE["orange"], lw=2.1, ls="-.",
             label=r"斜入射 $k=+2$ ($\theta_i=15^\circ$, 截止 $1049.0\ \mathrm{nm}$)")

    ax1.axvline(d0_nm, color=PALETTE["vermilion"], lw=1.3, ls=":")
    ax1.axvline(cutoff_k2_oblique_nm, color=PALETTE["orange"], lw=1.1, ls=":", alpha=0.8)

    # Highlight active k=1 segment & overlapping k=2 segment
    lam_act1 = np.linspace(lam_min, lam_max, 200)
    th_act1 = np.degrees(np.arcsin(grating_sin_theta(lam_act1, d0_nm, theta_i_deg, 1)))
    ax1.plot(lam_act1, th_act1, color=PALETTE["navy"], lw=3.8, zorder=4)

    lam_act2 = np.linspace(k2_alias_min_nm, k2_alias_max_nm, 200)
    th_act2 = np.degrees(np.arcsin(grating_sin_theta(lam_act2, d0_nm, theta_i_deg, 2)))
    ax1.plot(lam_act2, th_act2, color="#B24700", lw=3.6, zorder=4)

    # Non-overlapping annotations placed cleanly in open quadrants
    ax1.annotate(
        "k=2 级次重叠区\n(775–840 nm)\n同角度/同像元混叠!",
        xy=(807.5, 45.3), xytext=(835, 13.5),
        fontsize=8.4, fontweight="bold", color="#9A3B00",
        bbox=dict(boxstyle="round,pad=0.28", fc="#FFF6EC", ec=PALETTE["orange"], lw=0.9),
        arrowprops=dict(arrowstyle="->", color="#9A3B00", lw=1.1, connectionstyle="arc3,rad=-0.15"),
    )
    ax1.annotate(
        "长通滤光片截止要求\nLP ≥ 1100 nm (或 1500 nm)\n阻断 <840 nm 二级衍射\nFSR(k=1) = 1550 nm",
        xy=(1100, 45.3), xytext=(1115, 12.5),
        fontsize=8.2, color="#1F3B4D",
        bbox=dict(boxstyle="round,pad=0.28", fc="#F4FAFD", ec=PALETTE["sky"], lw=0.9),
        arrowprops=dict(arrowstyle="->", color=PALETTE["blue"], lw=1.0),
    )
    ax1.annotate(
        "正入射倏逝截止\n" + r"$\lambda \geq d_0 = 1666.7\ \mathrm{nm}$" + "\n" + r"($\sin\theta_1 \geq 1$, 无法衍射)",
        xy=(1666.7, 87.5), xytext=(1340, 80.5),
        fontsize=8.3, fontweight="bold", color=PALETTE["vermilion"],
        bbox=dict(boxstyle="round,pad=0.28", fc="#FFF3EE", ec=PALETTE["vermilion"], lw=0.9),
        arrowprops=dict(arrowstyle="->", color=PALETTE["vermilion"], lw=1.1),
    )
    ax1.annotate(
        f"工作波段 1550–1680 nm\n$\\theta_1 = {th_win_min:.2f}^\\circ\\text{{–}}{th_win_max:.2f}^\\circ$\n(InGaAs 阵列接收角窗)",
        xy=(1615.0, 45.25), xytext=(1430, 14.5),
        fontsize=8.3, fontweight="bold", color=PALETTE["navy"],
        bbox=dict(boxstyle="round,pad=0.28", fc="#EEF4FA", ec=PALETTE["navy"], lw=0.9),
        arrowprops=dict(arrowstyle="->", color=PALETTE["navy"], lw=1.1, connectionstyle="arc3,rad=-0.12"),
    )

    ax1.set_xlim(740, 1730)
    ax1.set_ylim(8, 94)
    ax1.set_xlabel("入射波长 $\\lambda$ (nm)", fontweight="bold")
    ax1.set_ylabel("衍射角 $\\theta_k$ (deg)", fontweight="bold")
    ax1.set_title("(a) 光栅衍射角分布、正入射倏逝截止与 $k=1/k=2$ 级次重叠 (FSR 分析)", loc="left", pad=8)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.93, edgecolor="#CCCCCC")

    # === Panel B: 512-pixel InGaAs Focal-Plane Mapping & Reciprocal Dispersion ===
    x_grid = np.linspace(x_min_mm, x_max_mm, 500)
    delta_th_grid = np.arctan(x_grid / f_mm)
    tk_grid = theta_c_rad + delta_th_grid
    lam_fp_grid = d0_nm * (math.sin(math.radians(theta_i_deg)) + np.sin(tk_grid)) / k_order
    dlam_dx_grid = (d0_nm * np.cos(tk_grid) / (k_order * f_mm)) * (np.cos(delta_th_grid) ** 2)

    half_det = 0.5 * det_len_mm  # 6.40 mm
    ax2.axvspan(-half_det, x_min_mm, color="#D8DEE4", alpha=0.55, zorder=0)
    ax2.axvspan(x_max_mm, half_det, color="#D8DEE4", alpha=0.55, zorder=0)
    ax2.axvline(-half_det, color="#333333", lw=1.4, ls="-")
    ax2.axvline(half_det, color="#333333", lw=1.4, ls="-")
    ax2.axvline(0.0, color="#888888", lw=0.9, ls=":")

    l1, = ax2.plot(x_grid, lam_fp_grid, color=PALETTE["blue"], lw=2.5, label="焦面波长映射 $\\lambda(x)$ (左轴)")
    ax2.set_xlim(-6.80, 6.80)
    ax2.set_ylim(1528, 1706)
    ax2.set_xlabel("焦面位置 $x$ (mm，以 $\\lambda_c = 1615$ nm 为原点 $x=0$)", fontweight="bold")
    ax2.set_ylabel("波长 $\\lambda$ (nm)", fontweight="bold", color=PALETTE["blue"])
    ax2.tick_params(axis="y", labelcolor=PALETTE["blue"])

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.grid(False)
    l2, = ax2_r.plot(x_grid, dlam_dx_grid, color=PALETTE["purple"], lw=2.0, ls="--",
                     label="线色散倒数 $d\\lambda/dx$ (右轴, nm/mm)")
    ax2_r.set_ylim(10.0, 13.8)
    ax2_r.set_ylabel("线色散倒数 $d\\lambda/dx$ (nm/mm)", fontweight="bold", color=PALETTE["purple"])
    ax2_r.tick_params(axis="y", labelcolor=PALETTE["purple"])
    # Ensure ax2 curves/annotations render cleanly above ax2_r dashed curve
    ax2.set_zorder(ax2_r.get_zorder() + 1)
    ax2.patch.set_visible(False)

    ax2_top = ax2.twiny()
    ax2_top.spines["right"].set_visible(False)
    ax2_top.set_xlim(-6.80, 6.80)
    px_ticks = [0, 64, 128, 192, 255.5, 320, 384, 448, 511]
    px_tick_x = [(p - 255.5) * pitch_mm for p in px_ticks]
    px_tick_labels = ["0", "64", "128", "192", "255.5", "320", "384", "448", "511"]
    ax2_top.set_xticks(px_tick_x)
    ax2_top.set_xticklabels(px_tick_labels, fontsize=8.5)
    ax2_top.set_xlabel("512 元 InGaAs 线阵像元索引 (25 μm/像元, 总长 12.80 mm)", fontweight="bold", labelpad=7)

    # Margin annotations placed cleanly inside unused sensor zones
    ax2.text(-5.90, 1620, f"左余量\n{left_margin_mm:.2f} mm\n(~{left_margin_px:.0f} px)",
             ha="center", va="center", fontsize=7.8, color="#444444",
             bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#999999", alpha=0.92))
    ax2.text(6.06, 1554, f"右余量\n{right_margin_mm:.2f} mm\n(~{right_margin_px:.1f} px)",
             ha="center", va="bottom", fontsize=7.8, color="#444444",
             bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#999999", alpha=0.92))

    # Carefully staggered labels for all 9 key wavelengths (zero overlap!)
    marker_specs = [
        ("Band_min", "#333333", "s", (24, -10), "left", "top"),
        ("H2O_near_CO", PALETTE["sky"], "v", (-12, 22), "right", "bottom"),
        ("CO_peak", PALETTE["vermilion"], "o", (26, -18), "left", "top"),
        ("Band_center", PALETTE["navy"], "D", (-18, 24), "right", "bottom"),
        ("C2H4_peak", PALETTE["green"], "^", (22, -20), "left", "top"),
        ("CH4_peak1", PALETTE["orange"], "o", (-24, 18), "right", "bottom"),
        ("CH4_peak2", "#9A6300", "P", (24, -20), "left", "top"),
        ("H2O_peak", PALETTE["sky"], "v", (-32, 10), "right", "bottom"),
        ("Band_max", "#333333", "s", (-12, -38), "right", "top"),
    ]
    short_names = {
        "Band_min": "1550.0 nm",
        "H2O_near_CO": "H2O 1566.1",
        "CO_peak": "CO 1568.0",
        "Band_center": "中心 1615.0",
        "C2H4_peak": "C2H4 1625.0",
        "CH4_peak1": "CH4 1651.0",
        "CH4_peak2": "CH4 1653.7",
        "H2O_peak": "H2O 1675.5",
        "Band_max": "1680.0 nm",
    }

    for key, col, mk, offset_pts, ha, va in marker_specs:
        pt = oblique_points[key]
        xv = pt["focal_plane_x_mm"]
        yv = pt["wavelength_nm"]
        px_v = pt["pixel_index"]
        ax2.axvline(xv, color=col, lw=0.75, ls=":", alpha=0.55)
        ax2.scatter([xv], [yv], color=col, marker=mk, s=46, zorder=6, edgecolors="white", linewidths=0.7)
        txt = f"{short_names[key]}\n(px {px_v:.1f}, {xv:+.2f} mm)"
        ax2.annotate(
            txt,
            xy=(xv, yv),
            xytext=offset_pts,
            textcoords="offset points",
            ha=ha,
            va=va,
            fontsize=7.6,
            fontweight="bold" if key in ("CO_peak", "C2H4_peak", "CH4_peak1") else "normal",
            color=col,
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=col, alpha=0.98, lw=0.75),
            arrowprops=dict(arrowstyle="-", color=col, lw=0.85, shrinkA=0, shrinkB=3),
            zorder=8,
        )

    lines_b = [l1, l2]
    labels_b = [l.get_label() for l in lines_b]
    ax2.legend(lines_b, labels_b, loc="upper left", bbox_to_anchor=(0.08, 0.98),
               frameon=True, facecolor="white", framealpha=0.93, edgecolor="#CCCCCC")

    ax2.set_title(
        f"(b) 焦面色散映射与 512 元 InGaAs 像元定位 (利用率 {100.0*span_mm/det_len_mm:.1f}%, "
        f"中心约 {oblique_points['Band_center']['reciprocal_linear_dispersion_nm_per_pixel']:.3f} nm/px)",
        loc="left",
        pad=34,
    )

    saved = save_figure(fig, "fig1_diffraction_layout")
    plt.close(fig)
    print("Sim 1 completed successfully.")
    print("Saved JSON:", out_json)
    print("Saved Figures:", saved)
    print(f"Detector span: {span_mm:.3f} mm ({px_span:.1f} px, {100*span_mm/det_len_mm:.2f}% utilization)")
    print(f"Normal incidence cutoff: {cutoff_k1_normal_nm:.2f} nm | Oblique k=1 cutoff: {cutoff_k1_oblique_nm:.2f} nm")


if __name__ == "__main__":
    main()
