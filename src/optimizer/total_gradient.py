from optimizer.gradient import hpwl_gradient
from optimizer.density_gradient import density_gradient

def total_gradient(circuit, grid, lam):
    wire_grad = hpwl_gradient(circuit)
    density_grad = density_gradient(circuit, grid)
    total = {}
    for cell in circuit.movable_cells:
        name = cell.name
        gx = wire_grad[name][0] + lam * density_grad[name][0]
        gy = wire_grad[name][1] + lam * density_grad[name][1]
        total[name] = [gx, gy]
    return total