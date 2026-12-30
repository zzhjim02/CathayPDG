# -*- mode: python ; coding: utf-8 -*-
"""CathayPDG v0.2.7（目录版 / onedir）

自 v0.2.7 起改为目录版发布：exe 旁边的 _internal\\ 就是全部运行依赖 ——
启动零解压、不写系统临时目录（不再用 --onefile：单文件版每次启动都要把 ~150MB 解包到临时目录）。
构建：pyinstaller --noconfirm --clean CathayPDG.spec
产出：dist\\CathayPDG\\CathayPDG.exe + _internal\\（发布时把 exe 改名 CathayPDG 超星PDG批量转换工具.exe）
"""
import os
from PyInstaller.utils.hooks import collect_all


def _locate(name, want_dir=True):
    """从当前目录往上找 config / app.ico，不写死任何本机路径。"""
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
    [],
    exclude_binaries=True,
    name='CathayPDG',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[_locate('app.ico', False)],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CathayPDG',
)
