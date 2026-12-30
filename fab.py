# -*- coding: utf-8 -*-
"""CathayPDG 一键发版（目录版 onedir）：打包 exe → 校验值 → 发行说明骨架。用法：py -3 fab.py [--skip-build]"""
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)                 # 上一级（如在 程序组件\开发\ 里跑：config\ 和 Pdg2Pic\ 在这一层）
NAME = 'CathayPDG'
EXE_NAME = 'CathayPDG 超星PDG批量转换工具.exe'
ENTRY = 'gui.py'
VERSION_SRC = ['pdg_core.py', 'gui.py', 'pdg_batch.py']
# pdg_deps 在 main() 里动态 import（启动前的依赖体检），静态扫描不到，必须显式声明
EXTRA = ['--collect-all', 'tkinterdnd2', '--collect-all', 'pyzipper',
         '--hidden-import', 'Crypto', '--hidden-import', 'pdg_deps', '--hidden-import', 'cathay_rt']
RELDIR = os.path.join(HERE, 'dist', 'Release')          # 发版目录
APPDIR = os.path.join(RELDIR, NAME)                     # CathayPDG 超星PDG批量转换工具.exe + _internal\


def version():
    for f in [ENTRY] + VERSION_SRC:
        p = os.path.join(HERE, f)
        if not os.path.exists(p):
            continue
        for line in open(p, encoding='utf-8'):
            if 'APP_VERSION' in line or 'APP_TITLE' in line or 'root.title' in line:
                m = re.search(r"v[0-9]+[.][0-9]+(?:[.][0-9]+)?", line)
                if m:
                    return m.group(0)
    return 'v0.0.0'


def _config_dir():
    for c in (os.path.join(HERE, 'config'), os.path.join(UP, 'config')):
        if os.path.isdir(c):
            return c
    return ''


def build():
    cfg = _config_dir()
    if not cfg:
        print('× 找不到密码本目录 config\\')
        return 1
    # 目录版（onedir）：不再用 --onefile —— 单文件版每次启动都要把 ~150MB 解包到临时目录（慢且会留残留）
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir',
           '--windowed', '--name', NAME, '--icon', 'app.ico',
           '--add-data', '%s;config' % cfg, '--add-data', 'app.ico;.',
           '--distpath', os.path.join(HERE, 'dist'), '--workpath', os.path.join(HERE, 'build'),
           '--specpath', HERE] + EXTRA + [ENTRY]
    print('打包：', ' '.join(cmd))
    r = subprocess.run(cmd, cwd=HERE)
    return r.returncode


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    args = sys.argv[1:]
    v = version()
    if '--skip-build' not in args:
        rc = build()
        if rc != 0:
            print('× 打包失败 rc=%d' % rc)
            return 1
    src_dir = os.path.join(HERE, 'dist', NAME)
    if not os.path.isdir(src_dir):
        print('× 没找到目录版产物（先去掉 --skip-build 跑一次）')
        return 1
    os.makedirs(RELDIR, exist_ok=True)
    if os.path.isdir(APPDIR):
        shutil.rmtree(APPDIR, ignore_errors=True)
    shutil.copytree(src_dir, APPDIR)
    old_exe = os.path.join(APPDIR, NAME + '.exe')
    exe = os.path.join(APPDIR, EXE_NAME)
    if os.path.isfile(old_exe):
        os.replace(old_exe, exe)
    if not os.path.isfile(exe):
        print('× 没找到成品 exe：%s' % exe)
        return 1
    size = os.path.getsize(exe)
    h = sha256(exe)
    open(os.path.join(RELDIR, '校验值.txt'), 'w', encoding='utf-8').write(
        '%s（目录版，依赖在 _internal\\）\n大小: %d 字节 (%.2f MB)\nSHA256: %s\n' % (EXE_NAME, size, size / 1e6, h))
    note = os.path.join(RELDIR, '发行说明_%s.md' % v)
    if not (os.path.exists(note) and os.path.getsize(note) > 200):
        open(note, 'w', encoding='utf-8').write(
            '# %s %s（目录版 onedir）\n\n- 包内：%s + `_internal\\`（运行依赖，启动零解压）+ 程序组件/（两个引擎 + 密码本）\n'
            '  - 不要把 exe 单独拷走，整个文件夹一起用\n'
            '- 下载：GitHub Releases ／ 百度网盘（密码 2026）\n\n## 校验\n\n- %s：%d 字节（%.2f MB）\n- SHA256：%s\n' %
            (NAME, v, EXE_NAME, EXE_NAME, size, size / 1e6, h))
    print('✓ %s ｜ %s（%.2f MB）｜ SHA256 %s' % (NAME, v, size / 1e6, h[:16] + '...'))
    # 顺手出便携包：解压即用的配齐版本（失败不致命）
    try:
        portable(v)
    except Exception as e:
        print('! 便携包没生成出来：%s' % e)
    return 0


def portable(v=None):
    """打包「零依赖便携包」：目录版（exe + _internal）+ 两个引擎 + 密码本，解压即用。

    解压出来就是一个现成的 `CathayPDG 超星PDG批量转换工具` 目录：
    主程序 exe 与 _internal 目录同级，另带 程序组件（Pdg2Pic / 7-Zip / config 密码本）。
    不含源码，源码在仓库里。
    """
    import zipfile
    v = v or version()
    if not os.path.isdir(APPDIR):
        print('× 先跑一次打包，没找到 %s' % APPDIR)
        return 1
    OUT = os.path.join(RELDIR, '%s-%s-portable.zip' % (NAME, v))
    root = '%s 超星PDG批量转换工具' % NAME
    files = []
    for r, dn, fn in os.walk(APPDIR):
        for f in fn:
            p = os.path.join(r, f)
            rel = os.path.relpath(p, APPDIR).replace('\\', '/')
            files.append((p, root + '/' + rel))
    up_candidates = [os.path.join(HERE, '程序组件'), os.path.join(UP, '程序组件'), UP]

    def _comp(*parts):
        for base in up_candidates:
            p = os.path.join(base, *parts)
            if os.path.isfile(p):
                return p
        return ''
    for sub in (('Pdg2Pic', 'Pdg2Pic.exe'), ('Pdg2Pic', 'Pdg2Pic.ini'),
                ('7-Zip', '7z.exe'), ('7-Zip', '7z.dll'), ('7-Zip', 'LICENSE-7-Zip.txt'),
                ('config', 'passwords.txt')):
        p = _comp(*sub)
        if p:
            files.append((p, root + '/程序组件/' + '/'.join(sub)))
        else:
            print('  ! 缺 %s（便携包里会没有它）' % '/'.join(sub))
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for src, arc in files:
            z.write(src, arc)
    size = os.path.getsize(OUT)
    open(os.path.join(RELDIR, '校验值便携包.txt'), 'w', encoding='utf-8').write(
        '%s\n大小: %d 字节 (%.2f MB)\nSHA256: %s\n' %
        (os.path.basename(OUT), size, size / 1e6, sha256(OUT)))
    print('✓ 便携包 %s（%.2f MB，%d 个文件）' % (os.path.basename(OUT), size / 1e6, len(files)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
