# optimizer/penalty_update.py
"""
外层循环：根据 OFR 更新 λ（三档策略），调用内层优化。
"""

import numpy as np
from optimizer.inner_loop import inner_loop
from objective.density import compute_overflow_ratio
from objective.hpwl import total_hpwl
import config

def penalty_update(circuit, bin_grid, config_module):
    """
    执行外层迭代，直到 OFR 不再明显减少。
    """
    s0 = config_module.INITIAL_STEP
    nmax = config_module.get_nmax(len(circuit.movable_cells))
    max_iter = getattr(config_module, 'MAX_INNER_ITER', 500)  # 从config读取
    lambda_val = compute_initial_lambda(circuit, bin_grid)

    prev_ofr = None
    max_outer = config_module.MAX_OUTER_ITER
    for m in range(max_outer):
        best_u, best_f = inner_loop(circuit, bin_grid, lambda_val, s0, nmax, max_iter)

        ofr = compute_overflow_ratio(circuit, bin_grid)
        hpwl = total_hpwl(circuit)
        print(f"Outer iter {m}: OFR={ofr:.4f}, lambda={lambda_val:.5f}, HPWL={hpwl/1e6:.3f}e6")

        if prev_ofr is not None and ofr >= prev_ofr:
            break
        prev_ofr = ofr

        lambda_val = update_lambda(lambda_val, ofr, prev_ofr if m>0 else ofr, config_module)

    return circuit

def compute_initial_lambda(circuit, bin_grid):
    """按论文式 (16) 初始化 λ，或使用启发式值"""
    from optimizer.gradient import hpwl_gradient
    gx_w, gy_w = hpwl_gradient(circuit)
    norm_w = np.linalg.norm(np.concatenate((gx_w, gy_w)))
    from optimizer.density_gradient import density_gradient
    gx_d, gy_d = density_gradient(circuit, bin_grid, 1.0)
    norm_d = np.linalg.norm(np.concatenate((gx_d, gy_d)))
    if norm_d > 1e-12:
        return norm_w / norm_d
    else:
        return 0.01

def update_lambda(lambda_old, ofr, prev_ofr, config_module):
    delta1 = config_module.LAMBDA_GROWTH_SLOW
    delta2 = config_module.LAMBDA_GROWTH_MED
    delta3 = config_module.LAMBDA_GROWTH_FAST
    ofr_low = config_module.OFR_LOW_THRESHOLD
    if ofr < ofr_low:
        delta = delta1
    elif ofr >= ofr_low and ofr < 0.5 * prev_ofr:
        delta = delta2
    else:
        delta = delta3
    return lambda_old * delta