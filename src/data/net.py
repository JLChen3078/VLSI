# net.py

class Net:
    """
    网类：pins存储为 (cell, offset_x, offset_y) 三元组列表。
    offset是相对cell中心的偏移量(与.nets文件定义一致)。
    """

    def __init__(self, name):
        self.name = name
        self.pins = []
        self.net_weight = 1.0  # ISPD2005 .wts为空，恒为1.0

    def add_pin(self, cell, offset_x, offset_y):
        self.pins.append((cell, offset_x, offset_y))
        cell.add_pin(self, offset_x, offset_y)

    @property
    def num_pins(self):
        return len(self.pins)

    def _pin_coords(self, axis):
        if axis == 'x':
            return [cell.x + ox for (cell, ox, oy) in self.pins]
        elif axis == 'y':
            return [cell.y + oy for (cell, ox, oy) in self.pins]
        else:
            raise ValueError("axis must be 'x' or 'y'")

    def get_extreme_pins(self, axis='x'):
        coords = self._pin_coords(axis)
        if not coords:
            return None, None, None, None
        min_idx = min(range(len(coords)), key=lambda i: coords[i])
        max_idx = max(range(len(coords)), key=lambda i: coords[i])
        return min_idx, max_idx, coords[min_idx], coords[max_idx]

    def is_inner_pin(self, pin_index, axis='x'):
        min_idx, max_idx, min_c, max_c = self.get_extreme_pins(axis)
        if min_idx is None:
            return False
        if min_c == max_c:
            return False
        return pin_index != min_idx and pin_index != max_idx

    def get_pin_weight(self, pin_index, axis='x', inner_weight=0.0):
        pe = self.num_pins
        if pe <= 1:
            return 0.0
        if self.is_inner_pin(pin_index, axis=axis):
            return inner_weight
        return 1.0 / (pe - 1)

    def __repr__(self):
        return f"Net(name={self.name}, num_pins={self.num_pins})"