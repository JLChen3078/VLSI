# objective/density.py
"""
基于 BinGrid 的密度与溢出率计算（Numba 加速版）。
"""
import numpy as np
from numba import njit, prange

@njit(parallel=True,cache=True, fastmath=True)
def compute_density_numba(cell_xs, cell_ys, cell_ws, cell_hs,
                          bin_centers_x, bin_centers_y,
                          bin_w, bin_h, num_bins_x, num_bins_y,
                          core_x, core_y):
    """
    纯 Numba 加速的密度计算核心。
    返回 density_map (num_bins_x, num_bins_y)
    """
    density = np.zeros((num_bins_x, num_bins_y), dtype=np.float64)
    n_cells = len(cell_xs)

    for idx in prange(n_cells):
        cx = cell_xs[idx]
        cy = cell_ys[idx]
        cw = cell_ws[idx]
        ch = cell_hs[idx]

        # 计算可能重叠的 bin 索引范围（同 get_bin_range_for_cell）
        ui_x = (bin_w + cw) / 2.0
        ui_y = (bin_h + ch) / 2.0
        x_min = cx - ui_x
        x_max = cx + ui_x
        y_min = cy - ui_y
        y_max = cy + ui_y

        i_lo = int(np.floor((x_min - core_x) / bin_w))
        i_hi = int(np.ceil((x_max - core_x) / bin_w))
        j_lo = int(np.floor((y_min - core_y) / bin_h))
        j_hi = int(np.ceil((y_max - core_y) / bin_h))

        i_lo = max(i_lo, 0)
        i_hi = min(i_hi, num_bins_x - 1)
        j_lo = max(j_lo, 0)
        j_hi = min(j_hi, num_bins_y - 1)

        if i_lo > i_hi or j_lo > j_hi:
            continue

        # 遍历候选 bin
        for i in range(i_lo, i_hi + 1):
            bx = bin_centers_x[i]
            dx = abs(cx - bx)
            # 计算 x 方向重叠长度（内联式(9)-(10)）
            if bin_w >= cw:
                li = (bin_w - cw) / 2.0
                ui = (bin_w + cw) / 2.0
                const_len = cw
            else:
                li = (cw - bin_w) / 2.0
                ui = (bin_w + cw) / 2.0
                const_len = bin_w
            if dx <= li:
                ox = const_len
            elif dx < ui:
                ox = ui - dx
            else:
                continue  # ox=0，跳过

            for j in range(j_lo, j_hi + 1):
                by = bin_centers_y[j]
                dy = abs(cy - by)
                if bin_h >= ch:
                    li_y = (bin_h - ch) / 2.0
                    ui_y = (bin_h + ch) / 2.0
                    const_len_y = ch
                else:
                    li_y = (ch - bin_h) / 2.0
                    ui_y = (bin_h + ch) / 2.0
                    const_len_y = bin_h
                if dy <= li_y:
                    oy = const_len_y
                elif dy < ui_y:
                    oy = ui_y - dy
                else:
                    continue
                density[i, j] += ox * oy

    return density


def compute_density_map(circuit, bin_grid):
    """
    使用 BinGrid 计算所有 bin 的密度矩阵 D_b。
    结果存入 bin_grid.density_map 并返回。
    """
    bin_grid.clear_density()

    # 提取所有可移动单元的几何信息为 NumPy 数组
    mov = circuit.movable_cells
    n = len(mov)
    cell_xs = np.array([c.x for c in mov], dtype=np.float64)
    cell_ys = np.array([c.y for c in mov], dtype=np.float64)
    cell_ws = np.array([c.width for c in mov], dtype=np.float64)
    cell_hs = np.array([c.height for c in mov], dtype=np.float64)

    # 调用 Numba 函数
    density = compute_density_numba(
        cell_xs, cell_ys, cell_ws, cell_hs,
        bin_grid.bin_centers_x, bin_grid.bin_centers_y,
        bin_grid.bin_width, bin_grid.bin_height,
        bin_grid.num_bins_x, bin_grid.num_bins_y,
        bin_grid.core_x, bin_grid.core_y
    )

    # 将结果写入 bin_grid.density_map
    bin_grid.density_map[:] = density
    return density


def compute_overflow_ratio(circuit, bin_grid):
    """计算溢出率 OFR = sum(max(0, D_b - cap)) / total_movable_area"""
    density_map = compute_density_map(circuit, bin_grid)
    cap = circuit.target_density * bin_grid.bin_area
    excess = density_map - cap
    excess = np.maximum(excess, 0.0)
    total_excess = np.sum(excess)
    total_area = circuit.total_movable_area
    return total_excess / total_area if total_area > 0 else 0.0