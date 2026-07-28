# optimizer/gradient.py
"""
精确计算 HPWL 的次梯度（l1‑norm 模型）。
严格遵循式 (8)：内部引脚权重 0，外部引脚权重 1/(p-1)。
"""

import numpy as np

def hpwl_gradient(circuit):
    """
    返回两个 numpy 数组 gx, gy，长度 = len(movable_cells)。
    索引顺序与 circuit.movable_cells 一致。
    """
    mov = circuit.movable_cells
    n = len(mov)
    gx = np.zeros(n, dtype=np.float64)
    gy = np.zeros(n, dtype=np.float64)

    # 建立名称到索引的映射
    name_to_idx = {cell.name: i for i, cell in enumerate(mov)}

    for net in circuit.nets.values():
        pins = net.pins
        pe = len(pins)
        if pe <= 1:
            continue

        # 收集所有可移动引脚的索引和坐标
        idx_list = []
        x_list = []
        y_list = []
        for cell, ox, oy in pins:
            idx = name_to_idx.get(cell.name)
            if idx is not None:
                idx_list.append(idx)
                x_list.append(cell.x + ox)
                y_list.append(cell.y + oy)
            # 固定终端不产生梯度

        if len(idx_list) <= 1:
            continue

        # 转换为 numpy 数组
        idx_arr = np.array(idx_list, dtype=np.int32)
        x_arr = np.array(x_list, dtype=np.float64)
        y_arr = np.array(y_list, dtype=np.float64)

        # ----- x 方向 -----
        xmax = np.max(x_arr)
        xmin = np.min(x_arr)
        # 极值引脚（可能有多个，平均分配权重）
        max_mask = np.isclose(x_arr, xmax)
        min_mask = np.isclose(x_arr, xmin)
        # 外部引脚权重 = 1/(pe-1)，但极值引脚都是外部，所以每个极值引脚分配 1/(pe-1) / count
        # 因为所有外部引脚的总权重为 1（每个引脚 1/(pe-1)，共 pe-1 个）
        # 而极值引脚只占一部分，但它们的权重仍然是 1/(pe-1) 每个
        weight_ext = 1.0 / (pe - 1)
        if np.any(max_mask):
            np.add.at(gx, idx_arr[max_mask], weight_ext / max_mask.sum())
        if np.any(min_mask):
            np.add.at(gx, idx_arr[min_mask], -weight_ext / min_mask.sum())

        # ----- y 方向 -----
        ymax = np.max(y_arr)
        ymin = np.min(y_arr)
        max_mask = np.isclose(y_arr, ymax)
        min_mask = np.isclose(y_arr, ymin)
        if np.any(max_mask):
            np.add.at(gy, idx_arr[max_mask], weight_ext / max_mask.sum())
        if np.any(min_mask):
            np.add.at(gy, idx_arr[min_mask], -weight_ext / min_mask.sum())

    return gx, gy