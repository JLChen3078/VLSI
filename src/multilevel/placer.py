# multilevel/placer.py
import math
import random
from tqdm import tqdm

from optimizer.solver import solve
from multilevel.cluster import perform_clustering, create_leaf_nodes
from data.bin_grid import BinGrid
from data.circuit import Circuit
from data.cell import Cell
from data.net import Net
from placement.initializer import quadratic_initialize_nodes
from legalization.lookahead_legalize import lookahead_legalize
from legalization.macro_shifting import macro_shifting
from legalization.whitespace_alloc import whitespace_alloc
import config

class MultilevelPlacer:
    def __init__(self, circuit):
        self.circuit = circuit
        self.levels = []

    def place(self):
        hpwl_history = []
        initial_hpwl = self._compute_hpwl()
        hpwl_history.append(initial_hpwl)

        self._cluster()
        self._decluster(hpwl_history)

        lookahead_legalize(self.circuit, self.circuit.rows)
        final_hpwl = self._compute_hpwl()
        hpwl_history.append(final_hpwl)

        return hpwl_history

    def _compute_hpwl(self):
        from objective.hpwl import total_hpwl
        return total_hpwl(self.circuit)

    def _cluster(self):
        num_movable = len(self.circuit.movable_cells)
        current = config.INITIAL_BINS
        target_clusters = current * current
        nodes = create_leaf_nodes(self.circuit)
        self.levels = [nodes]

        if num_movable <= target_clusters:
            print(f"No clustering performed ({num_movable} cells <= target {target_clusters}).")
            return

        level = 1
        while len(nodes) > target_clusters:
            next_target = max(len(nodes) // config.CLUSTER_RATIO, target_clusters)
            nodes = perform_clustering(nodes, self.circuit, next_target)
            self.levels.append(nodes)
            level += 1
            print(f"  Level {level}: {len(nodes)} clusters (target was {next_target})")

        self.levels = list(reversed(self.levels))
        print(f"Clustering done. Levels: {len(self.levels)} (coarsest: {len(self.levels[0])}, finest: {len(self.levels[-1])})")

    def _decluster(self, hpwl_history):
        if not self.levels:
            return

        coarse_nodes = self.levels[0]
        quadratic_initialize_nodes(coarse_nodes, self.circuit)

        for node in coarse_nodes:
            radius = math.sqrt(node.area) * 0.05 if node.area > 0 else 0.1
            angle = random.uniform(0, 2 * math.pi)
            node.x += radius * math.cos(angle)
            node.y += radius * math.sin(angle)
            node.x = max(self.circuit.core_x, min(self.circuit.core_x + self.circuit.core_width, node.x))
            node.y = max(self.circuit.core_y, min(self.circuit.core_y + self.circuit.core_height, node.y))

        total_levels = len(self.levels)
        with tqdm(total=total_levels, desc="Declustering levels", unit="level") as pbar:
            for level_idx, nodes in enumerate(self.levels):
                is_finest = (level_idx == total_levels - 1)
                pbar.set_description(f"Level {level_idx} ({len(nodes)} nodes)")
                pbar.update(0)

                print(f"\n--- Declustering level {level_idx}, clusters = {len(nodes)}, finest={is_finest} ---")

                bin_scale = 2 ** level_idx
                num_bins = config.INITIAL_BINS * bin_scale
                max_bins = int(math.sqrt(len(self.circuit.movable_cells)))
                num_bins = min(num_bins, max_bins)
                num_bins = max(num_bins, 10)

                temp_circuit = self._build_temp_circuit(nodes)

                bin_grid = BinGrid(
                    self.circuit.core_x, self.circuit.core_y,
                    self.circuit.core_width, self.circuit.core_height,
                    num_bins, num_bins
                )
                bin_grid.target_density = self.circuit.target_density

                solve(temp_circuit, bin_grid, config)

                # 回写位置：使用 str(node.id) 作为键
                for node in nodes:
                    cell = temp_circuit.cells[str(node.id)]   # 修改点
                    node.x = cell.x
                    node.y = cell.y

                if is_finest:
                    for node in nodes:
                        if len(node.cells) == 1:
                            cell = node.cells[0]
                            cell.x = node.x
                            cell.y = node.y
                    lookahead_legalize(self.circuit, self.circuit.rows)
                    hpwl = self._compute_hpwl()
                    hpwl_history.append(hpwl)
                else:
                    macro_shifting(temp_circuit)
                    whitespace_alloc(temp_circuit)
                    self._expand_clusters(nodes, self.levels[level_idx + 1])

                pbar.update(1)

    def _expand_clusters(self, parent_nodes, child_nodes):
        pos_map = {node.id: (node.x, node.y) for node in parent_nodes}

        for child in child_nodes:
            if child.id in pos_map:
                cx, cy = pos_map[child.id]
                stack = [(child, cx, cy)]
                while stack:
                    node, px, py = stack.pop()
                    if node.id in pos_map:
                        node.x, node.y = pos_map[node.id]
                    else:
                        radius = math.sqrt(node.area / math.pi) * 0.1 if node.area > 0 else 0.1
                        angle = random.uniform(0, 2 * math.pi)
                        node.x = px + radius * math.cos(angle)
                        node.y = py + radius * math.sin(angle)
                        node.x = max(self.circuit.core_x, min(self.circuit.core_x + self.circuit.core_width, node.x))
                        node.y = max(self.circuit.core_y, min(self.circuit.core_y + self.circuit.core_height, node.y))
                    for child_node in node.children:
                        stack.append((child_node, node.x, node.y))

    def _build_temp_circuit(self, nodes):
        temp = Circuit()
        temp.set_size(self.circuit.width, self.circuit.height)
        temp.set_core(self.circuit.core_x, self.circuit.core_y,
                      self.circuit.core_width, self.circuit.core_height)
        temp.target_density = self.circuit.target_density

        # 创建虚拟 Cell，使用 str(node.id) 作为名称
        for node in nodes:
            size = math.sqrt(node.area)
            cell = Cell(str(node.id), size, size, terminal=False)   # 修改点
            cell.x = node.x
            cell.y = node.y
            temp.add_cell(cell)

        # 建立原始单元到节点字符串名的映射
        cell_to_node = {}
        for node in nodes:
            for cell in node.cells:
                cell_to_node[cell.name] = str(node.id)              # 修改点

        net_clusters = {}
        for net in self.circuit.nets.values():
            involved = set()
            for cell, _, _ in net.pins:
                if cell.name in cell_to_node:
                    involved.add(cell_to_node[cell.name])
            if len(involved) > 1:
                net_clusters[net.name] = involved

        for netname, node_set in net_clusters.items():
            temp_net = Net(f"temp_{netname}")
            for nodename in node_set:
                cell = temp.cells[nodename]                         # 键是字符串
                temp_net.add_pin(cell, 0.0, 0.0)
            temp.add_net(temp_net)

        temp.total_cell_area = sum(c.area for c in temp.movable_cells)
        return temp