import math

def hpwl_gradient(circuit):
    grad = {cell.name: [0.0, 0.0] for cell in circuit.movable_cells}

    for net in circuit.nets.values():
        pins = net.pins
        p = len(pins)
        if p <= 1:
            continue

        # 计算所有 pin 的绝对坐标
        x_coords = [cell.x + ox for cell, ox, oy in pins]
        y_coords = [cell.y + oy for cell, ox, oy in pins]

        min_x = min(x_coords)
        max_x = max(x_coords)
        min_y = min(y_coords)
        max_y = max(y_coords)

        min_x_indices = [i for i, v in enumerate(x_coords) if math.isclose(v, min_x)]
        max_x_indices = [i for i, v in enumerate(x_coords) if math.isclose(v, max_x)]
        min_y_indices = [i for i, v in enumerate(y_coords) if math.isclose(v, min_y)]
        max_y_indices = [i for i, v in enumerate(y_coords) if math.isclose(v, max_y)]

        if p == 2:
            weight = 1.0
            # x 方向
            for i in max_x_indices:
                cell = pins[i][0]
                if not cell.terminal:
                    grad[cell.name][0] += weight
            for i in min_x_indices:
                cell = pins[i][0]
                if not cell.terminal:
                    grad[cell.name][0] -= weight
            # y 方向
            for i in max_y_indices:
                cell = pins[i][0]
                if not cell.terminal:
                    grad[cell.name][1] += weight
            for i in min_y_indices:
                cell = pins[i][0]
                if not cell.terminal:
                    grad[cell.name][1] -= weight
        elif p == 3:
            weight = 0.5
            pairs = [(0, 1), (0, 2), (1, 2)]
            for a, b in pairs:
                cell_a = pins[a][0]
                cell_b = pins[b][0]
                xa = x_coords[a]; xb = x_coords[b]
                ya = y_coords[a]; yb = y_coords[b]
                if xa > xb:
                    if not cell_a.terminal: grad[cell_a.name][0] += weight
                    if not cell_b.terminal: grad[cell_b.name][0] -= weight
                elif xa < xb:
                    if not cell_a.terminal: grad[cell_a.name][0] -= weight
                    if not cell_b.terminal: grad[cell_b.name][0] += weight
                if ya > yb:
                    if not cell_a.terminal: grad[cell_a.name][1] += weight
                    if not cell_b.terminal: grad[cell_b.name][1] -= weight
                elif ya < yb:
                    if not cell_a.terminal: grad[cell_a.name][1] -= weight
                    if not cell_b.terminal: grad[cell_b.name][1] += weight

        else:
            # p > 3: Bound2Bound 模型，权重 1/(p-1)
            # 当有多个 max 或 min 时，梯度需平均分配，保证总和为 ±1
            weight = 1.0 / (p - 1)
            num_max_x = len(max_x_indices)
            num_min_x = len(min_x_indices)

            # x direction
            for i in max_x_indices:
                cell_i = pins[i][0]
                if cell_i.terminal:
                    continue
                count_non_max = p - num_max_x
                if count_non_max > 0:
                    grad[cell_i.name][0] += weight * count_non_max / num_max_x
            for i in min_x_indices:
                cell_i = pins[i][0]
                if cell_i.terminal:
                    continue
                count_non_min = p - num_min_x
                if count_non_min > 0:
                    grad[cell_i.name][0] -= weight * count_non_min / num_min_x
            # inner cells: 被 max 推(-) 被 min 拉(+)，综合为 0，无需计算

            # y direction
            num_max_y = len(max_y_indices)
            num_min_y = len(min_y_indices)
            for i in max_y_indices:
                cell_i = pins[i][0]
                if cell_i.terminal:
                    continue
                count_non_max = p - num_max_y
                if count_non_max > 0:
                    grad[cell_i.name][1] += weight * count_non_max / num_max_y
            for i in min_y_indices:
                cell_i = pins[i][0]
                if cell_i.terminal:
                    continue
                count_non_min = p - num_min_y
                if count_non_min > 0:
                    grad[cell_i.name][1] -= weight * count_non_min / num_min_y
    return grad