# pl_parser.py
"""
解析 ISPD Bookshelf 格式 .pl 文件(单元位置)。

文件格式(以adaptec1.pl为例):
    o0	0	0	: N
    o1	0	0	: N
    ...
    (部分benchmark的terminal行可能带 /FIXED 或 /FIXED_NI 后缀)

每行: <name> <x> <y> : <orientation> [/FIXED | /FIXED_NI]

!!! 关键点 !!!
.pl文件给出的(x,y)是该cell外接矩形的【左下角坐标】，不是中心坐标！
本parser会自动转换: center_x = x + width/2, center_y = y + height/2
(width/height取自该cell在.nodes中已解析好的Cell.width/height，
 因此必须先调用nodes_parser.parse_nodes()、再调用本函数)。

orientation(N/S/E/W/FN/FS/FE/FW)理论上会影响.nets里pin offset的
旋转/镜像变换，但ISPD2005/2006 benchmark中绝大多数movable cell
朝向为默认'N'。本parser当前【不处理】非N朝向的offset旋转，仅打印警告
计数，若某benchmark非N朝向cell数量可观，需要在net.py的pin坐标计算里
补充旋转/镜像变换逻辑。
"""


def parse_pl(filepath, cells):
    """
    解析.pl文件，将每个cell的【中心坐标】写入对应的Cell对象。

    参数：
        cells: name -> Cell 字典(来自nodes_parser.parse_nodes())
    """
    parsed_count = 0
    non_north_count = 0

    with open(filepath, "r") as f:
        for raw_line in f:
            line = raw_line.strip()

            if not line or line.startswith("#") or line.startswith("UCLA"):
                continue

            if ":" not in line:
                continue

            left, right = line.split(":", 1)
            left_tokens = left.split()
            if len(left_tokens) < 3:
                continue

            name = left_tokens[0]
            x_ll = float(left_tokens[1])   # 左下角x
            y_ll = float(left_tokens[2])   # 左下角y

            right_tokens = right.split()
            orientation = right_tokens[0] if right_tokens else "N"

            cell = cells.get(name)
            if cell is None:
                print(f"[WARN] pl_parser: position references unknown node '{name}', skipped")
                continue

            # 左下角坐标 -> 中心坐标 (关键转换!)
            center_x = x_ll + cell.width / 2.0
            center_y = y_ll + cell.height / 2.0
            cell.set_position(center_x, center_y)

            if orientation != "N":
                non_north_count += 1

            parsed_count += 1

    if non_north_count > 0:
        print(f"[WARN] pl_parser: {non_north_count} cells have non-'N' orientation; "
              f"pin offset rotation is NOT applied in current implementation.")

    if parsed_count != len(cells):
        print(f"[WARN] pl_parser: positioned {parsed_count} cells, "
              f"but {len(cells)} cells exist in circuit "
              f"(unpositioned cells remain at default (0,0) center).")

    return parsed_count