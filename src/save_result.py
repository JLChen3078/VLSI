# save_result.py
import csv
import os
import matplotlib.pyplot as plt

def save_history(history, benchmark="default"):
    # 创建 result 目录（已由config创建，但保险）
    os.makedirs("result", exist_ok=True)

    # CSV 文件名含 benchmark
    filename = f"result/{benchmark}_hpwl_history.csv"
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["iteration", "HPWL"])
        for i, h in enumerate(history):
            writer.writerow([i, h])
    print(f"Saved: {filename}")

    # 曲线图
    plt.figure(figsize=(8, 5))
    # 将HPWL除以1e6显示
    plt.plot([h/1e6 for h in history])
    plt.xlabel("Iteration")
    plt.ylabel("HPWL (×10⁶)")
    plt.title(f"HPWL Optimization Curve - {benchmark}")
    plt.grid()
    plt.savefig(f"result/{benchmark}_hpwl_curve.png", dpi=300)
    plt.close()
    print(f"Saved result/{benchmark}_hpwl_curve.png")