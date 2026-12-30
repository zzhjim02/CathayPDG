# -*- mode: python ; coding: utf-8 -*-
"""CathayPDG v0.2.1（单文件）

相对 v0.2.0 的变化：
  · 新增 version.json（版本 0.2.1），供启动器 / 校验读取；
  · 主程序 exe 去掉版本号命名（CathayPDG 超星PDG批量转换工具.exe）；
  · 发布包不再附带 开发\ 源码与构建产物目录。
（v0.2.0 相对 v0.1.9：解压工作目录用完必清；单文件解包目录改到 <exe 同级>\runtime（见 cathay_rt.py）；config 不再写死 0.1.8 旧路径，按 spec 所在位置自动定位。）
"""
import os
from PyInstaller.utils.hooks import collect_all

# 不写死版本号目录：从当前位置往上找 config / app.ico，跟着项目走
def _locate(name, want_dir=True):
    here = os.path.abspath(os.getcwd())
    cands = [here]
    d = here
    for _ in range(4):
        d = os.path.dirname(d)
        cands.append(d)
    for base in cands:
        p = os.path.join(base, name)
        if want_dir and os.path.isdir(p):
            return p
        if (not want_dir) and os.path.isfile(p):
            return p
    return name


datas = [(_locate('config'), 'config'), (_locate('app.ico', False), '.')]
binaries = []
hiddenimports = ['Crypto', 'pdg_deps', 'cathay_rt']
tmp_ret = collect_all('tkinterdnd2')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('pyzipper')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['gui.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='CathayPDG',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['app.ico'],
)
