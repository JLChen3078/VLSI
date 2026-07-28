# scl_parser.py
"""
解析 ISPD Bookshelf 格式 .scl 文件(芯片行/site信息)。

文件格式(以adaptec1.scl为例):
    NumRows : 890

    CoreRow Horizontal
      Coordinate    :   459
      Height        :   12
      Sitewidth     :    1
      Sitespacing   :    1
      Siteorient    :    1
      Sitesymmetry  :    1
      SubrowOrigin  :    459	NumSites  :  10692
    End

每个CoreRow描述一行(row)：Coordinate是行的y坐标(下边界)，Height是行高，
SubrowOrigin是行的x起点，NumSites*Sitespacing是行宽。

core区域(整个可布局区域)由所有行的并集包围盒确定，parse_scl()解析完全部行后
自动计算 core_x/core_y/core_width/core_height 并写入 circuit。
"""


class Row:
    """一行(placement row)的几何/site信息，供legalization阶段使用。"""

    def __init__(self, coordinate, height, sitewidth, sitespacing,
                 siteorient, sitesymmetry, subrow_origin, num_sites):
        self.coordinate = coordinate
        self.height = height
        self.sitewidth = sitewidth
        self.sitespacing = sitespacing
        self.siteorient = siteorient
        self.sitesymmetry = sitesymmetry
        self.subrow_origin = subrow_origin
        self.num_sites = num_sites

    @property
    def x_start(self):
        return self.subrow_origin

    @property
    def x_end(self):
        return self.subrow_origin + self.num_sites * self.sitespacing

    @property
    def y_start(self):
        return self.coordinate

    @property
    def y_end(self):
        return self.coordinate + self.height

    def __repr__(self):
        return f"Row(y=[{self.y_start},{self.y_end}], x=[{self.x_start},{self.x_end}])"


def parse_scl(filepath, circuit):
    """
    解析.scl文件，把每一行(Row)加入circuit.rows，并根据所有行的
    并集包围盒设置circuit的core区域。
    """
    num_rows_declared = None

    coordinate = height = sitewidth = sitespacing = None
    siteorient = sitesymmetry = subrow_origin = num_sites = None
    in_row = False

    with open(filepath, "r") as f:
        for raw_line in f:
            line = raw_line.strip()

            if not line or line.startswith("#") or line.startswith("UCLA"):
                continue

            if line.startswith("NumRows"):
                num_rows_declared = int(line.split(":", 1)[1].strip())
                continue

            if line.startswith("CoreRow"):
                in_row = True
                coordinate = height = sitewidth = sitespacing = None
                siteorient = sitesymmetry = subrow_origin = num_sites = None
                continue

            if not in_row:
                continue

            if line.startswith("End"):
                row = Row(coordinate, height, sitewidth, sitespacing,
                          siteorient, sitesymmetry, subrow_origin, num_sites)
                circuit.add_row(row)
                in_row = False
                continue

            if line.startswith("Coordinate"):
                coordinate = float(line.split(":", 1)[1].strip())
            elif line.startswith("Height"):
                height = float(line.split(":", 1)[1].strip())
            elif line.startswith("Sitewidth"):
                sitewidth = float(line.split(":", 1)[1].strip())
            elif line.startswith("Sitespacing"):
                sitespacing = float(line.split(":", 1)[1].strip())
            elif line.startswith("Siteorient"):
                siteorient = line.split(":", 1)[1].strip()
            elif line.startswith("Sitesymmetry"):
                sitesymmetry = line.split(":", 1)[1].strip()
            elif line.startswith("SubrowOrigin"):
                # 该行同时包含 SubrowOrigin 和 NumSites 两个字段:
                # "SubrowOrigin  :    459    NumSites  :  10692"
                after_colon = line.split(":", 1)[1]
                if "NumSites" in after_colon:
                    origin_part, sites_part = after_colon.split("NumSites")
                    subrow_origin = float(origin_part.strip())
                    num_sites = int(sites_part.split(":", 1)[1].strip())
                else:
                    subrow_origin = float(after_colon.strip())

    if num_rows_declared is not None and len(circuit.rows) != num_rows_declared:
        print(f"[WARN] scl_parser: parsed {len(circuit.rows)} rows, "
              f"but header declares NumRows={num_rows_declared}")

    if circuit.rows:
        core_x = min(r.x_start for r in circuit.rows)
        core_x_max = max(r.x_end for r in circuit.rows)
        core_y = min(r.y_start for r in circuit.rows)
        core_y_max = max(r.y_end for r in circuit.rows)
        circuit.set_core(core_x, core_y, core_x_max - core_x, core_y_max - core_y)
    else:
        print("[WARN] scl_parser: no rows parsed, core region not set")

    return circuit.rows