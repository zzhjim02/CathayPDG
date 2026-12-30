# -*- coding: utf-8 -*-
"""单文件版的「运行目录」管理 —— Cathay 系列通用

背景
----
PyInstaller 的 onefile（单文件）模式，每次启动都要把整个运行环境
（Python 解释器 + 依赖库，本程序约 100 MB）解包到系统临时目录下的
``_MEIxxxxxx`` 里。正常退出会自动删掉；**一旦崩溃、被强杀、或子线程没退干净，
那个目录就永远留在系统临时目录里**。攒几个月就是好几个 GB（本机实测 59 个 / 8.9 GB）。

思路
----
bootloader 只认 ``TMP`` / ``TEMP`` 两个环境变量，而 Python 代码开始跑的时候
解包早做完了 —— 改环境变量已经来不及。所以：

    第一次启动  → 发现不在目标目录 → 设好 TMP/TEMP → 重拉起自己 → 父进程等它结束
    第二次启动  → 已经在目标目录 → 正常运行，并顺手清掉过期的旧残留

解包位置优先级（谁真能写就用谁，绝不写死任何用户个人路径）：

    1. <exe 同级>\\runtime          绿色版/便携版，看得见、好清理
    2. %APPDATA%\\<AppName>\\runtime  装在 Program Files 等不可写位置时

只会清理**自己这个 runtime 目录里**的 ``_MEI*``，绝不碰系统临时目录，
也绝不会误删别的软件的解包目录。
"""
import os
import sys
import time
import shutil
import subprocess

_SENTINEL = 'CATHAY_RT'          # 防止重拉起打转的哨兵
_MAX_AGE = 24 * 3600             # 只清理 1 天前的残留，免得误伤同时跑的另一个实例


def _exe_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(sys.argv[0]))


def _appdata():
    return os.environ.get('APPDATA') or os.path.expanduser('~')


def app_name(default='CathayApp'):
    return os.environ.get('CATHAY_APP_NAME') or default


def runtime_root(name=None):
    """挑一个真能写的固定运行目录；都写不了就返回 None（此时不做任何重定向）。"""
    name = name or app_name()
    cands = [os.path.join(_exe_dir(), 'runtime'),
             os.path.join(_appdata(), name, 'runtime')]
    for d in cands:
        try:
            os.makedirs(d, exist_ok=True)
            if os.access(d, os.W_OK):
                return d
        except Exception:
            continue
    return None


def sweep(root, max_age=_MAX_AGE):
    """清掉固定运行目录里过期的 _MEI* 残留。返回清掉几个。

    只动 root 这一层下面以 _MEI 开头的目录：
      - 跳过本次自己正在用的那个
      - 跳过还没超过 max_age 的（可能是另一个刚启动的实例）
      - 删不掉就跳过（有文件被占用时很正常）
    """
    if not root or not os.path.isdir(root):
        return 0
    now = time.time()
    me = os.path.normcase(os.path.abspath(getattr(sys, '_MEIPASS', '') or ''))
    n = 0
    try:
        names = os.listdir(root)
    except Exception:
        return 0
    for nm in names:
        if not nm.startswith('_MEI'):
            continue
        p = os.path.join(root, nm)
        if os.path.normcase(os.path.abspath(p)) == me:
            continue
        try:
            if now - os.path.getmtime(p) < max_age:
                continue
            shutil.rmtree(p, ignore_errors=True)
            if not os.path.exists(p):
                n += 1
        except Exception:
            pass
    return n


def _is_onedir():
    """PyInstaller 目录版（onedir）：依赖就在 exe 旁边的 _internal 目录里，随目录摆好 ——
    不存在「解包」这一步，所以不需要把 TEMP 重定向到 runtime\，更不该重新拉起自己。
    只有单文件版（onefile，_MEIPASS 位于系统临时目录的 _MEIxxxx 下）才走下面的重定向逻辑。"""
    try:
        if not getattr(sys, 'frozen', False):
            return False
        mei = os.path.abspath(getattr(sys, '_MEIPASS', '') or '')
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if not mei or not exe_dir:
            return False
        return os.path.normcase(os.path.commonpath([mei, exe_dir])) == os.path.normcase(exe_dir)
    except Exception:
        return False

def ensure(relaunch=True, name=None):
    """把单文件版的解包目录固定下来。返回 (root, cleaned)。

    需要重拉起时本函数在父进程里不会返回（拉起子进程并等它结束，然后退出）。
    """
    if not getattr(sys, 'frozen', False):        # 源码方式跑，不需要
        return None, 0
    if _is_onedir():                             # 目录版（onedir）：零解压，直接跑
        return None, 0
    if os.environ.get('CATHAY_RUNTIME_OFF') == '1':   # 应急开关
        return None, 0

    root = runtime_root(name)
    if not root:
        return None, 0

    if os.environ.get(_SENTINEL) == '1':         # 已是重定向后的进程
        return root, sweep(root)

    cur = os.path.normcase(os.path.abspath(os.environ.get('TEMP') or ''))
    if cur == os.path.normcase(os.path.abspath(root)):
        return root, sweep(root)

    if not relaunch:
        return root, 0

    env = dict(os.environ)
    env['TEMP'] = root
    env['TMP'] = root
    env[_SENTINEL] = '1'
    # 关键：onefile 的 bootloader 会用 _MEIPASS2 把「本次解包目录」传给子进程，
    # 子进程一看到它就直接复用、完全不读 TMP —— 必须删掉，否则重定向永远不生效。
    # 同理清掉 PyInstaller 6.x 的 onefile 进程层级变量，让子进程当成全新启动。
    for k in list(env):
        if k.startswith('_MEIPASS') or k.startswith('_PYI_ONEFILE') \
           or k.startswith('_PYI_APPLICATION') or k.startswith('_PYI_ARCHIVE'):
            env.pop(k, None)
    try:
        # 用 call 而不是 Popen：命令行调用（--selftest / --cli）才能等到结果再返回
        rc = subprocess.call([sys.executable] + list(sys.argv[1:]),
                             env=env, cwd=os.getcwd())
        sys.exit(rc)
    except Exception:
        return root, 0
    return root, 0
