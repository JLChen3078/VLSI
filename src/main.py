# main.py
import time
import sys
import os

# 启用 Numba 高级优化
os.environ['NUMBA_OPT_LEVEL'] = '3'
os.environ['NUMBA_LOOP_VECTORIZE'] = '1'

from data.circuit import Circuit
from parser.nodes_parser import parse_nodes
from parser.nets_parser import parse_nets
from parser.scl_parser import parse_scl
from parser.pl_parser import parse_pl
from multilevel.placer import MultilevelPlacer
from objective.hpwl import total_hpwl
from save_result import save_history
from save_placement import save_placement
from save_metadata import save_metadata
from config import get_benchmark_config, set_global_seed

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

if __name__ == "__main__":
    # ----- 解析命令行参数（可选） -----
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", type=str, default="adaptec1", help="Benchmark name")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    # 设置随机种子
    set_global_seed(args.seed)

    # 获取 benchmark 配置
    cfg = get_benchmark_config(args.benchmark)
    log_file = cfg.get_log_file()
    sys.stdout = Tee(log_file)  # 重定向标准输出

    start_time = time.time()
    print("==============================")
    print("VLSI Global Placement (Nonsmooth Optimization - Paper Implementation)")
    print(f"Benchmark: {cfg.name}")
    print("==============================")

    circuit = Circuit()
    circuit.target_density = cfg.target_density

    # 1. 解析 .nodes
    cells = parse_nodes(cfg.nodes_file)
    for cell in cells.values():
        circuit.add_cell(cell)
    print(f"Cells: {len(circuit.cells)}, Movable: {len(circuit.movable_cells)}, Terminals: {len(circuit.terminals)}")

    # 2. 解析 .nets
    nets = parse_nets(cfg.nets_file, circuit.cells)
    for net in nets.values():
        circuit.add_net(net)
    print(f"Nets: {len(circuit.nets)}")

    # 3. 解析 .scl （会设置 core 和 rows）
    parse_scl(cfg.scl_file, circuit)
    print(f"Core region: ({circuit.core_x}, {circuit.core_y}) -> ({circuit.core_x+circuit.core_width}, {circuit.core_y+circuit.core_height})")
    print(f"Number of rows: {len(circuit.rows)}")

    # 4. 解析 .pl （固定终端位置）
    parse_pl(cfg.pl_file, circuit.cells)

    # 计算初始 HPWL
    hpwl_initial = total_hpwl(circuit)
    print(f"Initial HPWL (before placement): {hpwl_initial/1e6:.2f} ×10^6")

    # 5. 执行多层级布局
    placer = MultilevelPlacer(circuit)
    history = placer.place()  # 返回每层优化后的 HPWL 列表（至少包含初始和最终）

    # 6. 保存结果
    save_placement(circuit, cfg.get_result_file("pl"))
    final_hpwl = total_hpwl(circuit)
    # 将初始和最终值加入历史（若 placer 未返回，则手动构造）
    if history is None or len(history) == 0:
        history = [hpwl_initial, final_hpwl]
    else:
        # 确保历史中包含初始和最终
        if history[0] != hpwl_initial:
            history.insert(0, hpwl_initial)
        if history[-1] != final_hpwl:
            history.append(final_hpwl)
    save_history(history, benchmark=cfg.name)

    # 7. 保存元数据
    save_metadata(circuit, history, start_time, iterations=len(history), filename=cfg.get_result_file("json"))

    end_time = time.time()
    total_time = end_time - start_time
    print("Optimization finished.")
    print(f"Final HPWL: {final_hpwl/1e6:.2f} ×10^6")
    print(f"Total runtime: {total_time:.2f} seconds")

    # 恢复标准输出
    sys.stdout.stdout = sys.__stdout__
    sys.stdout.file.close()