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
        self.total_cell_area = 0.0
        self.target_density = 0.8

    def add_cell(self, cell):
        self.cells[cell.name] = cell
        self.total_cell_area += cell.area
        if cell.terminal:
            self.terminals.append(cell)
        else:
            self.movable_cells.append(cell)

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