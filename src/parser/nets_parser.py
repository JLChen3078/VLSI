# nets_parser.py
"""
解析 ISPD Bookshelf 格式 .nets 文件。

文件格式(以adaptec1.nets为例):
    NumNets : 221142
    NumPins : 944053

    NetDegree : 4   n0
    	o197239	I : -0.500000	-6.000000
    	o197110	O : -1.500000	-3.000000
    	o85644	I : -6.000000	-2.000000
    	o0	I : -3.000000	-5.000000

每个pin行: <node_name> <I|O> : <offset_x> <offset_y>
offset是相对node【中心】的坐标偏移量；I/O只表示pin方向(输入/输出)，
不影响几何计算，本parser读取但不使用。
"""

from data.net import Net


def parse_nets(filepath, cells):
    """
    解析.nets文件，返回 name -> Net 的字典。

    参数：
        cells: nodes_parser.parse_nodes() 返回的 name->Cell 字典，
               用于把pin行的node_name解析为Cell对象引用。
               必须在调用本函数前已经解析完.nodes(不要求先解析.pl，
               因为offset只依赖cell的width/height，与坐标无关)。
    """
    nets = {}
    num_nets_declared = None
    num_pins_declared = None

    current_net = None

    with open(filepath, "r") as f:
        for raw_line in f:
            line = raw_line.strip()

            if not line or line.startswith("#") or line.startswith("UCLA"):
                continue

            if line.startswith("NumNets"):
                num_nets_declared = int(line.split(":", 1)[1].strip())
                continue
            if line.startswith("NumPins"):
                num_pins_declared = int(line.split(":", 1)[1].strip())
                continue

            if line.startswith("NetDegree"):
                # 格式: NetDegree : <degree>   <net_name>
                after_colon = line.split(":", 1)[1].strip()
                parts = after_colon.split()
                net_name = parts[1] if len(parts) > 1 else f"net_{len(nets)}"

                current_net = Net(net_name)
                nets[net_name] = current_net
                continue

            # 否则是pin记录行: <node_name> <I|O> : <offset_x> <offset_y>
            if current_net is None:
                continue  # 在遇到第一个NetDegree之前的异常行，跳过

            if ":" in line:
                left, right = line.split(":", 1)
                left_tokens = left.split()
                right_tokens = right.split()

                node_name = left_tokens[0]
                offset_x = float(right_tokens[0]) if len(right_tokens) > 0 else 0.0
                offset_y = float(right_tokens[1]) if len(right_tokens) > 1 else 0.0
            else:
                tokens = line.split()
                if not tokens:
                    continue
                node_name = tokens[0]
                offset_x = 0.0
                offset_y = 0.0

            cell = cells.get(node_name)
            if cell is None:
                print(f"[WARN] nets_parser: pin references unknown node '{node_name}', skipped")
                continue

            current_net.add_pin(cell, offset_x, offset_y)

    if num_nets_declared is not None and len(nets) != num_nets_declared:
        print(f"[WARN] nets_parser: parsed {len(nets)} nets, "
              f"but header declares NumNets={num_nets_declared}")

    if num_pins_declared is not None:
        actual_pins = sum(net.num_pins for net in nets.values())
        if actual_pins != num_pins_declared:
            print(f"[WARN] nets_parser: parsed {actual_pins} pins, "
                  f"but header declares NumPins={num_pins_declared}")

    return nets