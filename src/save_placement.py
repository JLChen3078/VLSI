# save_placement.py
import os

def save_placement(circuit, filename):
    """保存 .pl 文件，坐标转换为左下角格式（绝对坐标）"""
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    with open(filename, "w") as f:
        f.write("UCLA pl 1.0\n")
        # 可移动单元
        for cell in circuit.movable_cells:
            pl_x = cell.x - cell.width / 2.0
            pl_y = cell.y - cell.height / 2.0
            f.write(f"{cell.name}\t{pl_x:.6f}\t{pl_y:.6f}\t: N\n")
        # 固定端子
        for cell in circuit.terminals:
            pl_x = cell.x - cell.width / 2.0
            pl_y = cell.y - cell.height / 2.0
            f.write(f"{cell.name}\t{pl_x:.6f}\t{pl_y:.6f}\t: N /FIXED\n")
    print(f"Placement saved to {filename}")