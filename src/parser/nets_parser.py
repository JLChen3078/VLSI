from data.net import Net

def read_nets(filename, cells):
    nets = {}
    current_net = None
    reading = False

    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "UCLA" in line:
                continue
            if line.startswith("NetDegree"):
                # 格式: "NetDegree : 4   n0" 或 "NetDegree : 2   n1"
                parts = line.split()
                net_name = "net_" + str(len(nets))
                current_net = Net(net_name)
                nets[net_name] = current_net
                reading = True
                continue

            if reading:
                if line.startswith("EndNet"):
                    reading = False
                    continue
                # 解析 pin 行: "o197239 I : -0.500000 -6.000000"
                # 使用 split() 后：['o197239', 'I', ':', '-0.500000', '-6.000000']
                parts = line.split()
                if len(parts) < 5:
                    continue
                cell_name = parts[0]
                # parts[1] 是 I/O，忽略
                # parts[2] 是冒号
                offset_x = float(parts[3])
                offset_y = float(parts[4])
                if cell_name in cells:
                    cell = cells[cell_name]
                    current_net.add_pin(cell, offset_x, offset_y)
                continue

    return nets