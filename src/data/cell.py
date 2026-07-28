# cell.py

class Cell:
    """
    单元类：只保存静态几何属性和当前坐标(中心坐标)。
    梯度(gradient_x/y)与共轭方向(direction_x/y)不存储在Cell上，
    由 optimizer/solver.py 用 NumPy 向量统一管理。

    注意：self.x/self.y 始终是中心坐标。.pl文件给出的是左下角坐标，
    转换逻辑在 parser/pl_parser.py 里完成，Cell本身不做转换。
    """

    def __init__(
        self,
        name,
        width,
        height,
        terminal=False,
        terminal_NI=False,
    ):
        self.name = name

        self.width = width
        self.height = height
        self.area = width * height

        # center coordinate
        self.x = 0.0
        self.y = 0.0

        self.terminal = terminal          # 是否为端子（固定，通常不可移动）
        self.terminal_NI = terminal_NI     # 是否为NI端子（ISPD2005恒为False）
        self.movable = not terminal

        # (net, offset_x, offset_y) 三元组列表
        self.pins_in_nets = []

    def add_pin(self, net, offset_x=0.0, offset_y=0.0):
        self.pins_in_nets.append((net, offset_x, offset_y))

    def set_position(self, x, y):
        self.x = x
        self.y = y

    def pin_x(self, offset_x):
        return self.x + offset_x

    def pin_y(self, offset_y):
        return self.y + offset_y

    def __repr__(self):
        return (f"Cell(name={self.name}, w={self.width}, h={self.height}, "
                f"pos=({self.x:.2f},{self.y:.2f}), terminal={self.terminal})")