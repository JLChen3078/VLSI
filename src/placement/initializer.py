# placement/initializer.py
import numpy as np
from scipy.sparse import lil_matrix, csr_matrix
from scipy.sparse.linalg import spsolve

def quadratic_initialize_nodes(nodes, circuit, eps=1e-4):
    """
    使用无约束二次规划初始化粗层节点位置，采用稀疏矩阵加速。
    nodes: list of ClusterNode
    """
    terminals = circuit.terminals
    node_list = nodes
    n_nodes = len(node_list)
    
    # 使用 node.id 作为键
    node_index = {node.id: i for i, node in enumerate(node_list)}
    # 建立 cell.name -> node.id 映射
    cell_to_node = {}
    for node in node_list:
        for cell in node.cells:
            cell_to_node[cell.name] = node.id

    term_index = {cell.name: i for i, cell in enumerate(terminals)}
    center_x = circuit.core_x + circuit.core_width / 2.0
    center_y = circuit.core_y + circuit.core_height / 2.0

    L = lil_matrix((n_nodes, n_nodes), dtype=np.float64)
    b_x = np.zeros(n_nodes, dtype=np.float64)
    b_y = np.zeros(n_nodes, dtype=np.float64)

    for net in circuit.nets.values():
        node_indices = []
        term_coords_x = []
        term_coords_y = []
        for cell, _, _ in net.pins:
            node_id = cell_to_node.get(cell.name)
            if node_id is not None:
                node_indices.append(node_index[node_id])
            elif cell.name in term_index:
                term = terminals[term_index[cell.name]]
                term_coords_x.append(term.x)
                term_coords_y.append(term.y)
        p = len(node_indices)
        q = len(term_coords_x)
        total = p + q
        if total <= 1:
            continue

        for idx in node_indices:
            L[idx, idx] += (total - 1)
            for jdx in node_indices:
                if idx != jdx:
                    L[idx, jdx] -= 1
            for tx in term_coords_x:
                b_x[idx] += tx
            for ty in term_coords_y:
                b_y[idx] += ty

    # 正则项
    for i in range(n_nodes):
        L[i, i] += eps
        b_x[i] += eps * center_x
        b_y[i] += eps * center_y

    L_csr = L.tocsr()
    try:
        x_sol = spsolve(L_csr, b_x)
        y_sol = spsolve(L_csr, b_y)
    except Exception:
        L_dense = L.toarray()
        x_sol = np.linalg.lstsq(L_dense, b_x, rcond=None)[0]
        y_sol = np.linalg.lstsq(L_dense, b_y, rcond=None)[0]

    for i, node in enumerate(node_list):
        node.x = np.clip(x_sol[i], circuit.core_x, circuit.core_x + circuit.core_width)
        node.y = np.clip(y_sol[i], circuit.core_y, circuit.core_y + circuit.core_height)