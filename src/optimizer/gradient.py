import math

def hpwl_gradient(circuit):
    grad = {cell.name: [0.0, 0.0] for cell in circuit.movable_cells}

    for net in circuit.nets.values():
        pins = net.pins
        p = len(pins)
        if p <= 1:
            continue

        # 提取所有 pin 的坐标和对应 cell
        x_coords = [cell.x + ox for cell, ox, oy in pins]
        y_coords = [cell.y + oy for cell, ox, oy in pins]

        min_x = min(x_coords)
        max_x = max(x_coords)
        min_y = min(y_coords)
        max_y = max(y_coords)

        # 找出最大/最小 x 的引脚索引
        max_x_indices = [i for i, v in enumerate(x_coords) if math.isclose(v, max_x)]
        min_x_indices = [i for i, v in enumerate(x_coords) if math.isclose(v, min_x)]
        max_y_indices = [i for i, v in enumerate(y_coords) if math.isclose(v, max_y)]
        min_y_indices = [i for i, v in enumerate(y_coords) if math.isclose(v, min_y)]

        num_max_x = len(max_x_indices)
        num_min_x = len(min_x_indices)
        num_max_y = len(max_y_indices)
        num_min_y = len(min_y_indices)

        # 对 x 方向：最大引脚 +1/num_max_x，最小引脚 -1/num_min_x
        for i in max_x_indices:
            cell = pins[i][0]
            if not cell.terminal:
                grad[cell.name][0] += 1.0 / num_max_x
        for i in min_x_indices:
            cell = pins[i][0]
            if not cell.terminal:
                grad[cell.name][0] -= 1.0 / num_min_x

        # y 方向同理
        for i in max_y_indices:
            cell = pins[i][0]
            if not cell.terminal:
                grad[cell.name][1] += 1.0 / num_max_y
        for i in min_y_indices:
            cell = pins[i][0]
            if not cell.terminal:
                grad[cell.name][1] -= 1.0 / num_min_y

    return grad