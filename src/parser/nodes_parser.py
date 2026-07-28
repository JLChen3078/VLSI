# nodes_parser.py
"""
解析 ISPD Bookshelf 格式 .nodes 文件。

文件格式(以adaptec1.nodes为例):
    UCLA nodes 1.0
    # comments...
    NumNodes : 211447
    NumTerminals : 543
    	o0	8	12
    	o210904	500	2136	terminal

每行: <name> <width> <height> [terminal|terminal_NI]

注意：ISPD2005 benchmark(adaptec1-4/bigblue1-4)只有 'terminal' 标记，
没有 'terminal_NI'(terminal_NI是ISPD2006引入的)。本parser两者都兼容支持，
对ISPD2005数据集，解析结果中 terminal_NI 恒为 False。
"""

from data.cell import Cell


def parse_nodes(filepath):
    """
    解析.nodes文件，返回 name -> Cell 的字典(按文件出现顺序)。

    注意：此阶段cell坐标保持默认(0.0, 0.0)，实际坐标在pl_parser.parse_pl()
    中解析.pl文件后写入(且需要做左下角->中心坐标的转换，见pl_parser.py)。
    """
    cells = {}
    num_nodes_declared = None
    num_terminals_declared = None

    with open(filepath, "r") as f:
        for raw_line in f:
            line = raw_line.strip()

            if not line or line.startswith("#") or line.startswith("UCLA"):
                continue

            if line.startswith("NumNodes"):
                num_nodes_declared = int(line.split(":", 1)[1].strip())
                continue
            if line.startswith("NumTerminals"):
                num_terminals_declared = int(line.split(":", 1)[1].strip())
                continue

            tokens = line.split()
            if len(tokens) < 3:
                continue  # 跳过异常行，避免脏数据导致整体解析中断

            name = tokens[0]
            width = float(tokens[1])
            height = float(tokens[2])

            terminal = False
            terminal_NI = False
            if len(tokens) >= 4:
                flag = tokens[3]
                if flag == "terminal":
                    terminal = True
                elif flag == "terminal_NI":
                    terminal = True
                    terminal_NI = True

            cells[name] = Cell(name, width, height,
                                terminal=terminal, terminal_NI=terminal_NI)

    if num_nodes_declared is not None and len(cells) != num_nodes_declared:
        print(f"[WARN] nodes_parser: parsed {len(cells)} nodes, "
              f"but header declares NumNodes={num_nodes_declared}")

    if num_terminals_declared is not None:
        actual_terminals = sum(1 for c in cells.values() if c.terminal)
        if actual_terminals != num_terminals_declared:
            print(f"[WARN] nodes_parser: parsed {actual_terminals} terminals, "
                  f"but header declares NumTerminals={num_terminals_declared}")

    return cells