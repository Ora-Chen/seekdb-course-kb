"""Process-local NVIDIA checks. Do not change driver or Windows settings."""
import ctypes as c, os
from common import ROOT,guard,need,psutil,Path

def vram():
    try:
        lib=c.WinDLL(str(Path(os.environ['SystemRoot'])/'System32/nvml.dll'))
        if lib.nvmlInit_v2():return 0,0
        try:
            card=c.c_void_p()
            mem=(c.c_ulonglong*3)()
            if lib.nvmlDeviceGetHandleByIndex_v2(0,c.byref(card)) or lib.nvmlDeviceGetMemoryInfo(card,c.byref(mem)):return 0,0
            return mem[1]//1048576,mem[2]//1048576
        finally:lib.nvmlShutdown()
    except Exception:return 0,0

def room(ram,video):
    return psutil.virtual_memory().available>ram*1048576 and vram()[0]>video

def whisper_options():
    if not room(1150,1450):return dict(device='cpu',compute_type='int8')
    dirs=sorted(Path('C:/Program Files/NVIDIA/CUDNN').glob('v9*/bin/12*/cudnn64_9.dll'))
    if dirs:os.environ['PATH']=str(dirs[-1].parent)+os.pathsep+os.environ['PATH']
    try:
        import ctranslate2
        c.WinDLL('cublas64_12.dll',winmode=0)
        if dirs:c.WinDLL(str(dirs[-1]))
        else:c.WinDLL('cudnn64_9.dll',winmode=0)
        if ctranslate2.get_cuda_device_count():return dict(device='cuda',compute_type='int8_float16')
    except OSError:pass
    return dict(device='cpu',compute_type='int8')
