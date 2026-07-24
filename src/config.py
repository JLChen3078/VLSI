# config.py
"""
Configuration for Nonsmooth Optimization Method for VLSI Global Placement
Based on paper: "Nonsmooth Optimization Method for VLSI Global Placement"
"""

# ===============================
# Multilevel Parameters
# ===============================

INITIAL_BINS = 150          # 初始网格一维数量（bin个数 = INITIAL_BINS^2）
TARGET_DENSITY = 0.8        # 目标密度
CLUSTER_RATIO = 5           # 每层聚类减少倍数（论文建议减少5倍）

# ===============================
# Optimization Parameters
# ===============================

MAX_OUTER_ITER = 20         # 外层最大迭代次数
MAX_INNER_ITER = 1000       # 内层最大迭代次数（实际受 nmax 限制）
INITIAL_STEP = 0.2          # 初始步长控制因子 s0
STEP_DECAY = 2.0/3.0        # 步长衰减因子（每100次迭代）
STEP_MIN = 0.06             # 最小步长控制因子

# ===============================
# Lambda Update Parameters (论文公式)
# ===============================

LAMBDA_GROWTH_SLOW = 1.6    # δ1 (OFR < 4%)
LAMBDA_GROWTH_MED = 1.9     # δ2 (OFR reduced by half)
LAMBDA_GROWTH_FAST = 2.2    # δ3 (otherwise)

# ===============================
# Stopping Criteria
# ===============================

NMAX_FACTOR = 0.001         # 用于计算 nmax = min(100, int(0.001*n)+1)

# ===============================
# Benchmark & Paths (保留原样)
# ===============================

BENCHMARK_NAME = "adaptec1"
BENCHMARK_ROOT = "benchmark"
BENCHMARK_PATH = f"{BENCHMARK_ROOT}/{BENCHMARK_NAME}"
NODES_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.nodes"
NETS_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.nets"
SCL_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.scl"
PL_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.pl"
RANDOM_SEED = 42

RESULT_DIR = "result"
LOG_DIR = "log"
import os
os.makedirs(RESULT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

def get_result_file(ext):
    return os.path.join(RESULT_DIR, f"{BENCHMARK_NAME}.{ext}")

def get_log_file():
    return os.path.join(LOG_DIR, f"{BENCHMARK_NAME}.log")