# optimizer/density_gradient.py
"""
密度惩罚项对可移动 cell 位置的次梯度（Numba 加速版）。
"""
import numpy as np
from numba import njit, prange

@njit(parallel=True,cache=True, fastmath=True)
def compute_density_gradient_numba(cell_xs, cell_ys, cell_ws, cell_hs,
                                   bin_centers_x, bin_centers_y,
                                   bin_w, bin_h, num_bins_x, num_bins_y,
                                   core_x, core_y,
                                   density_overflow, lambda_val):
    """
    计算每个 cell 的梯度贡献。
    返回 gx, gy (numpy arrays)
    """
    n = len(cell_xs)
    gx = np.zeros(n, dtype=np.float64)
    gy = np.zeros(n, dtype=np.float64)

    for idx in prange(n):
        cx = cell_xs[idx]
        cy = cell_ys[idx]
        cw = cell_ws[idx]
        ch = cell_hs[idx]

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

        gx_i = 0.0
        gy_i = 0.0
        for i in range(i_lo, i_hi + 1):
            bx = bin_centers_x[i]
            dx = cx - bx  # signed distance
            abs_dx = abs(dx)
            # 计算 ox 和 xi_x
            if bin_w >= cw:
                li = (bin_w - cw) / 2.0
                ui = (bin_w + cw) / 2.0
                const_len = cw
            else:
                li = (cw - bin_w) / 2.0
                ui = (bin_w + cw) / 2.0
                const_len = bin_w
            # 重叠长度 ox
            if abs_dx <= li:
                ox = const_len
                xi_x = 0.0
            elif abs_dx < ui:
                ox = ui - abs_dx
                xi_x = -1.0 if dx > 0 else 1.0
            else:
                continue  # ox=0

            for j in range(j_lo, j_hi + 1):
                by = bin_centers_y[j]
                dy = cy - by
                abs_dy = abs(dy)
                if bin_h >= ch:
                    li_y = (bin_h - ch) / 2.0
                    ui_y = (bin_h + ch) / 2.0
                    const_len_y = ch
                else:
                    li_y = (ch - bin_h) / 2.0
                    ui_y = (bin_h + ch) / 2.0
                    const_len_y = bin_h
                if abs_dy <= li_y:
                    oy = const_len_y
                    xi_y = 0.0
                elif abs_dy < ui_y:
                    oy = ui_y - abs_dy
                    xi_y = -1.0 if dy > 0 else 1.0
                else:
                    continue

                overflow_b = density_overflow[i, j]
                if overflow_b > 0:
                    # 注意：论文中梯度为 2*λ*overflow*∂D/∂x
                    gx_i += 2.0 * lambda_val * overflow_b * (xi_x * oy)
                    gy_i += 2.0 * lambda_val * overflow_b * (xi_y * ox)

        gx[idx] = gx_i
        gy[idx] = gy_i

    return gx, gy


def density_gradient(circuit, bin_grid, lambda_val):
    """
    计算 λ * ∂(penalty)/∂x_i 和 ∂(penalty)/∂y_i。
    返回 gx, gy (numpy arrays)。
    """
    from objective.density import compute_density_map

    # 先计算密度图和溢出量
    density_map = compute_density_map(circuit, bin_grid)
    cap = circuit.target_density * bin_grid.bin_area
    overflow = np.maximum(density_map - cap, 0.0)

    # 提取 cell 数据
    mov = circuit.movable_cells
    n = len(mov)
    cell_xs = np.array([c.x for c in mov], dtype=np.float64)
    cell_ys = np.array([c.y for c in mov], dtype=np.float64)
    cell_ws = np.array([c.width for c in mov], dtype=np.float64)
    cell_hs = np.array([c.height for c in mov], dtype=np.float64)

    gx, gy = compute_density_gradient_numba(
        cell_xs, cell_ys, cell_ws, cell_hs,
        bin_grid.bin_centers_x, bin_grid.bin_centers_y,
        bin_grid.bin_width, bin_grid.bin_height,
        bin_grid.num_bins_x, bin_grid.num_bins_y,
        bin_grid.core_x, bin_grid.core_y,
        overflow, lambda_val
    )

    return gx, gy