# config.py
import os

BENCHMARK_NAME = "adaptec1"          # 切换数据集时仅改此行
BENCHMARK_ROOT = "benchmark"
BENCHMARK_PATH = f"{BENCHMARK_ROOT}/{BENCHMARK_NAME}"
NODES_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.nodes"
NETS_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.nets"
SCL_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.scl"
PL_FILE = f"{BENCHMARK_PATH}/{BENCHMARK_NAME}.pl"
RANDOM_SEED = 42
BIN_SIZE = 64
STEP_SIZE = 0.2

# ------ 新增：结果与日志路径（自动创建目录） ------
RESULT_DIR = "result"
LOG_DIR = "log"
os.makedirs(RESULT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

def get_result_file(ext):
    """返回 result/{benchmark}.{ext}"""
    return os.path.join(RESULT_DIR, f"{BENCHMARK_NAME}.{ext}")

def get_log_file():
    """返回 log/{benchmark}.log"""
    return os.path.join(LOG_DIR, f"{BENCHMARK_NAME}.log")