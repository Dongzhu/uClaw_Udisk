#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
U盘龙虾全栈AI超级系统 - 跨平台全量安装器
支持 Windows/macOS/Linux，自动检测架构下载便携运行时
"""
import os
import sys
import platform
import tarfile
import zipfile
import shutil
import subprocess
from pathlib import Path
from urllib.request import urlopen, Request

CLAW_ROOT = Path(os.environ.get("CLAW_ROOT", Path(__file__).resolve().parent.parent.parent))

def get_arch():
    m = platform.machine().lower()
    if m in ("x86_64", "amd64"):
        return "x64"
    elif m in ("arm64", "aarch64"):
        return "arm64"
    elif m in ("riscv64",):
        return "riscv64"
    elif m in ("loongarch64",):
        return "loongarch64"
    return "x64"

def get_os():
    s = platform.system().lower()
    if "windows" in s:
        return "windows"
    elif "darwin" in s:
        return "macos"
    return "linux"

def download(url, dest, desc=""):
    print(f"  下载: {desc or url}")
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(req, timeout=300) as resp:
            total = resp.headers.get("Content-Length")
            total = int(total) if total else 0
            downloaded = 0
            with open(dest, "wb") as f:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total:
                        pct = downloaded * 100 // total
                        print(f"\r  进度: {pct}%", end="", flush=True)
            print()
            return True
    except Exception as e:
        print(f"  下载失败: {e}")
        return False

def extract_tar(path, dest):
    print(f"  解压...")
    with tarfile.open(path, "r:*") as tf:
        tf.extractall(dest)

def extract_zip(path, dest):
    print(f"  解压...")
    with zipfile.ZipFile(path, "r") as zf:
        zf.extractall(dest)

def install_python(runtime_dir, os_name, arch):
    """下载便携python-build-standalone"""
    py_dir = runtime_dir / "python"
    py_exe = py_dir / ("bin/python3" if os_name != "windows" else "python.exe")
    if py_exe.exists():
        print(f"  [OK] Python已安装")
        return True

    print(f"  下载便携Python (cpython-3.12, {os_name}/{arch})...")
    py_dir.mkdir(parents=True, exist_ok=True)

    version = "3.12.7"
    build = "20241002"
    os_map = {
        "windows": "pc-windows-msvc",
        "macos": "apple-darwin" if arch == "arm64" else "apple-darwin",
        "linux": "unknown-linux-gnu"
    }
    ext = "tar.gz" if os_name != "windows" else "tar.gz"
    triple = f"{arch}-{os_map.get(os_name, 'unknown-linux-gnu')}"
    if os_name == "windows":
        triple = "x86_64-pc-windows-msvc"
    url = f"https://github.com/indygreg/python-build-standalone/releases/download/{build}/cpython-{version}+{build}-{triple}-install_only.{ext}"

    tmp = runtime_dir.parent / "cache_pool" / f"python-install.{ext}"
    tmp.parent.mkdir(parents=True, exist_ok=True)

    if not download(url, tmp, f"python {version}"):
        print(f"  ⚠️ 自动下载失败，请手动安装Python 3.10+")
        return False

    extract_tar(tmp, py_dir)
    tmp.unlink(missing_ok=True)

    # 查找python.exe/python3
    if not py_exe.exists():
        for p in py_dir.rglob("python3" if os_name != "windows" else "python.exe"):
            if p.is_file() and p.stat().st_mode & 0o111:
                # 把python目录的内容上移
                sub = p.parent
                if sub != py_dir:
                    for item in sub.iterdir():
                        target = py_dir / item.name
                        if target.exists():
                            if target.is_dir():
                                shutil.copytree(item, target, dirs_exist_ok=True)
                            else:
                                shutil.copy2(item, target)
                        else:
                            shutil.move(str(item), str(target))
                break

    if py_exe.exists() or (py_dir / "bin" / "python3").exists():
        print(f"  ✅ Python安装成功")
        return True
    return False

def pip_install(py_exe, runtime_dir, packages):
    """安装pip包到U盘"""
    target = runtime_dir / "python" / "lib" / "python3.12" / "site-packages"
    if not target.exists():
        # 找到site-packages
        for sp in runtime_dir.rglob("site-packages"):
            target = sp
            break
    target.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PIP_CACHE_DIR"] = str(CLAW_ROOT / "cache_pool" / "pip_cache")
    for pkg in packages:
        print(f"  安装 {pkg}...")
        subprocess.run([str(py_exe), "-m", "pip", "install", pkg,
                        "--quiet", "--no-warn-script-location",
                        "--target", str(target)],
                       env=env, timeout=120)

def main():
    os_name = get_os()
    arch = get_arch()

    # 解析参数
    args = sys.argv[1:]
    target_os = os_name
    if "--os" in args:
        idx = args.index("--os")
        if idx + 1 < len(args):
            target_os = args[idx + 1]

    if target_os == "windows":
        runtime_dir = CLAW_ROOT / "runtime" / "win_x64"
    elif target_os == "macos":
        runtime_dir = CLAW_ROOT / "runtime" / "mac_arm_intel" / arch
    else:
        if arch in ("x64", "arm64"):
            runtime_dir = CLAW_ROOT / "runtime" / "linux_x86_arm" / arch
        else:
            runtime_dir = CLAW_ROOT / "runtime" / "embed_riscv_loongarch" / arch

    print("=" * 60)
    print("  龙虾U盘全栈AI超级系统 - 跨平台安装器")
    print(f"  系统: {target_os}/{arch}")
    print(f"  U盘: {CLAW_ROOT}")
    print(f"  运行时目录: {runtime_dir}")
    print("=" * 60)
    print()

    # 检测可用空间
    free_gb = shutil.disk_usage(str(CLAW_ROOT)).free / (1024**3)
    print(f"[1/4] 可用空间: {free_gb:.1f} GB")
    print()

    print("[2/4] 安装便携Python...")
    py_ok = install_python(runtime_dir, target_os, "x64" if target_os == "windows" else arch)
    print()

    # 查找python
    py_exe = None
    for candidate in [
        runtime_dir / "python" / "python.exe",
        runtime_dir / "python" / "bin" / "python3",
        runtime_dir / "python" / "bin" / "python",
    ]:
        if candidate.exists():
            py_exe = candidate
            break

    if py_exe:
        print("[3/4] 安装核心依赖...")
        pip_install(py_exe, runtime_dir, ["openai", "httpx"])
        print()
    else:
        print("[3/4] 跳过依赖安装（Python未就绪）")
        print()

    print("[4/4] 完成安装标记...")
    marker = CLAW_ROOT / "config_center" / ".installed"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(f"installed=1\nos={target_os}\narch={arch}\n", encoding="utf-8")
    print()

    print("=" * 60)
    print("  ✅ 安装完成！")
    print()
    print("  下一步:")
    if target_os == "windows":
        print("    双击 start_claw_ultimate_windows.cmd 启动")
    elif target_os == "macos":
        print("    执行 ./start_claw_ultimate_macos.command")
    else:
        print("    执行 bash start_claw_ultimate_linux.sh")
    print("=" * 60)

if __name__ == "__main__":
    main()
