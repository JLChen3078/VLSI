# main.py
import time
import sys
from parser.nodes_parser import read_nodes
from parser.nets_parser import read_nets
from parser.scl_parser import read_scl
from parser.pl_parser import read_pl
from data.circuit import Circuit
from objective.hpwl import total_hpwl
from multilevel.placer import MultilevelPlacer
from save_result import save_history
from save_placement import save_placement
from config import *

# ------ 日志重定向（同时输出到终端和文件）------
class Tee:
    def __init__(self, filename):
        self.file = open(filename, 'w')
        self.stdout = sys.stdout
    def write(self, message):
        self.stdout.write(message)
        self.file.write(message)
    def flush(self):
        self.stdout.flush()
        self.file.flush()

log_file = get_log_file()
sys.stdout = Tee(log_file)

if __name__ == "__main__":
    start_time = time.time()
    print("==============================")
    print("VLSI Global Placement (Nonsmooth Optimization - Paper Implementation)")
    print(f"Benchmark: {BENCHMARK_NAME}")
    print("==============================")

    circuit = Circuit()

    cells = read_nodes(NODES_FILE)
    for cell in cells.values():
        circuit.add_cell(cell)
    print(f"Cells: {len(circuit.cells)}, Movable: {len(circuit.movable_cells)}, Terminals: {len(circuit.terminals)}")

    nets = read_nets(NETS_FILE, circuit.cells)
    for net in nets.values():
        circuit.add_net(net)
    print(f"Nets: {len(circuit.nets)}")

    scl = read_scl(SCL_FILE)
    core_x = scl["core_min_x"]
    core_y = scl["core_min_y"]
    core_width = scl["width"]
    core_height = scl["height"]
    circuit.set_core(core_x, core_y, core_width, core_height)
    circuit.rows = scl["rows"]
    print(f"Chip core: ({core_x}, {core_y}) -> ({core_x + core_width}, {core_y + core_height})")

    read_pl(PL_FILE, circuit.cells, core_x, core_y)
    print("Terminals positioned from .pl file.")

    # ---------- 删除原来的随机初始化 ----------
    # random_initialize(circuit)   # 不再需要，因为 placer 内部会做 QP 初始化

    hpwl_initial = total_hpwl(circuit)
    print(f"Initial HPWL (before placement): {hpwl_initial/1e6:.2f} ×10^6")

    placer = MultilevelPlacer(circuit,
                              initial_bins=INITIAL_BINS,
                              target_density=TARGET_DENSITY,
                              initial_step=INITIAL_STEP,
                              max_iter_outer=MAX_OUTER_ITER,
                              max_iter_inner=MAX_INNER_ITER)
    placer.place()

    save_placement(circuit, get_result_file("pl"))
    final_hpwl = total_hpwl(circuit)
    save_history([hpwl_initial, final_hpwl], benchmark=BENCHMARK_NAME)

    end_time = time.time()
    total_time = end_time - start_time
    print("Optimization finished.")
    print(f"Final HPWL: {final_hpwl/1e6:.2f} ×10^6")
    print(f"Total runtime: {total_time:.2f} seconds")

    # 恢复标准输出（关闭文件）
    sys.stdout.stdout = sys.__stdout__
    sys.stdout.file.close()