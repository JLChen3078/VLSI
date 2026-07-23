import math
import heapq
from collections import defaultdict

class ClusterNode:
    """
    代表一个节点，可以是原始单元或合并后的簇。
    保存其包含的原始单元列表、面积、坐标以及子节点（用于解聚）。
    """
    def __init__(self, name, cells=None, area=0.0):
        self.name = name
        self.cells = cells if cells is not None else []  # 原始单元对象列表
        self.area = area if area > 0 else sum(c.area for c in self.cells)
        self.x = 0.0
        self.y = 0.0
        self.children = []  # 如果该节点是合并产生的，存储两个子节点（ClusterNode 对象）

    def __repr__(self):
        return f"ClusterNode({self.name}, area={self.area}, #cells={len(self.cells)})"


def perform_clustering(nodes, circuit, target_num_clusters):
    """
    基于修改的最佳选择聚类算法，增量更新 E 和 D。
    时间复杂度 O(合并次数 × 相关网数 × 平均引脚²)
    """
    # 统一转为字典 {name: ClusterNode}
    if isinstance(nodes, dict):
        node_dict = nodes
    else:
        node_dict = {node.name: node for node in nodes}

    if len(node_dict) <= target_num_clusters:
        return list(node_dict.values())

    # ---------- 预处理 ----------
    # 1. 建立单元名到其所在网对象列表的映射
    cell_to_nets = defaultdict(list)
    for net in circuit.nets.values():
        for cell, _, _ in net.pins:
            cell_to_nets[cell.name].append(net)

    # 2. 辅助：获取网涉及的当前节点名集合（去重）
    def get_net_nodes(net, cell_to_node):
        nodes_set = set()
        for cell, _, _ in net.pins:
            if cell.name in cell_to_node:
                nodes_set.add(cell_to_node[cell.name])
        return nodes_set

    # 3. 初始化映射：单元 -> 节点名
    def build_cell_to_node(nodes_dict):
        mapping = {}
        for name, node in nodes_dict.items():
            for cell in node.cells:
                mapping[cell.name] = name
        return mapping

    cell_to_node = build_cell_to_node(node_dict)

    # 4. 初始化 E 和 D
    E = {name: 0 for name in node_dict}      # 外部度
    D = defaultdict(int)                     # (name1, name2) -> 连接度

    # 同时记录每个网当前涉及的节点集，用于增量更新
    net_contrib = {}  # net_name -> set of node names

    for net in circuit.nets.values():
        involved = get_net_nodes(net, cell_to_node)
        if len(involved) <= 1:
            continue
        net_contrib[net.name] = involved
        for name in involved:
            E[name] += 1
        sorted_names = sorted(involved)
        for i in range(len(sorted_names)):
            for j in range(i+1, len(sorted_names)):
                key = (sorted_names[i], sorted_names[j])
                D[key] += 1

    # ---------- 辅助函数 ----------
    def clustering_score(j, k, E, D, nodes_dict):
        """计算两个节点的聚类分数，公式 (19)"""
        if j == k:
            return -float('inf')
        a_j = nodes_dict[j].area
        a_k = nodes_dict[k].area
        if a_j == 0 or a_k == 0:
            return -float('inf')
        A_j = 1.0 / a_j
        A_k = 1.0 / a_k
        key = (j, k) if j < k else (k, j)
        D_jk = D.get(key, 0)
        if D_jk == 0:
            return -float('inf')
        E_j = E.get(j, 0)
        E_k = E.get(k, 0)
        denom_j = E_j - D_jk
        denom_k = E_k - D_jk
        score = 0.0
        if denom_j > 0:
            score += A_j * D_jk / denom_j
        elif denom_j == 0:
            score += float('inf')
        if denom_k > 0:
            score += A_k * D_jk / denom_k
        elif denom_k == 0:
            score += float('inf')
        return score

    # 初始化堆：只推入 D>0 的簇对
    heap = []
    version = 0
    for (a, b), d in D.items():
        if d > 0:
            score = clustering_score(a, b, E, D, node_dict)
            if score > -float('inf'):
                heapq.heappush(heap, (-score, version, a, b))

    # ---------- 主合并循环 ----------
    while len(node_dict) > target_num_clusters:
        # 弹出当前最大分数
        neg_score, ver, a, b = heapq.heappop(heap)
        if a not in node_dict or b not in node_dict:
            continue
        # 验证分数是否过期（此处跳过验证，因为即使过期，后续合并时也会因为节点不存在而跳过）
        # 但为了准确，我们简单验证：
        current_score = clustering_score(a, b, E, D, node_dict)
        if abs(-neg_score - current_score) > 1e-9:
            heapq.heappush(heap, (-current_score, version+1, a, b))
            version += 1
            continue

        # ---------- 合并 a 和 b ----------
        new_name = f"cluster_{a}_{b}"
        new_cells = node_dict[a].cells + node_dict[b].cells
        new_area = node_dict[a].area + node_dict[b].area
        new_node = ClusterNode(new_name, new_cells, new_area)
        new_node.children = [node_dict[a], node_dict[b]]

        # 收集所有与 a 或 b 相关的网（通过它们的单元）
        affected_nets = set()
        for cell in node_dict[a].cells:
            affected_nets.update(cell_to_nets[cell.name])
        for cell in node_dict[b].cells:
            affected_nets.update(cell_to_nets[cell.name])

        # ---------- 增量更新 E 和 D ----------
        # 1. 减去受影响的网对 E 和 D 的旧贡献
        for net in affected_nets:
            involved = net_contrib.get(net.name)
            if involved is None or len(involved) <= 1:
                continue
            # 减去外部度
            for name in involved:
                E[name] -= 1
            # 减去节点对连接度
            sorted_names = sorted(involved)
            for i in range(len(sorted_names)):
                for j in range(i+1, len(sorted_names)):
                    key = (sorted_names[i], sorted_names[j])
                    D[key] -= 1
                    if D[key] == 0:
                        del D[key]

        # 2. 删除旧节点，加入新节点
        del node_dict[a]
        del node_dict[b]
        node_dict[new_name] = new_node

        # 更新 cell_to_node 映射（只更新 a 和 b 中的单元）
        for cell in new_node.cells:
            cell_to_node[cell.name] = new_name

        # 3. 重新计算受影响的网的新贡献
        for net in affected_nets:
            involved = get_net_nodes(net, cell_to_node)
            if len(involved) <= 1:
                net_contrib[net.name] = set()
                continue
            net_contrib[net.name] = involved
            for name in involved:
                E[name] = E.get(name, 0) + 1
            sorted_names = sorted(involved)
            for i in range(len(sorted_names)):
                for j in range(i+1, len(sorted_names)):
                    key = (sorted_names[i], sorted_names[j])
                    D[key] = D.get(key, 0) + 1

        # ---------- 更新堆 ----------
        # 新节点与其它有连接的节点对推入堆
        for other in node_dict:
            if other == new_name:
                continue
            key = (new_name, other) if new_name < other else (other, new_name)
            if D.get(key, 0) > 0:
                score = clustering_score(new_name, other, E, D, node_dict)
                if score > -float('inf'):
                    heapq.heappush(heap, (-score, version+1, new_name, other))
        # 堆中涉及 a 或 b 的条目会在后续被跳过，因为我们检查节点是否存在
        version += 1

        # 打印进度
        if len(node_dict) % 5000 == 0:
            print(f"  Clustering... current nodes: {len(node_dict)}")

    # 返回聚类后的节点列表
    return list(node_dict.values())


def create_leaf_nodes(circuit):
    """
    从电路的可移动单元创建叶子节点（每个单元作为一个独立节点）。
    返回 list[ClusterNode]
    """
    nodes = []
    for cell in circuit.movable_cells:
        node = ClusterNode(cell.name, cells=[cell], area=cell.area)
        node.x = cell.x
        node.y = cell.y
        nodes.append(node)
    return nodes