import math

class DensityGrid:
    def __init__(self, width, height, num_x=None, num_y=None, bin_size=None, target_density=0.8):
        """
        可以通过 num_x, num_y 或 bin_size 指定网格划分。
        如果同时指定，优先使用 num_x, num_y。
        """
        self.width = width
        self.height = height
        self.target_density = target_density

        if num_x is not None and num_y is not None:
            self.num_x = num_x
            self.num_y = num_y
            self.bin_size = min(width / num_x, height / num_y)  # 但实际每个格子可能不是正方形，为了简单我们允许长宽不同
            # 但为了与原有代码兼容，我们仍使用 bin_size，但实际计算时用每个格子的实际面积
            self.bin_width = width / num_x
            self.bin_height = height / num_y
        elif bin_size is not None:
            self.bin_size = bin_size
            self.bin_width = bin_size
            self.bin_height = bin_size
            self.num_x = max(1, math.ceil(width / bin_size))
            self.num_y = max(1, math.ceil(height / bin_size))
        else:
            raise ValueError("Either (num_x,num_y) or bin_size must be provided")

        self.bin_area = self.bin_width * self.bin_height
        self.density = [[0.0 for _ in range(self.num_y)] for _ in range(self.num_x)]

    def clear(self):
        for i in range(self.num_x):
            for j in range(self.num_y):
                self.density[i][j] = 0.0

    def add_cell(self, cell):
        cx, cy = cell.x, cell.y
        half_w = cell.width / 2.0
        half_h = cell.height / 2.0
        left = cx - half_w
        right = cx + half_w
        bottom = cy - half_h
        top = cy + half_h

        if right <= 0 or left >= self.width or top <= 0 or bottom >= self.height:
            return

        # 计算涉及的 bin 索引，注意使用 bin_width 和 bin_height
        bin_left = int(math.floor(left / self.bin_width))
        bin_right = int(math.floor((right - 1e-9) / self.bin_width))
        bin_bottom = int(math.floor(bottom / self.bin_height))
        bin_top = int(math.floor((top - 1e-9) / self.bin_height))

        bin_left = max(0, min(bin_left, self.num_x - 1))
        bin_right = max(0, min(bin_right, self.num_x - 1))
        bin_bottom = max(0, min(bin_bottom, self.num_y - 1))
        bin_top = max(0, min(bin_top, self.num_y - 1))

        for i in range(bin_left, bin_right + 1):
            for j in range(bin_bottom, bin_top + 1):
                b_left = i * self.bin_width
                b_right = (i + 1) * self.bin_width
                b_bottom = j * self.bin_height
                b_top = (j + 1) * self.bin_height

                ox = max(0.0, min(right, b_right) - max(left, b_left))
                oy = max(0.0, min(top, b_top) - max(bottom, b_bottom))
                self.density[i][j] += ox * oy

    def density_value(self, i, j):
        return self.density[i][j] / self.bin_area

    def overflow_penalty(self):
        penalty = 0.0
        target = self.target_density * self.bin_area
        for i in range(self.num_x):
            for j in range(self.num_y):
                excess = self.density[i][j] - target
                if excess > 0:
                    penalty += excess * excess
        return penalty

    def overflow_ratio(self, total_cell_area):
        excess_sum = 0.0
        target = self.target_density * self.bin_area
        for i in range(self.num_x):
            for j in range(self.num_y):
                if self.density[i][j] > target:
                    excess_sum += self.density[i][j] - target
        return excess_sum / total_cell_area if total_cell_area > 0 else 0.0