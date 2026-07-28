# config.py
"""
Configuration for Nonsmooth Optimization Method for VLSI Global Placement
Based on paper: "Nonsmooth Optimization Method for VLSI Global Placement"
"""

import os
import random

# ===============================
# Multilevel Parameters
# ===============================

INITIAL_BINS = 150          # 初始网格一维数量（bin个数 = INITIAL_BINS^2）
BIN_GROWTH_FACTOR = 2       # bin一维数量每层解聚翻倍（Fig3 line14: current = min{current*2, sqrt(|V|)}）
CLUSTER_RATIO = 5           # 每层聚类减少倍数（论文建议减少5倍）

# ===============================
# Optimization Parameters
# ===============================

MAX_OUTER_ITER = 20         # 外层最大迭代次数（λ更新轮数上限，防止死循环）
MAX_INNER_ITER = 500        ## 内层最大迭代次数（实际受 nmax 限制）内层最大迭代次数（论文未指定，500通常足够）
INITIAL_STEP = 0.2          # 初始步长控制因子 s0
STEP_DECAY = 2.0 / 3.0      # 步长衰减因子
STEP_DECAY_PERIOD = 100     # 每多少次迭代衰减一次s（论文式：j = int(k/100)）
STEP_MIN = 0.06             # 最小步长控制因子

# ===============================
# Lambda Update Parameters (论文式：line15-21)
# ===============================

LAMBDA_GROWTH_SLOW = 1.6    # δ1 (OFR < 4%)
LAMBDA_GROWTH_MED = 1.9     # δ2 (OFR >= 4% 且 OFR_m < 0.5*OFR_{m-1})
LAMBDA_GROWTH_FAST = 2.2    # δ3 (otherwise)
OFR_LOW_THRESHOLD = 0.04    # 4%
OFR_DECAY_RATIO = 0.5       # OFR_m < 0.5 * OFR_{m-1} 的判据系数

# ===============================
# Wirelength Model Parameters (式8)
# ===============================

INNER_CELL_WEIGHT = 0.0     # 内部cell的权重 ω=0（式8: inner cells -> 0）

# ===============================
# Stopping Criteria
# ===============================

NMAX_FACTOR = 0.001         # n_max = min(int(0.001*n), 100)  —— 严格对齐论文，不加1


def get_nmax(n):
    """论文式：n_max = min{0.001*n, 100}"""
    return min(int(NMAX_FACTOR * n), 100)


def get_step_factor(k):
    """论文式：s_{j+1} = max{(2/3)*s_j, 0.06}, j = int(k/100)"""
    j = int(k / STEP_DECAY_PERIOD)
    s = INITIAL_STEP * (STEP_DECAY ** j)
    return max(s, STEP_MIN)


# ===============================
# Benchmark Registry & Per-benchmark Target Density
# ===============================
# 注意：以下 target density 数值需你对照 ISPD2005/2006 contest 官方文档核对，
# 这里给出的仅为占位/待确认值，不要直接当作最终实验依据。

BENCHMARK_ROOT = "benchmark"

# 支持批量运行的 benchmark 列表（可在此增删）
BENCHMARK_LIST = [
    "adaptec1",
    "adaptec2",
    "adaptec3",
    "adaptec4",
    "bigblue1",
    "bigblue2",
    "bigblue3",
    "bigblue4",
]

# 每个 benchmark 对应的目标密度（需核对官方contest文档后修正）
TARGET_DENSITY_MAP = {
    "adaptec1": 1.0,
    "adaptec2": 1.0,
    "adaptec3": 1.0,
    "adaptec4": 1.0,
    "bigblue1": 1.0,
    "bigblue2": 1.0,
    "bigblue3": 1.0,   # TODO: 核对ISPD contest官方给定值
    "bigblue4": 1.0,   # TODO: 核对ISPD contest官方给定值
}

RANDOM_SEED = 42

RESULT_DIR = "result"
LOG_DIR = "log"


class BenchmarkConfig:
    """
    单个benchmark的运行配置，供main.py / run_all.py 使用。
    使用类而非模块级全局变量，避免批量运行多个benchmark时相互污染。
    """

    def __init__(self, name):
        if name not in BENCHMARK_LIST:
            raise ValueError(
                f"Unknown benchmark '{name}'. "
                f"Add it to BENCHMARK_LIST and TARGET_DENSITY_MAP in config.py first."
            )

        self.name = name
        self.path = os.path.join(BENCHMARK_ROOT, name)

        self.nodes_file = os.path.join(self.path, f"{name}.nodes")
        self.nets_file = os.path.join(self.path, f"{name}.nets")
        self.scl_file = os.path.join(self.path, f"{name}.scl")
        self.pl_file = os.path.join(self.path, f"{name}.pl")
        self.wts_file = os.path.join(self.path, f"{name}.wts")
        self.aux_file = os.path.join(self.path, f"{name}.aux")

        self.target_density = TARGET_DENSITY_MAP.get(name, 0.8)

        os.makedirs(RESULT_DIR, exist_ok=True)
        os.makedirs(LOG_DIR, exist_ok=True)

    def get_result_file(self, ext):
        return os.path.join(RESULT_DIR, f"{self.name}.{ext}")

    def get_log_file(self):
        return os.path.join(LOG_DIR, f"{self.name}.log")

    def check_files_exist(self):
        """校验该benchmark的必需文件是否存在，批量跑之前先做一次检查"""
        required = [self.nodes_file, self.nets_file, self.scl_file, self.pl_file]
        missing = [f for f in required if not os.path.isfile(f)]
        return missing

    def __repr__(self):
        return f"BenchmarkConfig(name={self.name}, target_density={self.target_density})"


def get_benchmark_config(name):
    """获取单个benchmark配置（供main.py单跑使用）"""
    return BenchmarkConfig(name)


def get_all_benchmark_configs(names=None):
    """
    获取一组benchmark配置，供批量运行脚本(run_all.py)使用。
    names=None 时默认使用 BENCHMARK_LIST 全部benchmark。
    """
    names = names if names is not None else BENCHMARK_LIST
    return [BenchmarkConfig(n) for n in names]


def set_global_seed(seed=None):
    """统一设置随机种子，需在main.py入口处调用一次"""
    seed = seed if seed is not None else RANDOM_SEED
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass


# 兼容原有单benchmark写法（默认取列表第一个），main.py建议改用BenchmarkConfig显式传入
BENCHMARK_NAME = BENCHMARK_LIST[0]