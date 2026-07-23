class Net:
    def __init__(self, name):
        self.name = name
        # 每个元素为 (cell, offset_x, offset_y)
        self.pins = []  

    def add_pin(self, cell, offset_x, offset_y):
        self.pins.append((cell, offset_x, offset_y))

    def add_cell(self, cell):
        """保留旧接口用于兼容，但建议使用 add_pin"""
        self.add_pin(cell, 0.0, 0.0)

    @property
    def num_pins(self):
        return len(self.pins)