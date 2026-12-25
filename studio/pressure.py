"""Read-only Windows x64 hard-fault counters. A disk fault need not be pagefile I/O."""
import ctypes as c
import struct
import time
import psutil

# SYSTEM_PROCESS_INFORMATION prefix on x64.
def counters():
    if c.sizeof(c.c_void_p)!=8:raise RuntimeError('需要 64 位 Windows')
    size=c.c_ulong()
    query=c.windll.ntdll.NtQuerySystemInformation
    query(5,None,0,c.byref(size))
    buf=c.create_string_buffer(size.value+512*1024)
    if query(5,buf,len(buf),c.byref(size)):raise RuntimeError('无法获取进程计数')
    pos=0;out={}
    while True:
        skip,hard,start,pid=struct.unpack_from('<I12xI12xQ40xQ',buf,pos)
        out[pid]=(start,hard)
        if not skip:break
        pos+=skip
    return out

def listener(port):
    return psutil.Process(next(x.pid for x in psutil.net_connections('tcp')
                               if x.status=='LISTEN' and x.laddr.port==port))

class Meter:
    def __init__(self,port):
        self.service=listener(port)
        self.ollama=listener(11434)
        self.first={};self.last={};self.peak={}
        self.begin=time.monotonic()
        self.floor=10**6
        self.take()
    def take(self):
        free=psutil.virtual_memory().available//1048576
        self.floor=min(self.floor,free)
        if free<550:raise RuntimeError('停止短测：可用内存低于 550 MiB')
        sample=counters()
        for root,label in ((self.service,'studio'),(self.ollama,'ollama')):
            for proc in [root,*root.children(recursive=True)]:
                if proc.pid not in sample:continue
                try:
                    name=proc.name().lower()
                    ram=proc.memory_info().rss//1048576
                except psutil.NoSuchProcess:continue
                born,h=sample[proc.pid]
                key=(label,name,proc.pid,born)
                self.first.setdefault(key,h)
                prev=self.last.get(key,h);self.last[key]=h
                self.peak[key]=max(self.peak.get(key,0),ram)
                if free<900 and h-prev>100:
                    raise RuntimeError('停止短测：余量不足且单进程连续采样间硬缺页增量超过 100')
    def report(self,phase):
        print('WINDOW',phase,'elapsed',round(time.monotonic()-self.begin,2),'min_free_MiB',self.floor)
        for key,v in self.last.items():
            print('  ',*key[:3],'hard_delta',v-self.first[key],'peak_rss_MiB',self.peak[key])
