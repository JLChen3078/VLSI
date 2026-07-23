import json
import time
import socket
from datetime import datetime, timezone

def save_metadata(circuit, history, start_time, iterations, filename="result/metadata.json"):
    """
    输出运行元数据 JSON，符合评估器 gp-run-metadata/v1 规范
    """
    elapsed = time.time() - start_time
    metadata = {
        "schema_version": "gp-run-metadata/v1",
        "method": "NonsmoothOptimization",
        "version": "v1.0",
        "command": ["python", "src/main.py"],
        "runtime_seconds": elapsed,
        "iterations": len(history) if history else iterations,
        "threads": 1,
        "compute_mode": "cpu",
        "returncode": 0,
        "peak_rss_bytes": None,
        "host": socket.gethostname(),
        "started_at": datetime.fromtimestamp(start_time, tz=timezone.utc).isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "extra": {
            "final_hpwl": history[-1] if history else None,
            "total_cell_area": circuit.total_cell_area,
            "core_width": circuit.width,
            "core_height": circuit.height,
        }
    }
    with open(filename, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"Metadata saved to {filename}")