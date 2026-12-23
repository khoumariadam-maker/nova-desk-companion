"""Build the portable tests and export an SVG of real C++ framebuffer bytes."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
Path(".pio").mkdir(exist_ok=True)
subprocess.run([sys.executable, "generate.py"], check=True)
tools = Path("D:/msys64/ucrt64/bin")
if not shutil.which("g++") and (tools / "g++.exe").exists():
    os.environ["PATH"] = str(tools) + os.pathsep + os.environ["PATH"]
compiler = os.getenv("CXX", "g++")
binary = ".pio/host.exe" if os.name == "nt" else ".pio/host"
subprocess.run([compiler, "--version"], check=True)
subprocess.run([compiler, "-std=c++11", "-O2", "-Wall", "-Wextra", "-Werror",
                "-Iinclude", "test/host.cpp", "-o", binary], check=True)
subprocess.run([str(Path(binary).resolve())], check=True)
frames = Path(".pio/frames.bin").read_bytes()
moods = json.loads(Path("behavior.json").read_text())["emotions"]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="500" viewBox="0 0 720 250">',
       '<rect width="720" height="250" fill="#19202a"/>',
       '<text x="10" y="22" font-family="monospace" fill="#e0e7f0" font-size="11">NOVA / C++ FRAMEBUFFER TEST    128 × 64     t = 1000 ms</text>']
for i, mood in enumerate(moods):
    x, y = 8 + 144*(i % 5), 36 + 104*(i // 5)
    pixels = []
    for row in range(64):
        for col in range(128):
            if frames[i*1024 + (row//8)*128 + col] & (1 << (row % 8)):
                pixels.append(f"M{col} {row}h1v1h-1z")
    svg.extend([f'<g transform="translate({x} {y})">',
                '<rect width="128" height="64" fill="#030508"/>',
                f'<path d="{"".join(pixels)}" fill="#fff"/>',
                f'<text x="64" y="82" fill="#ddd" font-family="monospace" font-size="10" text-anchor="middle">{mood}</text></g>'])
Path("test/frames.svg").write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
print("Wrote test/frames.svg from host framebuffer output")
