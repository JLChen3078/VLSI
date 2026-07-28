# optimizer/total_gradient.py
"""
合并 HPWL 次梯度和密度惩罚次梯度，得到总梯度。
"""

import numpy as np

def total_gradient(circuit, bin_grid, lambda_val):
    """
    返回 gx, gy (numpy arrays) 即 ∂f/∂x, ∂f/∂y。
    """
    from optimizer.gradient import hpwl_gradient
    from optimizer.density_gradient import density_gradient

    gx_wire, gy_wire = hpwl_gradient(circuit)
    gx_dens, gy_dens = density_gradient(circuit, bin_grid, lambda_val)

    gx = gx_wire + gx_dens
    gy = gy_wire + gy_dens
    return gx, gy