# circuit.py

import numpy as np


class Circuit:
    def __init__(self):
        self.cells = {}
        self.nets = {}
        self.movable_cells = []
        self.terminals = []

        self.width = 0.0
        self.height = 0.0

        self.core_x = 0.0
        self.core_y = 0.0
        self.core_width = 0.0
        self.core_height = 0.0

        self.rows = []

        self.total_movable_area = 0.0
        self.total_cell_area = 0.0

        self.target_density = 0.8

        # 当前层的BinGrid实例，由multilevel/placer.py每层解聚时通过
        # set_bin_grid()重建/替换
        self.bin_grid = None

    def add_cell(self, cell):
        self.cells[cell.name] = cell
        self.total_cell_area += cell.area

        if cell.terminal:
            self.terminals.append(cell)
        else:
            self.movable_cells.append(cell)
            self.total_movable_area += cell.area

    def add_net(self, net):
        self.nets[net.name] = net

    def set_core(self, x, y, w, h):
        self.core_x = x
        self.core_y = y
        self.core_width = w
        self.core_height = h
        self.width = w
        self.height = h

    def set_size(self, width, height):
        self.width = width
        self.height = height

    def add_row(self, row):
        self.rows.append(row)

    def movable_count(self):
        return len(self.movable_cells)

    def terminal_count(self):
        return len(self.terminals)

    def net_count(self):
        return len(self.nets)

    def pin_count(self):
        return sum(net.num_pins for net in self.nets.values())

    # ---------------------------------------------------------
    # BinGrid 生命周期管理
    # ---------------------------------------------------------

    def set_bin_grid(self, bin_grid):
        """由multilevel/placer.py在每层解聚开始前调用，绑定/替换当前层BinGrid"""
        self.bin_grid = bin_grid

    def clear_bin_grid(self):
        if self.bin_grid is not None:
            self.bin_grid.clear_density()

    # ---------------------------------------------------------
    # solver 桥接接口：Circuit <-> 坐标向量
    # ---------------------------------------------------------

    def get_position_vector(self):
        n = len(self.movable_cells)
        u = np.empty(2 * n, dtype=np.float64)
        for i, c in enumerate(self.movable_cells):
            u[i] = c.x
            u[n + i] = c.y
        return u

    def set_position_vector(self, u):
        n = len(self.movable_cells)
        expected_len = 2 * n
        if len(u) != expected_len:
            raise ValueError(
                f"position vector length mismatch: got {len(u)}, expected {expected_len}"
            )
        xs = u[:n]
        ys = u[n:]
        for c, x, y in zip(self.movable_cells, xs, ys):
            c.set_position(x, y)

    def get_cell_index_map(self):
        return {c.name: i for i, c in enumerate(self.movable_cells)}

    def __repr__(self):
        return (f"Circuit(cells={len(self.cells)}, movable={len(self.movable_cells)}, "
                f"terminals={len(self.terminals)}, nets={len(self.nets)})")