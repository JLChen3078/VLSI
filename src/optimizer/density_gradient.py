import math

def density_gradient(circuit, grid):
    """
    计算密度惩罚项对每个 movable cell 的梯度
    返回字典 {cell_name: (gx, gy)}
    """
    grad = {cell.name: [0.0, 0.0] for cell in circuit.movable_cells}
    target = grid.target_density * grid.bin_area

    # 预先缓存每个 bin 的过剩量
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

        # 使用 bin_width 和 bin_height 计算索引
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

                ox = max(0.0, min(right, b_right) - max(left, b_left))
                oy = max(0.0, min(top, b_top) - max(bottom, b_bottom))
                if ox == 0 or oy == 0:
                    continue

                dox_dx = 0.0
                if left < b_left and right > b_left and right < b_right:
                    dox_dx = 1.0
                elif left > b_left and left < b_right and right > b_right:
                    dox_dx = -1.0

                doy_dy = 0.0
                if bottom < b_bottom and top > b_bottom and top < b_top:
                    doy_dy = 1.0
                elif bottom > b_bottom and bottom < b_top and top > b_top:
                    doy_dy = -1.0

                dD_dx = dox_dx * oy
                dD_dy = ox * doy_dy
                gx += 2.0 * excess[i][j] * dD_dx
                gy += 2.0 * excess[i][j] * dD_dy

        grad[cell.name][0] = gx
        grad[cell.name][1] = gy

    return grad