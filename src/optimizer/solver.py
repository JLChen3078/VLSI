# optimizer/solver.py
"""
主优化入口，调用外层 penalty_update。
"""
from optimizer.penalty_update import penalty_update

def solve(circuit, bin_grid, config):
    return penalty_update(circuit, bin_grid, config)