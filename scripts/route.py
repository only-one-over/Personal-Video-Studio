import psutil,socket,ssl,time,sys,json
from pathlib import Path
def sockets():
    pid=next(p.pid for p in psutil.process_iter(['name']) if p.info['name']=='FlClashCore.exe')
    return {(x.laddr.port,x.raddr.ip,x.raddr.port) for x in psutil.net_connections('tcp') if x.pid==pid and x.status=='ESTABLISHED' and not x.raddr.ip.startswith(('127.','28.0.'))}
def probe(host):
    before=sockets()
    with ssl.create_default_context().wrap_socket(socket.create_connection((host,443),timeout=6),server_hostname=host) as s:
        after=sockets()-before
        print(host,after,flush=True)
        with open('logs/network/probes.jsonl','a') as f:f.write(json.dumps([time.time(),host,list(after)])+'\n')
if __name__=='__main__':
    for host in sys.argv[1:]:
        try:probe(host)
        except Exception as e: print(e)
