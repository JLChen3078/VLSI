import time
import math
from objective.hpwl import total_hpwl
from optimizer.total_gradient import total_gradient
from optimizer.gradient import hpwl_gradient
from optimizer.density_gradient import density_gradient
from objective.density import DensityGrid

def optimize(circuit, width, height, num_bins_x, num_bins_y,
             initial_step=0.2, max_iter_outer=20, max_iter_inner=1000,
             target_density=0.8):
    """
    在给定的网格划分下执行非光滑优化。
    返回：(history, final_positions)
    """
    grid = DensityGrid(width, height, num_x=num_bins_x, num_y=num_bins_y, target_density=target_density)
    for cell in circuit.cells.values():
        grid.add_cell(cell)

    history = []

    wire_grad = hpwl_gradient(circuit)
    density_grad = density_gradient(circuit, grid)
    norm_w = sum(abs(g[0]) + abs(g[1]) for g in wire_grad.values())
    norm_d = sum(abs(g[0]) + abs(g[1]) for g in density_grad.values())
    lam = norm_w / norm_d if norm_d > 1e-12 else 1.0
    # 防止 lambda 下溢
    if lam < 1e-4:
        lam = 1e-4
    print(f"Initial lambda = {lam:.3f}")

    prev_ofr = float('inf')
    prev_hpwl = float('inf')

    for outer in range(max_iter_outer):
        loop_start = time.time()
        print(f"\n=== Outer {outer}, lambda = {lam:.3f}, bins=({num_bins_x},{num_bins_y}) ===")

        best_u = {cell.name: [cell.x, cell.y] for cell in circuit.movable_cells}
        best_f = float('inf')
        no_improve = 0
        n = len(circuit.movable_cells)
        nmax = min(100, int(0.001 * n) + 1)
        nmax = max(1, nmax)
        print(f"  nmax = {nmax}")

        g_prev = total_gradient(circuit, grid, lam)
        d = {name: [-g_prev[name][0], -g_prev[name][1]] for name in g_prev}

        k = 0
        while no_improve < nmax and k < max_iter_inner:
            s = initial_step * ((2/3) ** (k // 100))
            s = max(s, 0.06)
            norm_d = math.sqrt(sum(dx*dx + dy*dy for dx, dy in d.values()))
            if norm_d < 1e-12:
                break
            bin_width = grid.bin_width
            alpha = s * bin_width / norm_d

            for cell in circuit.movable_cells:
                name = cell.name
                cell.x += alpha * d[name][0]
                cell.y += alpha * d[name][1]
                if cell.x < cell.width/2:
                    cell.x = cell.width/2
                if cell.y < cell.height/2:
                    cell.y = cell.height/2
                if cell.x > circuit.width - cell.width/2:
                    cell.x = circuit.width - cell.width/2
                if cell.y > circuit.height - cell.height/2:
                    cell.y = circuit.height - cell.height/2

            grid.clear()
            for cell in circuit.cells.values():
                grid.add_cell(cell)

            hpwl = total_hpwl(circuit)
            penalty = grid.overflow_penalty()
            f = hpwl + lam * penalty

            # 相对改进阈值
            if f < best_f * (1 - 1e-7):
                best_f = f
                best_u = {cell.name: [cell.x, cell.y] for cell in circuit.movable_cells}
                no_improve = 0
            else:
                no_improve += 1

            g = total_gradient(circuit, grid, lam)
            numerator = 0.0
            denominator = 0.0
            for name in g:
                dx = g[name][0] - g_prev[name][0]
                dy = g[name][1] - g_prev[name][1]
                numerator += g[name][0] * dx + g[name][1] * dy
                denominator += g_prev[name][0]**2 + g_prev[name][1]**2
            beta = numerator / denominator if denominator > 1e-12 else 0.0
            for name in g:
                d[name][0] = -g[name][0] + beta * d[name][0]
                d[name][1] = -g[name][1] + beta * d[name][1]
            g_prev = g
            k += 1

        # 恢复最佳位置
        for name, pos in best_u.items():
            circuit.cells[name].x = pos[0]
            circuit.cells[name].y = pos[1]

        grid.clear()
        for cell in circuit.cells.values():
            grid.add_cell(cell)

        ofr = grid.overflow_ratio(circuit.total_cell_area)
        hpwl = total_hpwl(circuit)
        history.append(hpwl)
        loop_time = time.time() - loop_start
        # HPWL 以 ×10^6 显示，与论文单位一致
        print(f"  HPWL = {hpwl/1e6:.2f} ×10^6, OFR = {ofr:.6f}, best_f = {best_f:.2e}, inner_iter = {k}, loop_time = {loop_time:.2f}s")

        # 外层停止条件：OFR 不再减少
        if outer > 0 and ofr >= prev_ofr:
            print("OFR no longer reducing, stop outer loop.")
            break

        # 更新 lambda
        if outer == 0:
            prev_ofr = ofr
        else:
            if ofr < 0.04:
                lam *= 1.6
            elif ofr < 0.5 * prev_ofr:
                lam *= 1.9
            else:
                lam *= 2.2
            prev_ofr = ofr

    return history