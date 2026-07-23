import random

def random_initialize(circuit):
    width = circuit.width
    height = circuit.height
    for cell in circuit.movable_cells:
        x = random.uniform(cell.width / 2, width - cell.width / 2)
        y = random.uniform(cell.height / 2, height - cell.height / 2)
        cell.set_position(x, y)