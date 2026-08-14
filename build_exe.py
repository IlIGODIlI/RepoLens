import os
import sys
import subprocess
from pathlib import Path


def build_executable():
    print("Building RepoLens.exe via PyInstaller...")
    root_dir = Path(__file__).parent.resolve()
    entry_point = root_dir / "repolens" / "app.py"

    pyinstaller_cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name=RepoLens",
        "--onedir",
        "--windowed",
        "--noconfirm",
        "--clean",
        f"--add-data={root_dir / 'repolens'};repolens",
        str(entry_point),
    ]

    print(f"Executing: {' '.join(pyinstaller_cmd)}")
    res = subprocess.run(pyinstaller_cmd, cwd=root_dir)

    if res.returncode == 0:
        exe_path = root_dir / "dist" / "RepoLens" / "RepoLens.exe"
        print(f"[SUCCESS] Executable generated at:\n{exe_path}")
    else:
        print("[ERROR] PyInstaller build failed.")
        sys.exit(1)


if __name__ == "__main__":
    build_executable()
