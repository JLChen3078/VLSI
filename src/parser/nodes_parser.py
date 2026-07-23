from data.cell import Cell


def read_nodes(filename):
    cells = {}

    with open(filename, "r") as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            if line.startswith("#"):
                continue

            if "UCLA" in line:
                continue

            if "NumNodes" in line:
                continue

            if "NumTerminals" in line:
                continue

            parts = line.split()

            if len(parts) < 3:
                continue

            name = parts[0]
            width = float(parts[1])
            height = float(parts[2])

            terminal = False

            if "terminal" in parts:
                terminal = True

            cell = Cell(
                name,
                width,
                height,
                terminal
            )

            cells[name] = cell

    return cells