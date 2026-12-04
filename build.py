#!/usr/bin/env python3
"""Build a standalone Desktop Recorder binary for the current platform.

    python build.py            # -> dist/DesktopRecorder(.exe|.app)
    python build.py --zip      # also writes a release zip into dist/

PyInstaller cannot cross-compile: run this on Windows for the .exe, on Linux
for the ELF binary and on macOS for the .app. The GitHub Actions workflow in
.github/workflows/build.yml does exactly that for all three.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
APP = "DesktopRecorder"
IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"

# X11/XCB client libraries tkinter needs at runtime. PyInstaller leaves these to
# the host system, which breaks on minimal distros/CI images; bundle them.
LINUX_XLIBS = (
    "libxcb.so.1", "libX11.so.6", "libX11-xcb.so.1", "libXau.so.6",
    "libXdmcp.so.6", "libXext.so.6", "libXss.so.1", "libXrender.so.1",
    "libXi.so.6", "libfontconfig.so.1", "libfreetype.so.6", "libexpat.so.1",
    "libpng16.so.16", "libbrotlidec.so.1", "libbrotlicommon.so.1",
    "libbsd.so.0", "libmd.so.0",
)


def find_shared_lib(name: str) -> Path | None:
    """Locate a shared library via ldconfig, falling back to common dirs."""
    try:
        out = subprocess.run(["ldconfig", "-p"], capture_output=True, text=True).stdout
        for line in out.splitlines():
            if name in line and "=>" in line:
                p = Path(line.split("=>")[-1].strip())
                if p.exists():
                    return p
    except Exception:
        pass
    for base in ("/usr/lib/x86_64-linux-gnu", "/lib/x86_64-linux-gnu",
                 "/usr/lib/aarch64-linux-gnu", "/lib/aarch64-linux-gnu",
                 "/usr/lib64", "/usr/lib", "/lib"):
        p = Path(base) / name
        if p.exists():
            return p
    return None


def make_icns() -> Path | None:
    """Convert icon.ico to icon.icns on macOS (needs Pillow + iconutil)."""
    ico = ROOT / "icon.ico"
    icns = ROOT / "icon.icns"
    if icns.exists() or not ico.exists():
        return icns if icns.exists() else None
    try:
        from PIL import Image
    except Exception:
        print("[build] Pillow not installed; building without an app icon")
        return None
    iconset = ROOT / "build" / "icon.iconset"
    if iconset.exists():
        shutil.rmtree(iconset)
    iconset.mkdir(parents=True)
    img = Image.open(ico)
    for size in (16, 32, 64, 128, 256, 512):
        img.resize((size, size)).save(iconset / f"icon_{size}x{size}.png")
        img.resize((size * 2, size * 2)).save(iconset / f"icon_{size}x{size}@2x.png")
    try:
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(icns)], check=True)
    except Exception as exc:
        print(f"[build] iconutil failed ({exc}); building without an app icon")
        return None
    return icns


def build() -> Path:
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
           "--onefile", "--windowed", "--name", APP,
           "--distpath", str(DIST), "--workpath", str(ROOT / "build")]

    if IS_WIN:
        cmd += ["--icon", str(ROOT / "icon.ico"),
                # PyAudioWPatch ships a top-level extension module
                "--hidden-import", "_portaudiowpatch"]
    elif IS_MAC:
        icns = make_icns()
        if icns:
            cmd += ["--icon", str(icns)]
        cmd += ["--osx-bundle-identifier", "com.tayshie.desktoprecorder"]
    else:
        # Linux: no icon argument (ELF has no embedded icon), but ship the
        # X11/XCB client libraries tkinter loads at runtime.
        added = []
        for lib in LINUX_XLIBS:
            p = find_shared_lib(lib)
            if p:
                cmd += ["--add-binary", f"{p}{os.pathsep}."]
                added.append(lib)
        print(f"[build] bundling {len(added)} X11 libs")

    cmd.append(str(ROOT / "recorder.py"))
    print("[build]", " ".join(cmd))
    subprocess.run(cmd, check=True)

    if IS_WIN:
        return DIST / f"{APP}.exe"
    if IS_MAC:
        app = DIST / f"{APP}.app"
        return app if app.exists() else DIST / APP
    return DIST / APP


def _suffix() -> str:
    import platform

    if IS_WIN:
        return "windows-x64"
    if IS_MAC:
        arch = "arm64" if platform.machine() == "arm64" else "x64"
        return f"macos-{arch}"
    arch = "arm64" if platform.machine() in ("aarch64", "arm64") else "x64"
    return f"linux-{arch}"


def make_zip(target: Path) -> Path:
    out = DIST / f"{APP}-{_suffix()}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        if target.is_dir():
            for p in target.rglob("*"):
                z.write(p, p.relative_to(target.parent))
        else:
            z.write(target, target.name)
    print(f"[build] wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")
    return out


if __name__ == "__main__":
    artifact = build()
    print(f"[build] artifact: {artifact}")
    if "--zip" in sys.argv:
        make_zip(artifact)
