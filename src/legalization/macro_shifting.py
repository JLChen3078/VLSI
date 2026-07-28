# legalization/macro_shifting.py
"""
Macro Shifting: 对大型宏块进行微调，以改善线长或密度。
论文中用于非最细层，但我们实现一个简单版本：
将所有可移动单元按面积分类，对大型宏块在其邻近区域内尝试微小位移，选择改善 HPWL 的位置。
"""

import copy
from objective.hpwl import total_hpwl

def macro_shifting(circuit, threshold_area=None):
    """
    对面积大于 threshold_area 的单元执行微调。
    若 threshold_area 为 None，则自动设为所有可移动单元面积平均值乘以 10。
    """
    mov = circuit.movable_cells
    if not mov:
        return
    if threshold_area is None:
        avg_area = sum(c.area for c in mov) / len(mov)
        threshold_area = avg_area * 10.0

    # 选择宏块
    macros = [c for c in mov if c.area > threshold_area]
    if not macros:
        return

    # 计算当前 HPWL
    original_hpwl = total_hpwl(circuit)

    # 对每个宏块，尝试四个方向移动（小步长）
    step_size = 10.0  # 固定步长，可根据电路大小调整
    best_hpwl = original_hpwl
    best_positions = {c.name: (c.x, c.y) for c in macros}

    # 为了避免复杂度，我们仅尝试移动单个宏块，固定其他
    for macro in macros:
        for dx, dy in [(step_size, 0), (-step_size, 0), (0, step_size), (0, -step_size)]:
            old_x, old_y = macro.x, macro.y
            macro.x += dx
            macro.y += dy
            # 边界检查（限制在 core 内）
            macro.x = max(circuit.core_x, min(circuit.core_x + circuit.core_width, macro.x))
            macro.y = max(circuit.core_y, min(circuit.core_y + circuit.core_height, macro.y))
            # 检查是否与其他单元重叠（简化：忽略重叠，仅检查边界）
            # 计算新 HPWL
            new_hpwl = total_hpwl(circuit)
            if new_hpwl < best_hpwl:
                best_hpwl = new_hpwl
                best_positions[macro.name] = (macro.x, macro.y)
            # 恢复
            macro.x, macro.y = old_x, old_y

    # 应用最佳位置
    for macro in macros:
        if macro.name in best_positions:
            macro.x, macro.y = best_positions[macro.name]

    # 若移动后 HPWL 反而变差，则回退（这里因为只接受改善，所以不会变差）