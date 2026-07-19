#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
便携运行时管理器
自动检测、下载、配置Python/Node.js便携版本
零外部依赖，使用Python标准库
"""
import os
import sys
import json
import shutil
import zipfile
import tarfile
import platform
import subprocess
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional, Dict, Tuple, Callable


def get_claw_root() -> Path:
    """获取uClaw根目录"""
    if os.environ.get("CLAW_ROOT"):
        return Path(os.environ["CLAW_ROOT"])
    return Path(__file__).resolve().parent.parent.parent


def detect_platform() -> Tuple[str, str]:
    """检测平台和架构，返回 (platform, arch) 用于下载文件名"""
    system = platform.system().lower()
    machine = platform.machine().lower()

    # 系统映射
    if system == "windows":
        plat = "windows"
    elif system == "darwin":
        plat = "macos"
    elif system == "linux":
        plat = "linux"
    else:
        plat = system

    # 架构映射
    if machine in ("x86_64", "amd64", "x64"):
        arch = "x86_64"
    elif machine in ("aarch64", "arm64", "armv8l"):
        arch = "aarch64"
    elif machine in ("armv7l", "arm"):
        arch = "armv7"
    elif machine in ("i386", "i686", "x86"):
        arch = "x86"
    else:
        arch = machine

    return plat, arch


def detect_system_python() -> Optional[Path]:
    """检测系统Python，返回可执行文件路径"""
    try:
        # 检查当前运行的Python版本
        if sys.version_info >= (3, 9):
            return Path(sys.executable)
    except:
        pass

    # 尝试常见命令
    for cmd in ["python3", "python", "py"]:
        try:
            result = subprocess.run(
                [cmd, "--version"],
                capture_output=True, text=True, timeout=5,
                encoding='utf-8', errors='replace'
            )
            if result.returncode == 0 and "Python 3" in result.stdout:
                which = shutil.which(cmd)
                if which:
                    return Path(which)
        except:
            continue
    return None


class RuntimeManager:
    """便携运行时管理器"""

    # python-build-standalone 下载URL (使用Gregory Szorc的版本)
    PYTHON_VERSIONS = {
        "3.12": {
            "windows_x86_64": "https://github.com/indygreg/python-build-standalone/releases/download/20240415/cpython-3.12.3+20240415-x86_64-pc-windows-msvc-install_only.tar.gz",
            "linux_x86_64": "https://github.com/indygreg/python-build-standalone/releases/download/20240415/cpython-3.12.3+20240415-x86_64-unknown-linux-gnu-install_only.tar.gz",
            "macos_x86_64": "https://github.com/indygreg/python-build-standalone/releases/download/20240415/cpython-3.12.3+20240415-x86_64-apple-darwin-install_only.tar.gz",
            "macos_aarch64": "https://github.com/indygreg/python-build-standalone/releases/download/20240415/cpython-3.12.3+20240415-aarch64-apple-darwin-install_only.tar.gz",
            "linux_aarch64": "https://github.com/indygreg/python-build-standalone/releases/download/20240415/cpython-3.12.3+20240415-aarch64-unknown-linux-gnu-install_only.tar.gz",
        }
    }

    # 必需的pip包
    REQUIRED_PACKAGES = ["openai"]

    def __init__(self, runtime_dir: Optional[Path] = None, progress_callback: Optional[Callable] = None):
        self.claw_root = get_claw_root()
        self.runtime_dir = runtime_dir or (self.claw_root / "runtime")
        self.progress_callback = progress_callback or (lambda msg, pct: print(f"[{pct:>3}%] {msg}", flush=True))
        self.plat, self.arch = detect_platform()
        self.runtime_dir.mkdir(parents=True, exist_ok=True)

    def _report(self, msg: str, pct: int = -1):
        """报告进度"""
        if self.progress_callback:
            self.progress_callback(msg, pct)

    def _download_file(self, url: str, dest: Path, desc: str = "下载") -> bool:
        """下载文件，显示进度"""
        try:
            self._report(f"{desc}: 连接中...", 0)

            def _progress(count, block_size, total_size):
                if total_size > 0:
                    pct = min(int(count * block_size * 100 / total_size), 100)
                    downloaded = count * block_size / (1024*1024)
                    total_mb = total_size / (1024*1024)
                    self._report(f"{desc}: {downloaded:.1f}MB / {total_mb:.1f}MB", pct)

            urllib.request.urlretrieve(url, str(dest), _progress)
            self._report(f"{desc}: 完成", 100)
            return True
        except Exception as e:
            self._report(f"{desc}失败: {e}", -1)
            return False

    def _extract_targz(self, archive: Path, dest: Path) -> bool:
        """解压tar.gz"""
        try:
            self._report("解压中...", 50)
            with tarfile.open(archive, 'r:gz') as tar:
                tar.extractall(dest)
            self._report("解压完成", 100)
            return True
        except Exception as e:
            self._report(f"解压失败: {e}", -1)
            return False

    def _extract_zip(self, archive: Path, dest: Path) -> bool:
        """解压zip"""
        try:
            self._report("解压中...", 50)
            with zipfile.ZipFile(archive, 'r') as z:
                z.extractall(dest)
            self._report("解压完成", 100)
            return True
        except Exception as e:
            self._report(f"解压失败: {e}", -1)
            return False

    def get_python_dir(self) -> Path:
        """获取便携Python目录"""
        return self.runtime_dir / f"{self.plat}_{self.arch}" / "python"

    def get_python_executable(self) -> Optional[Path]:
        """获取便携Python可执行文件路径"""
        py_dir = self.get_python_dir()
        if self.plat == "windows":
            exe = py_dir / "python.exe"
        else:
            exe = py_dir / "bin" / "python3"
        if exe.exists():
            return exe
        # 可能在install_only/python子目录
        for sub in ["python", "python3", ""]:
            candidate = py_dir / sub
            if self.plat == "windows":
                exe = candidate / "python.exe"
            else:
                exe = candidate / "bin" / "python3"
            if exe.exists():
                return exe
        return None

    def is_python_installed(self) -> bool:
        """检查便携Python是否已安装"""
        exe = self.get_python_executable()
        return exe is not None and exe.exists()

    def install_python(self, version: str = "3.12") -> bool:
        """安装便携Python"""
        if self.is_python_installed():
            self._report("便携Python已安装", 100)
            return True

        plat_key = f"{self.plat}_{self.arch}"
        versions = self.PYTHON_VERSIONS.get(version, {})
        url = versions.get(plat_key)

        if not url:
            self._report(f"不支持的平台: {plat_key}", -1)
            # 回退到系统Python
            sys_py = detect_system_python()
            if sys_py:
                self._report(f"将使用系统Python: {sys_py}", 100)
                return True
            return False

        self._report(f"开始安装便携Python {version} ({plat_key})", 0)

        # 下载
        archive_dir = self.runtime_dir / "downloads"
        archive_dir.mkdir(parents=True, exist_ok=True)
        archive_name = url.split("/")[-1]
        archive_path = archive_dir / archive_name

        if not archive_path.exists():
            if not self._download_file(url, archive_path, f"下载Python {version}"):
                return False
        else:
            self._report("安装包已存在，跳过下载", 50)

        # 解压
        py_dir = self.get_python_dir()
        py_dir.mkdir(parents=True, exist_ok=True)

        if archive_name.endswith(".tar.gz"):
            if not self._extract_targz(archive_path, py_dir):
                return False
        elif archive_name.endswith(".zip"):
            if not self._extract_zip(archive_path, py_dir):
                return False

        # python-build-standalone解压后内容在python/子目录
        extracted_python = py_dir / "python"
        if extracted_python.exists() and extracted_python.is_dir():
            # 移动内容到正确位置
            for item in extracted_python.iterdir():
                target = py_dir / item.name
                if target.exists():
                    if target.is_dir():
                        shutil.rmtree(target)
                    else:
                        target.unlink()
                shutil.move(str(item), str(target))
            try:
                extracted_python.rmdir()
            except:
                pass

        # 验证
        exe = self.get_python_executable()
        if not exe or not exe.exists():
            # 尝试找到可执行文件
            self._report("查找Python可执行文件...", 80)
            for f in py_dir.rglob("python*.exe" if self.plat == "windows" else "python3"):
                if f.is_file():
                    self._report(f"找到: {f}", 90)
                    break

        exe = self.get_python_executable()
        if exe and exe.exists():
            self._report(f"便携Python安装成功: {exe}", 100)
            return True
        else:
            self._report("Python安装后未找到可执行文件", -1)
            return False

    def install_pip_packages(self, packages: Optional[list] = None) -> bool:
        """安装pip包"""
        packages = packages or self.REQUIRED_PACKAGES
        py_exe = self.get_python_executable()
        if not py_exe:
            py_exe = detect_system_python()
        if not py_exe:
            self._report("未找到Python，无法安装pip包", -1)
            return False

        self._report(f"检查pip包: {', '.join(packages)}", 0)
        try:
            # 先升级pip
            subprocess.run(
                [str(py_exe), "-m", "pip", "install", "--upgrade", "pip", "-q"],
                capture_output=True, timeout=120
            )
            for pkg in packages:
                self._report(f"安装 {pkg}...", 50)
                result = subprocess.run(
                    [str(py_exe), "-m", "pip", "install", pkg, "-q",
                     "--disable-pip-version-check", "--no-warn-script-location"],
                    capture_output=True, text=True, timeout=300,
                    encoding='utf-8', errors='replace'
                )
                if result.returncode != 0:
                    self._report(f"安装 {pkg} 失败: {result.stderr[:200]}", -1)
                    return False
            self._report("pip包安装完成", 100)
            return True
        except subprocess.TimeoutExpired:
            self._report("pip安装超时", -1)
            return False
        except Exception as e:
            self._report(f"pip安装异常: {e}", -1)
            return False

    def get_node_dir(self) -> Path:
        """获取便携Node.js目录"""
        return self.runtime_dir / f"{self.plat}_{self.arch}" / "node"

    def is_node_installed(self) -> bool:
        """检查Node.js是否已安装"""
        node_dir = self.get_node_dir()
        if self.plat == "windows":
            return (node_dir / "node.exe").exists()
        else:
            return (node_dir / "bin" / "node").exists()

    def detect_ollama(self) -> Optional[Path]:
        """检测Ollama是否安装"""
        for cmd in ["ollama"]:
            which = shutil.which(cmd)
            if which:
                return Path(which)
        # Windows常见路径
        if self.plat == "windows":
            for path in [
                Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
                Path("C:\\Program Files\\Ollama\\ollama.exe"),
            ]:
                if path.exists():
                    return path
        return None

    def get_best_python(self) -> Optional[Path]:
        """获取最佳可用Python（便携版优先）"""
        if self.is_python_installed():
            return self.get_python_executable()
        return detect_system_python()

    def ensure_ready(self, install_packages: bool = True) -> Tuple[bool, Optional[Path]]:
        """确保运行时就绪，返回 (成功, python路径)"""
        if not self.is_python_installed():
            sys_py = detect_system_python()
            if not sys_py:
                self._report("未找到系统Python，尝试安装便携Python...", 0)
                if not self.install_python():
                    return False, None
            else:
                self._report(f"使用系统Python: {sys_py}", 100)

        py_exe = self.get_best_python()
        if not py_exe:
            return False, None

        if install_packages and not self.is_python_installed():
            # 仅在首次安装或缺失时安装包
            try:
                result = subprocess.run(
                    [str(py_exe), "-c", "import openai"],
                    capture_output=True, timeout=10
                )
                if result.returncode != 0:
                    self.install_pip_packages()
            except:
                self.install_pip_packages()

        return True, py_exe

    def get_env(self) -> Dict[str, str]:
        """获取设置好便携运行时的环境变量"""
        env = os.environ.copy()
        py_exe = self.get_best_python()
        if py_exe:
            py_dir = py_exe.parent
            env["PATH"] = str(py_dir) + os.pathsep + env.get("PATH", "")
            # Python隔离
            env["PYTHONNOUSERSITE"] = "1"
            # 重定向缓存到U盘
            if self.plat == "windows":
                env["PYTHONUSERBASE"] = str(self.runtime_dir / "python-user")
                env["PIP_CACHE_DIR"] = str(self.claw_root / "cache_pool" / "pip")
            else:
                env["PYTHONUSERBASE"] = str(self.runtime_dir / "python-user")
                env["PIP_CACHE_DIR"] = str(self.claw_root / "cache_pool" / "pip")
        return env


def get_runtime_info() -> Dict[str, Any]:
    """获取运行时信息（供Web UI显示）"""
    mgr = RuntimeManager(progress_callback=lambda *a: None)
    info = {
        "platform": mgr.plat,
        "arch": mgr.arch,
        "portable_python": {
            "installed": mgr.is_python_installed(),
            "path": str(mgr.get_python_executable()) if mgr.is_python_installed() else None,
        },
        "system_python": str(detect_system_python()) if detect_system_python() else None,
        "node_installed": mgr.is_node_installed(),
        "ollama": str(mgr.detect_ollama()) if mgr.detect_ollama() else None,
        "best_python": str(mgr.get_best_python()) if mgr.get_best_python() else None,
    }
    return info


if __name__ == "__main__":
    print("=" * 50)
    print("uClaw 便携运行时管理器")
    print("=" * 50)
    print()
    info = get_runtime_info()
    print(json.dumps(info, ensure_ascii=False, indent=2))
    print()
    mgr = RuntimeManager()
    ok, py = mgr.ensure_ready()
    print(f"\n运行时就绪: {ok}, Python: {py}")
