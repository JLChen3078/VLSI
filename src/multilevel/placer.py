# placer.py
import math
import random
from optimizer.solver import optimize
from multilevel.cluster import perform_clustering, create_leaf_nodes, ClusterNode
from config import INITIAL_BINS, TARGET_DENSITY, INITIAL_STEP, MAX_OUTER_ITER, MAX_INNER_ITER, CLUSTER_RATIO
from placement.initializer import quadratic_initialize_nodes  # 论文要求的QP初始化

class MultilevelPlacer:
    def __init__(self, circuit, initial_bins=INITIAL_BINS, target_density=TARGET_DENSITY,
                 initial_step=INITIAL_STEP, max_iter_outer=MAX_OUTER_ITER, max_iter_inner=MAX_INNER_ITER):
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
        current = self.initial_bins
        target_clusters = current * current
        nodes = create_leaf_nodes(self.circuit)
        self.levels = [nodes]  # 最细层

        if num_movable <= target_clusters:
            print(f"No clustering performed ({num_movable} cells <= target {target_clusters}).")
            return

        level = 1
        while len(nodes) > target_clusters:
            next_target = max(len(nodes) // CLUSTER_RATIO, target_clusters)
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

        # 最粗层节点
        coarse_nodes = self.levels[0]
        # 使用无约束二次规划初始化（论文要求）
        quadratic_initialize_nodes(coarse_nodes, self.circuit)

        for level_idx, nodes in enumerate(self.levels):
            is_finest = (level_idx == len(self.levels) - 1)
            print(f"\n--- Declustering level {level_idx}, clusters = {len(nodes)}, finest={is_finest} ---")

            # 动态网格细化：每层翻倍，但不超过 sqrt(cells)
            bin_scale = 2 ** level_idx
            num_bins = self.initial_bins * bin_scale
            max_bins = int(math.sqrt(len(self.circuit.movable_cells)))
            num_bins = min(num_bins, max_bins)
            num_bins = max(num_bins, 10)

            # 构建临时电路并调用优化
            temp_circuit = self._build_temp_circuit(nodes)
            optimize(temp_circuit, temp_circuit.width, temp_circuit.height,
                     num_bins_x=num_bins, num_bins_y=num_bins,
                     initial_step=self.initial_step,
                     max_iter_outer=self.max_iter_outer,
                     max_iter_inner=self.max_iter_inner,
                     target_density=self.target_density)

            # 回写位置到当前层节点
            for node in nodes:
                cell = temp_circuit.cells[node.name]
                node.x = cell.x
                node.y = cell.y

            # 若为最细层，将位置写回原始cell
            if is_finest:
                for node in nodes:
                    if len(node.cells) == 1:
                        cell = node.cells[0]
                        cell.x = node.x
                        cell.y = node.y
            else:
                # 非最细层：展开子节点，并加入扰动（避免重叠）
                self._expand_clusters(nodes, self.levels[level_idx + 1])

    def _expand_clusters(self, parent_nodes, child_nodes):
        """
        解聚：子节点继承父节点位置，并加入小的随机扰动，避免完全重叠。
        论文中继承位置是必须的，但扰动是实际工程技巧。
        """
        pos_map = {node.name: (node.x, node.y) for node in parent_nodes}

        def spread_child(child, cx, cy):
            # 扰动半径与子节点面积平方根成正比，系数0.1可调
            radius = math.sqrt(child.area / math.pi) * 0.1 if child.area > 0 else 0.1
            angle = random.uniform(0, 2 * math.pi)
            child.x = cx + radius * math.cos(angle)
            child.y = cy + radius * math.sin(angle)
            # 递归处理孙节点
            for grandchild in child.children:
                spread_child(grandchild, child.x, child.y)

        for child in child_nodes:
            if child.name in pos_map:
                cx, cy = pos_map[child.name]
                spread_child(child, cx, cy)
            else:
                # 如果子节点本身就是父节点之一（通常不会），则跳过
                pass

    def _build_temp_circuit(self, nodes):
        from data.circuit import Circuit
        from data.cell import Cell
        from data.net import Net

        temp = Circuit()
        temp.set_size(self.circuit.width, self.circuit.height)

        for node in nodes:
            # 使用面积平方根作为边长（假设正方形，仅为临时模型）
            size = math.sqrt(node.area)
            cell = Cell(node.name, size, size, terminal=False)
            cell.x = node.x
            cell.y = node.y
            temp.add_cell(cell)

        # 建立单元到簇名的映射
        cell_to_node = {}
        for node in nodes:
            for cell in node.cells:
                cell_to_node[cell.name] = node.name

        # 为临时电路创建网（只保留连接不同簇的网）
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