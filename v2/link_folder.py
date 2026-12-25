"""Explicit folder registration, only while this preview is stopped."""
from core import BASE, HERE, PORT, Path, sys
import socket, subprocess

with socket.socket() as check:
    if check.connect_ex(('127.0.0.1', PORT)) == 0:
        sys.exit('请先停止 '+BASE+' 的预览服务，再登记目录。')
folder = input('请粘贴要持续同步的本机文件夹路径，留空取消。\n').strip().strip('"')
if folder:
    print('将只读扫描该目录及子目录，在预览库中保存副本。\n', Path(folder).absolute())
    if input('仅使用合成资料。输入 YES 确认登记。') == 'YES':
        subprocess.run([sys.executable, '-B', str(HERE/'sync.py'), '--watch', folder], check=True)
