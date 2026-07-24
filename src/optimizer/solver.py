import math
import time
from objective.hpwl import total_hpwl
from optimizer.total_gradient import total_gradient
from optimizer.gradient import hpwl_gradient
from optimizer.density_gradient import density_gradient
from objective.density import DensityGrid

def optimize(circuit, width, height, num_bins_x, num_bins_y,
             initial_step=0.2, max_iter_outer=20, max_iter_inner=1000,
             target_density=0.8):
    """
    采用论文的 Polak-Ribiere 共轭次梯度法，严格遵循步长控制和 λ 更新策略。
    """
    grid = DensityGrid(width, height, num_x=num_bins_x, num_y=num_bins_y, target_density=target_density)

    # 计算初始密度
    for cell in circuit.cells.values():
        grid.add_cell(cell)

    # 初始 λ 按公式 (16)
    wire_grad = hpwl_gradient(circuit)
    density_grad = density_gradient(circuit, grid)
    norm_w = sum(abs(g[0]) + abs(g[1]) for g in wire_grad.values())
    norm_d = sum(abs(g[0]) + abs(g[1]) for g in density_grad.values())
    lam = norm_w / norm_d if norm_d > 1e-12 else 1.0
    print(f"Initial lambda = {lam:.3f}")

    prev_ofr = float('inf')
    history = []

    # 外层循环
    for outer in range(max_iter_outer):
        loop_start = time.time()
        print(f"\n=== Outer {outer}, lambda = {lam:.3f}, bins=({num_bins_x},{num_bins_y}) ===")

        # 内层优化
        # 初始化
        u_old = {cell.name: [cell.x, cell.y] for cell in circuit.movable_cells}  # 用于动量
        g_prev = total_gradient(circuit, grid, lam)
        d = {name: [-g_prev[name][0], -g_prev[name][1]] for name in g_prev}  # 初始方向为负梯度
        k = 0
        best_f = float('inf')
        best_u = {cell.name: [cell.x, cell.y] for cell in circuit.movable_cells}
        no_improve = 0
        n = len(circuit.movable_cells)
        nmax = min(100, int(0.001 * n) + 1)
        nmax = max(1, nmax)
        print(f"  nmax = {nmax}")

        s = initial_step  # 初始步长控制因子

        while no_improve < nmax and k < max_iter_inner:
            # 动态更新 s (每 100 次迭代减为 2/3)
            if k % 100 == 0 and k > 0:
                s = max(s * (2.0/3.0), 0.06)

            # 计算共轭方向 d
            # 首先计算当前次梯度 g
            g = total_gradient(circuit, grid, lam)

            # Polak-Ribiere beta
            beta_num = 0.0
            beta_den = 0.0
            for name in g:
                dx = g[name][0] - g_prev[name][0]
                dy = g[name][1] - g_prev[name][1]
                beta_num += g[name][0] * dx + g[name][1] * dy
                beta_den += g_prev[name][0]**2 + g_prev[name][1]**2
            beta = beta_num / beta_den if beta_den > 1e-12 else 0.0

            # 更新方向
            for name in g:
                d[name][0] = -g[name][0] + beta * d[name][0]
                d[name][1] = -g[name][1] + beta * d[name][1]

            # 步长 alpha = s * bin_width / ||d||
            norm_d = math.sqrt(sum(dx*dx + dy*dy for dx, dy in d.values()))
            if norm_d < 1e-12:
                break
            alpha = s * grid.bin_width / norm_d

            # 更新位置
            for cell in circuit.movable_cells:
                name = cell.name
                cell.x += alpha * d[name][0]
                cell.y += alpha * d[name][1]
                # 边界约束
                cell.x = max(cell.width/2, min(circuit.width - cell.width/2, cell.x))
                cell.y = max(cell.height/2, min(circuit.height - cell.height/2, cell.y))

            # 更新密度网格
            grid.clear()
            for cell in circuit.cells.values():
                grid.add_cell(cell)

            # 计算目标函数 f = HPWL + lambda * penalty
            hpwl = total_hpwl(circuit)
            penalty = grid.overflow_penalty()
            f = hpwl + lam * penalty

            # 记录最佳解
            if f < best_f * (1 - 1e-7):
                best_f = f
                best_u = {cell.name: [cell.x, cell.y] for cell in circuit.movable_cells}
                no_improve = 0
            else:
                no_improve += 1

            g_prev = g
            k += 1

        # 恢复最佳位置
        for name, pos in best_u.items():
            circuit.cells[name].x = pos[0]
            circuit.cells[name].y = pos[1]

        # 更新密度网格以计算 OFR
        grid.clear()
        for cell in circuit.cells.values():
            grid.add_cell(cell)

        ofr = grid.overflow_ratio(circuit.total_cell_area)
        hpwl = total_hpwl(circuit)
        history.append(hpwl)
        loop_time = time.time() - loop_start
        print(f"  HPWL = {hpwl/1e6:.2f} ×10^6, OFR = {ofr:.6f}, best_f = {best_f:.2e}, inner_iter = {k}, loop_time = {loop_time:.2f}s")

        # 外层停止条件：OFR 不再减少
        if outer > 0 and ofr >= prev_ofr:
            print("OFR no longer reducing, stop outer loop.")
            break

        # 更新 lambda 根据 OFR 分段策略 (δ1=1.6, δ2=1.9, δ3=2.2)
        if ofr < 0.04:
            lam *= 1.6
        elif ofr < 0.5 * prev_ofr:
            lam *= 1.9
        else:
            lam *= 2.2
        prev_ofr = ofr

    return history