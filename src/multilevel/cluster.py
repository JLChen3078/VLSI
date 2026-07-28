# multilevel/cluster.py
import math
import heapq
from collections import defaultdict

class ClusterNode:
    __slots__ = ('id', 'cells', 'area', 'x', 'y', 'children')
    def __init__(self, id, cells=None, area=0.0):
        self.id = id
        self.cells = cells if cells is not None else []
        self.area = area if area > 0 else sum(c.area for c in self.cells)
        self.x = 0.0
        self.y = 0.0
        self.children = []

    def __repr__(self):
        return f"ClusterNode(id={self.id}, area={self.area:.2f}, #cells={len(self.cells)})"


def create_leaf_nodes(circuit):
    nodes = []
    for idx, cell in enumerate(circuit.movable_cells):
        node = ClusterNode(idx, cells=[cell], area=cell.area)
        node.x = cell.x
        node.y = cell.y
        nodes.append(node)
    return nodes


def perform_clustering(nodes, circuit, target_num_clusters):
    if len(nodes) <= target_num_clusters:
        return nodes

    cell_to_node = {}
    for node in nodes:
        for cell in node.cells:
            cell_to_node[cell.name] = node.id

    cell_to_nets = defaultdict(list)
    for net in circuit.nets.values():
        for cell, _, _ in net.pins:
            cell_to_nets[cell.name].append(net)

    active = {node.id for node in nodes}
    node_map = {node.id: node for node in nodes}

    E = defaultdict(int)
    D = defaultdict(int)
    net_contrib = {}

    for net in circuit.nets.values():
        involved = set()
        for cell, _, _ in net.pins:
            nid = cell_to_node.get(cell.name)
            if nid is not None:
                involved.add(nid)
        if len(involved) <= 1:
            continue
        net_contrib[net.name] = involved
        for nid in involved:
            E[nid] += 1
        sorted_ids = sorted(involved)
        for i in range(len(sorted_ids)):
            for j in range(i+1, len(sorted_ids)):
                D[(sorted_ids[i], sorted_ids[j])] += 1

    def clustering_score(a, b):
        if a == b:
            return -float('inf')
        a_obj = node_map.get(a)
        b_obj = node_map.get(b)
        if a_obj is None or b_obj is None:
            return -float('inf')
        A_a = 1.0 / a_obj.area if a_obj.area > 0 else 0.0
        A_b = 1.0 / b_obj.area if b_obj.area > 0 else 0.0
        if A_a == 0.0 or A_b == 0.0:
            return -float('inf')
        key = (a, b) if a < b else (b, a)
        D_ab = D.get(key, 0)
        if D_ab == 0:
            return -float('inf')
        E_a = E.get(a, 0)
        E_b = E.get(b, 0)
        denom_a = E_a - D_ab
        denom_b = E_b - D_ab
        score = 0.0
        if denom_a > 0:
            score += A_a * D_ab / denom_a
        elif denom_a == 0:
            score = float('inf')
        if denom_b > 0:
            score += A_b * D_ab / denom_b
        elif denom_b == 0:
            score = float('inf')
        return score

    # 初始化堆：推入所有 D>0 的节点对
    heap = []
    for (a, b), d in D.items():
        if d > 0 and a in active and b in active:
            score = clustering_score(a, b)
            if score > -float('inf'):
                heapq.heappush(heap, (-score, a, b))

    next_id = max(active) + 1
    import time
    start_time = time.time()

    while len(active) > target_num_clusters:
        # 若堆为空，强制合并两个面积最小的节点
        if not heap:
            # 从 active 中选取面积最小的两个节点
            sorted_active = sorted(active, key=lambda x: node_map[x].area)
            a, b = sorted_active[0], sorted_active[1] if len(sorted_active) > 1 else sorted_active[0]
            # 直接合并（即使 D=0）
        else:
            # 弹出并验证分数
            neg_score, a, b = heapq.heappop(heap)
            if a not in active or b not in active:
                continue
            # 重新计算当前分数，若不一致则重新推入
            current_score = clustering_score(a, b)
            if abs(-neg_score - current_score) > 1e-9:
                if current_score > -float('inf'):
                    heapq.heappush(heap, (-current_score, a, b))
                continue

        # ----- 合并 a 和 b -----
        new_id = next_id
        next_id += 1
        node_a = node_map[a]
        node_b = node_map[b]
        new_cells = node_a.cells + node_b.cells
        new_area = node_a.area + node_b.area
        new_node = ClusterNode(new_id, new_cells, new_area)
        new_node.children = [node_a, node_b]
        new_node.x = (node_a.x * node_a.area + node_b.x * node_b.area) / new_area
        new_node.y = (node_a.y * node_a.area + node_b.y * node_b.area) / new_area

        # 受影响的网
        affected_nets = set()
        for cell in node_a.cells:
            affected_nets.update(cell_to_nets[cell.name])
        for cell in node_b.cells:
            affected_nets.update(cell_to_nets[cell.name])

        # ---------- 增量更新 E 和 D ----------
        for net in affected_nets:
            old_involved = net_contrib.get(net.name)
            if old_involved is None or len(old_involved) <= 1:
                continue

            old_set = set(old_involved)   # 旧集合副本
            # 更新集合
            old_involved.discard(a)
            old_involved.discard(b)
            old_involved.add(new_id)
            involved = old_involved

            # 减去旧贡献
            if len(old_set) > 1:
                for nid in old_set:
                    E[nid] -= 1
                    if E[nid] == 0:
                        del E[nid]
                sorted_old = sorted(old_set)
                for i in range(len(sorted_old)):
                    for j in range(i+1, len(sorted_old)):
                        key = (sorted_old[i], sorted_old[j])
                        D[key] -= 1
                        if D[key] == 0:
                            del D[key]

            # 加上新贡献
            if len(involved) > 1:
                for nid in involved:
                    E[nid] += 1
                sorted_new = sorted(involved)
                for i in range(len(sorted_new)):
                    for j in range(i+1, len(sorted_new)):
                        key = (sorted_new[i], sorted_new[j])
                        D[key] += 1
                        # 若键包含新节点，推入堆
                        if sorted_new[i] == new_id or sorted_new[j] == new_id:
                            score = clustering_score(sorted_new[i], sorted_new[j])
                            if score > -float('inf'):
                                heapq.heappush(heap, (-score, sorted_new[i], sorted_new[j]))

        # 移除旧节点
        active.remove(a)
        active.remove(b)
        del node_map[a]
        del node_map[b]
        active.add(new_id)
        node_map[new_id] = new_node

        # 更新 cell_to_node
        for cell in new_cells:
            cell_to_node[cell.name] = new_id

        if len(active) % 5000 == 0:
            elapsed = time.time() - start_time
            print(f"  Clustering... remaining {len(active)} nodes, elapsed {elapsed:.1f}s")

    result = [node_map[nid] for nid in sorted(active)]
    return result