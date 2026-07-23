import os

def save_placement(circuit, filename):
    """filename 应包含完整路径，由 main.py 传入"""
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    with open(filename, "w") as f:
        f.write("UCLA pl 1.0\n")
        for cell in circuit.movable_cells:
            pl_x = cell.x - cell.width / 2 + circuit.core_x
            pl_y = cell.y - cell.height / 2 + circuit.core_y
            f.write(f"{cell.name}\t{pl_x:.6f}\t{pl_y:.6f}\t: N\n")
        for cell in circuit.terminals:
            pl_x = cell.x - cell.width / 2 + circuit.core_x
            pl_y = cell.y - cell.height / 2 + circuit.core_y
            f.write(f"{cell.name}\t{pl_x:.6f}\t{pl_y:.6f}\t: N\n")
    print(f"Placement saved to {filename}")