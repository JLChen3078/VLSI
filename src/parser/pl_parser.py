def read_pl(filename, cells, core_x, core_y):
    matched = 0
    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "UCLA" in line:
                continue
            parts = line.split()
            if len(parts) < 3:
                continue
            name = parts[0]
            if name not in cells:
                continue
            x = float(parts[1])
            y = float(parts[2])
            cell = cells[name]
            # PL 坐标是左下角，转为相对 core 原点的中心坐标
            center_x = x + cell.width / 2 - core_x
            center_y = y + cell.height / 2 - core_y
            if cell.terminal:
                cell.set_position(center_x, center_y)
            matched += 1
    return cells