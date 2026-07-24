import math
import random

def density_gradient(circuit, grid):
    """
    计算密度惩罚项对每个 movable cell 的梯度（子梯度）
    返回字典 {cell_name: (gx, gy)}
    """
    grad = {cell.name: [0.0, 0.0] for cell in circuit.movable_cells}
    target = grid.target_density * grid.bin_area

    # 预先计算每个 bin 的过剩量
    excess = [[0.0 for _ in range(grid.num_y)] for _ in range(grid.num_x)]
    for i in range(grid.num_x):
        for j in range(grid.num_y):
            e = grid.density[i][j] - target
            excess[i][j] = e if e > 0 else 0.0

    for cell in circuit.movable_cells:
        cx, cy = cell.x, cell.y
        half_w = cell.width / 2.0
        half_h = cell.height / 2.0
        left = cx - half_w
        right = cx + half_w
        bottom = cy - half_h
        top = cy + half_h

        if right <= 0 or left >= grid.width or top <= 0 or bottom >= grid.height:
            continue

        # 涉及的 bin 范围
        bin_left = int(math.floor(left / grid.bin_width))
        bin_right = int(math.floor((right - 1e-9) / grid.bin_width))
        bin_bottom = int(math.floor(bottom / grid.bin_height))
        bin_top = int(math.floor((top - 1e-9) / grid.bin_height))

        bin_left = max(0, min(bin_left, grid.num_x - 1))
        bin_right = max(0, min(bin_right, grid.num_x - 1))
        bin_bottom = max(0, min(bin_bottom, grid.num_y - 1))
        bin_top = max(0, min(bin_top, grid.num_y - 1))

        gx, gy = 0.0, 0.0
        for i in range(bin_left, bin_right + 1):
            for j in range(bin_bottom, bin_top + 1):
                if excess[i][j] == 0:
                    continue
                b_left = i * grid.bin_width
                b_right = (i + 1) * grid.bin_width
                b_bottom = j * grid.bin_height
                b_top = (j + 1) * grid.bin_height

                # 实际重叠宽度和高度
                ox = max(0.0, min(right, b_right) - max(left, b_left))
                oy = max(0.0, min(top, b_top) - max(bottom, b_bottom))
                if ox == 0 or oy == 0:
                    continue

                # 计算 Θ_b,i(x) 对 cell.x 的导数 (子梯度)
                # 分情况：cell 左边界是否在 bin 内，右边界是否在 bin 内
                d_ox_dx = 0.0
                # 如果 cell 左边在 bin 内部且右边在 bin 外部 -> cell 向右移动增大重叠
                if left < b_left and right > b_left and right < b_right:
                    d_ox_dx = 1.0
                # 如果 cell 左边在 bin 外部且右边在 bin 内部 -> cell 向右移动减小重叠
                elif left > b_left and left < b_right and right > b_right:
                    d_ox_dx = -1.0
                # 如果 cell 完全覆盖 bin -> 移动不影响重叠
                elif left <= b_left and right >= b_right:
                    d_ox_dx = 0.0
                # 如果 cell 完全在 bin 内部 -> 移动也不影响重叠 (宽度恒定)
                elif left >= b_left and right <= b_right:
                    d_ox_dx = 0.0
                # 在拐点处 (相等) 随机取子梯度 (这里简单取0或±1，论文取随机)
                else:
                    d_ox_dx = random.uniform(-1.0, 1.0)  # 安全起见

                # 类似计算 Θ_b,i(y) 对 cell.y 的导数
                d_oy_dy = 0.0
                if bottom < b_bottom and top > b_bottom and top < b_top:
                    d_oy_dy = 1.0
                elif bottom > b_bottom and bottom < b_top and top > b_top:
                    d_oy_dy = -1.0
                elif bottom <= b_bottom and top >= b_top:
                    d_oy_dy = 0.0
                elif bottom >= b_bottom and top <= b_top:
                    d_oy_dy = 0.0
                else:
                    d_oy_dy = random.uniform(-1.0, 1.0)

                # 密度 D_b = ox * oy，对 x 导数 = d_ox_dx * oy
                dD_dx = d_ox_dx * oy
                dD_dy = ox * d_oy_dy

                # 惩罚项为 (D_b - target)^2 对 D_b 的导数为 2*(D_b - target)
                coef = 2.0 * excess[i][j]
                gx += coef * dD_dx
                gy += coef * dD_dy

        grad[cell.name][0] = gx
        grad[cell.name][1] = gy

    return grad