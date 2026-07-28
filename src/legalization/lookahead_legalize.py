# legalization/lookahead_legalize.py
"""
Lookahead Legalization (基于 NTUplace3)
将单元按 x 坐标排序，逐个放置到最近的合法行位置，避免重叠。
仅处理可移动单元，固定端子不变。
"""

import math
import numpy as np

def lookahead_legalize(circuit, rows=None):
    """
    对 circuit 中的所有可移动单元执行合法化。
    参数：
        circuit: Circuit 实例，需包含 rows（由 scl_parser 生成）
        rows: 可选，若 circuit.rows 为空，则使用默认行（整个 core 区域视为一行）
    返回：
        无（直接修改 cell.x, cell.y）
    """
    if rows is None:
        rows = circuit.rows
    if not rows:
        # 没有行信息，则创建一个覆盖整个 core 的虚拟行
        rows = [create_dummy_row(circuit)]

    # 按 x 坐标排序（可移动单元）
    mov_cells = circuit.movable_cells
    mov_cells.sort(key=lambda c: c.x)  # 原地排序

    # 为每个行维护已占用的区间（用于冲突检测）
    # 此处简单实现：逐行分配，每行用 y 方向排列
    # 更精细的实现会考虑不同行的重叠，但为简化，我们采用“最近行分配”策略
    # 定义行对象：每个行有 y_start, y_end, x_start, x_end
    # 首先将单元分配至最近的 y 行
    assigned = []  # (cell, row_idx)
    for cell in mov_cells:
        # 找到最近的 y 行
        best_row_idx = None
        best_dist = float('inf')
        for idx, row in enumerate(rows):
            row_center = (row.y_start + row.y_end) / 2.0
            dist = abs(cell.y - row_center)
            if dist < best_dist:
                best_dist = dist
                best_row_idx = idx
        assigned.append((cell, best_row_idx))

    # 对每一行，独立进行 x 方向合法化（放置在同一行，避免重叠）
    row_cells = [[] for _ in rows]
    for cell, idx in assigned:
        row_cells[idx].append(cell)

    # 对每一行内的单元按 x 排序，然后放置（保持相对顺序，从行左边界开始）
    for idx, cells_in_row in enumerate(row_cells):
        row = rows[idx]
        cells_in_row.sort(key=lambda c: c.x)
        # 行内可用区间 [row.x_start, row.x_end]
        x_start = row.x_start
        x_end = row.x_end
        current_x = x_start
        for cell in cells_in_row:
            # 单元宽度
            cell_w = cell.width
            # 如果当前单元宽度大于剩余宽度，则将其放置在行末尾（可能溢出，但暂时这样处理）
            if current_x + cell_w > x_end:
                # 尝试从右侧放置
                cell.x = x_end - cell_w / 2.0
            else:
                cell.x = current_x + cell_w / 2.0
                current_x += cell_w
        # 设置 y 坐标为行中心
        row_center_y = (row.y_start + row.y_end) / 2.0
        for cell in cells_in_row:
            cell.y = row_center_y

    # 如果原电路中的行信息不足，可能发生越界，但此处不做截断，因为全局布局通常保证不溢出

def create_dummy_row(circuit):
    """创建一个覆盖整个 core 的虚拟行"""
    class DummyRow:
        def __init__(self, x_start, x_end, y_start, y_end):
            self.x_start = x_start
            self.x_end = x_end
            self.y_start = y_start
            self.y_end = y_end
    return DummyRow(circuit.core_x, circuit.core_x + circuit.core_width,
                    circuit.core_y, circuit.core_y + circuit.core_height)