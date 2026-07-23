def net_hpwl(net):
    if net.num_pins <= 1:
        return 0.0
    xs = []
    ys = []
    for cell, ox, oy in net.pins:
        xs.append(cell.x + ox)
        ys.append(cell.y + oy)
    return (max(xs) - min(xs)) + (max(ys) - min(ys))

def total_hpwl(circuit):
    hpwl = 0.0
    for net in circuit.nets.values():
        hpwl += net_hpwl(net)
    return hpwl