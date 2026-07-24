# initializer.py
import numpy as np

def quadratic_initialize_nodes(nodes, circuit, eps=1e-4):
    """
    使用无约束二次规划初始化粗层节点的位置。
    基于所有引脚对的平方距离之和（即星型模型），并加入正则项保证正定。
    终端（固定单元）的位置保持不变，作为固定点。
    
    参数:
        nodes: list of ClusterNode，粗层节点列表
        circuit: Circuit 对象，包含所有网和终端
        eps: 正则项系数，将节点拉向芯片中心
    """
    terminals = circuit.terminals
    node_list = nodes
    n_nodes = len(node_list)
    node_index = {node.name: i for i, node in enumerate(node_list)}
    
    term_index = {cell.name: i for i, cell in enumerate(terminals)}
    
    center_x = circuit.width / 2.0
    center_y = circuit.height / 2.0
    
    # 构建线性系统 L * x = b_x, L * y = b_y
    L = np.zeros((n_nodes, n_nodes))
    b_x = np.zeros(n_nodes)
    b_y = np.zeros(n_nodes)
    
    for net in circuit.nets.values():
        node_indices = []
        term_coords_x = []
        term_coords_y = []
        for cell, _, _ in net.pins:
            if cell.name in node_index:
                node_indices.append(node_index[cell.name])
            elif cell.name in term_index:
                term = terminals[term_index[cell.name]]
                term_coords_x.append(term.x)
                term_coords_y.append(term.y)
            # 忽略其他未识别的单元（不应出现）
        
        p = len(node_indices)   # 该网中可移动节点的数量
        q = len(term_coords_x)  # 该网中终端的数量
        total = p + q
        if total <= 1:
            continue
        
        # 对每个节点变量，贡献系数：
        # 对角线： (total - 1)
        # 非对角线（节点-节点）： -1
        # 节点-终端交叉项： -1 * 终端坐标，作为常数项移到右侧
        for idx in node_indices:
            L[idx, idx] += (total - 1)
            for jdx in node_indices:
                if idx != jdx:
                    L[idx, jdx] -= 1
            for tx in term_coords_x:
                b_x[idx] += tx   # 因为右侧为 Σ 终端坐标 (乘2被合并)
            for ty in term_coords_y:
                b_y[idx] += ty
    
    # 添加正则项：eps * I，并将右侧加上 eps * 中心坐标
    for i in range(n_nodes):
        L[i, i] += eps
        b_x[i] += eps * center_x
        b_y[i] += eps * center_y
    
    # 求解线性系统
    try:
        x_sol = np.linalg.solve(L, b_x)
        y_sol = np.linalg.solve(L, b_y)
    except np.linalg.LinAlgError:
        # 若奇异，使用最小二乘
        x_sol = np.linalg.lstsq(L, b_x, rcond=None)[0]
        y_sol = np.linalg.lstsq(L, b_y, rcond=None)[0]
    
    # 将结果写入节点，并施加边界
    for i, node in enumerate(node_list):
        node.x = max(0.0, min(circuit.width, x_sol[i]))
        node.y = max(0.0, min(circuit.height, y_sol[i]))