import os
from pathlib import Path

ROOT = Path("workloads")

def create_rmq_versions(directory):
    dir_path = ROOT / directory
    for file in dir_path.glob("*.yaml"):
        if "-rmq" in file.name: continue
        content = file.read_text()
        
        # Replace partitionsPerTopic with 1
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith("partitionsPerTopic:"):
                lines[i] = "partitionsPerTopic: 1"
        
        new_content = '\n'.join(lines)
        new_file = dir_path / file.name.replace(".yaml", "-rmq.yaml")
        new_file.write_text(new_content)
        print(f"Created {new_file}")

create_rmq_versions("mpmc")
create_rmq_versions("core-scaling")
