import os
from PIL import Image

expected_dpi = 100 # Default for matplotlib save if not specified
figures = [
    "results/figures/latency_stability.png",
    "results/figures/latency_percentiles_grid.png",
    "results/figures/mpmc_total_throughput.png",
    "results/figures/mpmc_scaling_efficiency.png",
    "results/figures/latency_vs_load.png"
]

def verify():
    for fig in figures:
        if not os.path.exists(fig):
            print(f"FAILED: {fig} does not exist")
            continue
        
        with Image.open(fig) as img:
            width, height = img.size
            dpi = img.info.get('dpi', (100, 100))[0]
            print(f"VERIFIED: {fig} | Size: {width}x{height} | DPI: {dpi}")
            
            # Assert file is not empty
            assert os.path.getsize(fig) > 0, f"{fig} is empty"
            # Assert dimensions are reasonable (not tiny or zero)
            assert width > 0 and height > 0, f"{fig} has zero dimensions"

if __name__ == "__main__":
    verify()
