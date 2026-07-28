# optimizer/inner_loop.py
"""
固定 λ 的 Polak‑Ribiére 共轭次梯度法（内层）。
严格遵循论文 Fig.1 的步骤 4‑12。
"""

import numpy as np
from optimizer.total_gradient import total_gradient
from objective.hpwl import total_hpwl
from objective.density import compute_overflow_ratio

def inner_loop(circuit, bin_grid, lambda_val, s, nmax, max_iter=500):
    """
    执行内层优化，返回优化后的坐标向量（直接更新 circuit 中 cell 的位置）。
    """
    n = len(circuit.movable_cells)
    u = circuit.get_position_vector()
    gx, gy = total_gradient(circuit, bin_grid, lambda_val)
    g_prev = np.concatenate((gx, gy))
    d_prev = np.zeros(2 * n, dtype=np.float64)

    best_u = u.copy()
    best_f = compute_objective(circuit, bin_grid, lambda_val)
    no_improve_count = 0

    print(f"  Inner loop start: n={n}, nmax={nmax}, max_iter={max_iter}, s={s:.4f}, lambda={lambda_val:.5f}")

    for k in range(1, max_iter + 1):
        if k % 100 == 0:
            s = max(s * (2.0 / 3.0), 0.06)

        gx, gy = total_gradient(circuit, bin_grid, lambda_val)
        g = np.concatenate((gx, gy))

        diff = g - g_prev
        denom = np.dot(g_prev, g_prev)
        if denom > 1e-30:
            beta = np.dot(g, diff) / denom
        else:
            beta = 0.0
        beta = max(0.0, beta)

        d = -g + beta * d_prev
        norm_d = np.linalg.norm(d)
        if norm_d < 1e-30:
            alpha = 0.0
        else:
            alpha = s * bin_grid.bin_width / norm_d

        u_new = u + alpha * d
        circuit.set_position_vector(u_new)

        f_val = compute_objective(circuit, bin_grid, lambda_val)

        if f_val < best_f:
            best_f = f_val
            best_u = u_new.copy()
            no_improve_count = 0
        else:
            no_improve_count += 1

        # 每10次迭代打印进度
        if k % 10 == 0:
            hpwl = total_hpwl(circuit)
            ofr = compute_overflow_ratio(circuit, bin_grid)
            print(f"    Inner iter {k:4d}: HPWL={hpwl/1e6:.3f}e6, OFR={ofr:.4f}, f={f_val:.3e}, best_f={best_f:.3e}")

        if no_improve_count >= nmax:
            print(f"    Stopping: no improvement for {nmax} iterations.")
            break

        u = u_new
        g_prev = g
        d_prev = d

    circuit.set_position_vector(best_u)
    return best_u, best_f

def compute_objective(circuit, bin_grid, lambda_val):
    from objective.hpwl import total_hpwl
    from objective.density import compute_density_map
    hpwl = total_hpwl(circuit)
    density_map = compute_density_map(circuit, bin_grid)
    cap = circuit.target_density * bin_grid.bin_area
    excess = np.maximum(density_map - cap, 0.0)
    penalty = np.sum(excess ** 2)
    return hpwl + lambda_val * penalty