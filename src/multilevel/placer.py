import math
import random
from optimizer.solver import optimize
from multilevel.cluster import perform_clustering, create_leaf_nodes, ClusterNode

class MultilevelPlacer:
    def __init__(self, circuit, initial_bins=150, target_density=0.8,
                 initial_step=0.2, max_iter_outer=20, max_iter_inner=1000):
        self.circuit = circuit
        self.initial_bins = initial_bins
        self.target_density = target_density
        self.initial_step = initial_step
        self.max_iter_outer = max_iter_outer
        self.max_iter_inner = max_iter_inner
        self.levels = []  # 存储每层的节点列表（从粗到细）

    def place(self):
        self._cluster()
        self._decluster()
        return self.circuit

    def _cluster(self):
        num_movable = len(self.circuit.movable_cells)
        current = self.initial_bins  # bin网格一维大小，bin总数 = current^2
        target_clusters = current * current  # 论文：聚类目标簇数 = current^2

        nodes = create_leaf_nodes(self.circuit)
        self.levels = [nodes]  # levels[0] 是最细层（原始单元）

        if num_movable <= target_clusters:
            print(f"No clustering performed ({num_movable} cells <= target {target_clusters}).")
            return

        # 逐层聚类，每层簇数约减少5倍，直到簇数 <= target_clusters
        level = 1
        while len(nodes) > target_clusters:
            next_target = max(len(nodes) // 5, target_clusters)
            nodes = perform_clustering(nodes, self.circuit, next_target)
            self.levels.append(nodes)
            level += 1
            print(f"  Level {level}: {len(nodes)} clusters (target was {next_target})")

        # 反转：levels[0] 为最粗层，levels[-1] 为最细层
        self.levels = list(reversed(self.levels))
        print(f"Clustering done. Levels: {len(self.levels)} (coarsest: {len(self.levels[0])}, finest: {len(self.levels[-1])})")

    def _decluster(self):
        if not self.levels:
            return

        # 从最粗层开始
        coarse_nodes = self.levels[0]

        # 最粗层用随机初始化（论文建议用无约束二次规划，这里先用随机）
        if len(self.levels) > 1:
            self._initialize_clusters(coarse_nodes)

        for level_idx, nodes in enumerate(self.levels):
            is_finest = (level_idx == len(self.levels) - 1)
            print(f"\n--- Declustering level {level_idx}, clusters = {len(nodes)}, finest={is_finest} ---")

            # bin网格：最粗层用initial_bins，每层约翻倍
            bin_scale = 2 ** level_idx
            num_bins = self.initial_bins * bin_scale
            max_bins = int(math.sqrt(len(self.circuit.movable_cells)))
            num_bins = min(num_bins, max_bins)
            num_bins = max(num_bins, 10)

            temp_circuit = self._build_temp_circuit(nodes)
            optimize(temp_circuit, temp_circuit.width, temp_circuit.height,
                     num_bins_x=num_bins, num_bins_y=num_bins,
                     initial_step=self.initial_step,
                     max_iter_outer=self.max_iter_outer,
                     max_iter_inner=self.max_iter_inner,
                     target_density=self.target_density)

            # 回写位置
            for node in nodes:
                cell = temp_circuit.cells[node.name]
                node.x = cell.x
                node.y = cell.y

            # 最细层：把位置写回原始cell
            if is_finest:
                for node in nodes:
                    if len(node.cells) == 1:
                        cell = node.cells[0]
                        cell.x = node.x
                        cell.y = node.y
            else:
                # 非最细层：解聚展开，子簇继承父簇位置
                self._expand_clusters(nodes, self.levels[level_idx + 1])

    def _initialize_clusters(self, nodes):
        """随机初始化（可后续替换为二次规划）"""
        width = self.circuit.width
        height = self.circuit.height
        for node in nodes:
            size = math.sqrt(node.area)
            x = random.uniform(size/2, width - size/2)
            y = random.uniform(size/2, height - size/2)
            node.x = x
            node.y = y

    def _build_temp_circuit(self, nodes):
        from data.circuit import Circuit
        from data.cell import Cell
        from data.net import Net

        temp = Circuit()
        temp.set_size(self.circuit.width, self.circuit.height)

        for node in nodes:
            size = math.sqrt(node.area)
            cell = Cell(node.name, size, size, terminal=False)
            cell.x = node.x
            cell.y = node.y
            temp.add_cell(cell)

        cell_to_node = {}
        for node in nodes:
            for cell in node.cells:
                cell_to_node[cell.name] = node.name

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
                cell = temp.cells[nodename]
                temp_net.add_pin(cell, 0.0, 0.0)
            temp.add_net(temp_net)

        temp.total_cell_area = sum(c.area for c in temp.movable_cells)
        return temp

    def _expand_clusters(self, parent_nodes, child_nodes):
        pos_map = {node.name: (node.x, node.y) for node in parent_nodes}

        def set_pos_recursive(node):
            if node.name in pos_map:
                node.x, node.y = pos_map[node.name]
            for child in node.children:
                child.x = node.x
                child.y = node.y
                set_pos_recursive(child)

        for child in child_nodes:
            set_pos_recursive(child)