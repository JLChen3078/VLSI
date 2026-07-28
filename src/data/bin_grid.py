# bin_grid.py
"""
BinGrid: 管理bin网格划分、cell-bin空间索引，以及bin-cell重叠几何的核心公式(式9-10)。

设计原则：
- 重叠长度的"值"计算和"次导数"计算共用同一套边界条件判断(li/ui)，
  避免 objective/density.py 和 optimizer/density_gradient.py 各写一份、
  导致边界条件不一致的bug。
- 通过空间索引(get_bin_range_for_cell)只返回可能与某cell重叠的bin范围，
  避免对每个cell暴力遍历全部bin(百万级cell场景下是O(n*bins)量级的灾难)。
"""

import numpy as np


class BinGrid:
    """
    在给定的core区域(core_x, core_y, core_width, core_height)上，
    划分 num_bins_x * num_bins_y 个均匀网格。
    """

    def __init__(self, core_x, core_y, core_width, core_height,
                 num_bins_x, num_bins_y):
        self.core_x = core_x
        self.core_y = core_y
        self.core_width = core_width
        self.core_height = core_height

        self.num_bins_x = max(1, int(num_bins_x))
        self.num_bins_y = max(1, int(num_bins_y))

        self.bin_width = core_width / self.num_bins_x
        self.bin_height = core_height / self.num_bins_y

        # bin中心坐标，用向量化方式一次性生成，避免python双重循环
        i_idx = np.arange(self.num_bins_x)
        j_idx = np.arange(self.num_bins_y)
        self.bin_centers_x = core_x + (i_idx + 0.5) * self.bin_width   # shape (num_bins_x,)
        self.bin_centers_y = core_y + (j_idx + 0.5) * self.bin_height  # shape (num_bins_y,)

        # 密度累积图 Db(x,y)，shape (num_bins_x, num_bins_y)
        # 每次调用objective/density.py重新计算前需要先clear_density()
        self.density_map = np.zeros((self.num_bins_x, self.num_bins_y), dtype=np.float64)

        # 每个bin的面积，OFR公式(18)和密度约束(11)都需要 w_b*h_b
        self.bin_area = self.bin_width * self.bin_height

    # ---------------------------------------------------------
    # 重建/更新网格（每层解聚，bin数按Fig3 line14规则变化时调用）
    # ---------------------------------------------------------

    def rebuild(self, num_bins_x, num_bins_y):
        """
        原地重建bin网格(bin数量变化时调用)，避免每层都new一个新对象、
        重复走一遍core区域参数的传递。
        """
        self.__init__(self.core_x, self.core_y, self.core_width,
                       self.core_height, num_bins_x, num_bins_y)

    def clear_density(self):
        self.density_map.fill(0.0)

    # ---------------------------------------------------------
    # 空间索引：给定cell几何，返回可能重叠的bin index范围
    # ---------------------------------------------------------

    def get_bin_range_for_cell(self, cx, cy, cw, ch):
        """
        给定cell中心坐标(cx,cy)和宽高(cw,ch)，返回可能与之发生重叠的
        bin index范围 (i_lo, i_hi, j_lo, j_hi)（闭区间，含边界，且已裁剪到合法范围内）。

        重叠半径取 (bin_size + cell_size)/2，这是式(9)-(10)里ui的物理含义
        (重叠为0的临界距离)，据此反推需要检查的bin index范围，
        避免遍历全部bin。
        """
        half_w = cw / 2.0
        half_h = ch / 2.0

        # x方向：cell与bin中心距离超过 ui_x = (bin_width+cw)/2 时重叠为0
        ui_x = (self.bin_width + cw) / 2.0
        ui_y = (self.bin_height + ch) / 2.0

        x_min = cx - ui_x
        x_max = cx + ui_x
        y_min = cy - ui_y
        y_max = cy + ui_y

        i_lo = int(np.floor((x_min - self.core_x) / self.bin_width))
        i_hi = int(np.ceil((x_max - self.core_x) / self.bin_width))
        j_lo = int(np.floor((y_min - self.core_y) / self.bin_height))
        j_hi = int(np.ceil((y_max - self.core_y) / self.bin_height))

        i_lo = max(i_lo, 0)
        i_hi = min(i_hi, self.num_bins_x - 1)
        j_lo = max(j_lo, 0)
        j_hi = min(j_hi, self.num_bins_y - 1)

        return i_lo, i_hi, j_lo, j_hi

    def bin_center(self, i, j):
        return self.bin_centers_x[i], self.bin_centers_y[j]

    def __repr__(self):
        return (f"BinGrid({self.num_bins_x}x{self.num_bins_y}, "
                f"bin_size=({self.bin_width:.2f},{self.bin_height:.2f}))")


# ===============================================================
# 共用几何函数：重叠长度的"值" —— 式(9)-(10)
# objective/density.py 和 optimizer/density_gradient.py 都应调用这两个函数，
# 不要各自重复实现，否则边界条件容易写岔。
# ===============================================================

def overlap_length(dx, cell_size, bin_size):
    """
    计算bin与cell在某一方向(x或y，二者公式形式相同)上的重叠长度。
    对应论文式(9)(wb>=wi情形)和式(10)(hb>=hi情形)，并补充了wb<wi(hb<hi)的对称情形。

    参数：
        dx        : cell中心与bin中心在该方向上的距离绝对值 |x_i - x_b| (或y方向)
        cell_size : 该方向上cell的尺寸 (宽 wi 或高 hi)
        bin_size  : 该方向上bin的尺寸 (宽 wb 或高 hb)

    返回：
        重叠长度 (标量或与dx同shape的ndarray，支持向量化调用)
    """
    dx = np.asarray(dx, dtype=np.float64)

    if bin_size >= cell_size:
        li = (bin_size - cell_size) / 2.0
        ui = (bin_size + cell_size) / 2.0
        const_len = cell_size
    else:
        li = (cell_size - bin_size) / 2.0
        ui = (bin_size + cell_size) / 2.0
        const_len = bin_size

    # 分段：|dx|<=li -> const_len; li<|dx|<ui -> 线性过渡; |dx|>=ui -> 0
    result = np.where(
        dx <= li,
        const_len,
        np.where(
            dx < ui,
            ui - dx,          # 过渡区: (wb+wi)/2 - dx
            0.0
        )
    )
    return result


def overlap_length_x(cell_x, cell_width, bin_x, bin_width):
    """式(9)：x方向重叠长度 l_{b,i}(x)"""
    dx = abs(cell_x - bin_x)
    return float(overlap_length(dx, cell_width, bin_width))


def overlap_length_y(cell_y, cell_height, bin_y, bin_height):
    """式(10)：y方向重叠长度 l_{b,i}(y)"""
    dy = abs(cell_y - bin_y)
    return float(overlap_length(dy, cell_height, bin_height))


# ===============================================================
# 共用几何函数：重叠长度的"次导数" —— III-B节 ξxi 公式
#
# !!! TODO-VERIFY !!!
# 论文III-B节该分段公式在OCR文本提取时下标符号存在歧义(详见对话说明)。
# 下面实现按照"排斥力方向"的标准直觉给出：
#   - cell在bin中心右侧(x_i>x_b)且处于过渡区 -> 次导数为 -1 (cell越往右，
#     重叠长度越小，因为已经在缩小重叠)
#   - cell在bin中心左侧(x_i<x_b)且处于过渡区 -> 次导数为 +1 (对称)
#   - 常数区(|dx|<=li) -> 次导数为 0 (未进入过渡区，长度恒为cell_size)
#   - 边界点(dx==li 或 dx==ui) -> 按论文做法随机取 cos(theta)，
#     theta从对应半区间随机采样(与式13处理wirelength不可导点的手法一致)
# 若你核对原文后发现符号相反，只需在 optimizer/density_gradient.py 里
# 调用本函数后统一乘以-1即可，不需要改这里的分段结构。
# ===============================================================

def overlap_length_subgrad(signed_dx, cell_size, bin_size, rng=None):
    """
    计算重叠长度对cell坐标的次导数 ξ_xi (或ξ_yi，同样公式)。

    参数：
        signed_dx : 有符号距离 x_i - x_b (注意是cell坐标减bin坐标，带符号)
        cell_size : 该方向cell尺寸
        bin_size  : 该方向bin尺寸
        rng       : numpy随机数生成器(np.random.Generator)，用于不可导边界点
                    的随机次梯度采样；传None则使用np.random模块的全局状态

    返回：
        次导数标量值
    """
    if bin_size >= cell_size:
        li = (bin_size - cell_size) / 2.0
    else:
        li = (cell_size - bin_size) / 2.0
    ui = (bin_size + cell_size) / 2.0

    abs_dx = abs(signed_dx)

    def _rand_uniform(low, high):
        if rng is not None:
            return rng.uniform(low, high)
        return np.random.uniform(low, high)

    if abs_dx < li:
        # 常数区，重叠长度恒为cell_size(或bin_size)，导数为0
        return 0.0
    elif abs_dx > ui:
        # 完全不重叠区，导数为0
        return 0.0
    elif li < abs_dx < ui:
        # 线性过渡区
        if signed_dx > 0:
            return -1.0   # x_i在bin右侧，continue远离 -> 长度递减
        else:
            return 1.0    # x_i在bin左侧
    else:
        # abs_dx == li 或 abs_dx == ui，不可导边界点，随机取余弦次梯度
        # 沿用论文式(13)处理wirelength不可导点的做法：
        # 按上一轮迭代该cell在bin哪一侧，缩小随机采样区间以保持方向一致性
        # (此处仅给出无状态版本的对称随机采样，跨迭代一致性由调用方
        #  optimizer/density_gradient.py 传入signed_dx的历史符号来实现)
        if signed_dx >= 0:
            theta = _rand_uniform(0.0, np.pi / 2.0)
        else:
            theta = _rand_uniform(np.pi / 2.0, np.pi)
        return float(np.cos(theta))