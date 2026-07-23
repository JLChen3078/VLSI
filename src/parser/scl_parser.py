import re

def read_scl(filename):
    rows = []
    chip_width = 0
    chip_height = 0
    core_min_x = None
    core_min_y = None
    core_max_x = None
    core_max_y = None

    current_row = {}
    site_width = 1

    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("CoreRow"):
                current_row = {}
                continue

            if "Coordinate" in line:
                parts = line.split(":")
                if len(parts) >= 2:
                    y = int(parts[1].strip())
                    current_row["y"] = y
                    if core_min_y is None or y < core_min_y:
                        core_min_y = y
                continue

            if "Height" in line:
                parts = line.split(":")
                if len(parts) >= 2:
                    h = int(parts[1].strip())
                    current_row["height"] = h
                continue

            if "Sitewidth" in line:
                parts = line.split(":")
                if len(parts) >= 2:
                    site_width = int(parts[1].strip())
                continue

            if "SubrowOrigin" in line:
                match = re.search(r'SubrowOrigin\s*:\s*(\d+)\s+NumSites\s*:\s*(\d+)', line)
                if match:
                    x = int(match.group(1))
                    num_sites = int(match.group(2))
                    width = num_sites * site_width
                    row = {
                        "y": current_row.get("y", 0),
                        "height": current_row.get("height", 0),
                        "x": x,
                        "width": width
                    }
                    rows.append(row)
                    chip_width = max(chip_width, width)
                    if core_min_x is None or x < core_min_x:
                        core_min_x = x
                    if core_max_x is None or x + width > core_max_x:
                        core_max_x = x + width
                    y = row["y"]
                    h = row["height"]
                    if core_min_y is None or y < core_min_y:
                        core_min_y = y
                    if core_max_y is None or y + h > core_max_y:
                        core_max_y = y + h
                continue

    if rows:
        chip_height = core_max_y - core_min_y if core_max_y is not None and core_min_y is not None else 0

    return {
        "width": chip_width,
        "height": chip_height,
        "rows": rows,
        "core_min_x": core_min_x if core_min_x is not None else 0,
        "core_min_y": core_min_y if core_min_y is not None else 0,
        "core_max_x": core_max_x,
        "core_max_y": core_max_y,
    }