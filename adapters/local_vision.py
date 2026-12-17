import subprocess,socket,time,contextlib
from urllib.request import build_opener,ProxyHandler
from core.cache_manager import ROOT

@contextlib.contextmanager
def server():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    folder=ROOT/'models/vision'
    url=f'http://127.0.0.1:{port}'
    http=build_opener(ProxyHandler({}))
    with open(ROOT/'logs/pipeline/vision.log','a') as log:
        proc=subprocess.Popen([ROOT/'tools/llama/llama-server.exe','-m',next(folder.glob('Qwen*.gguf')),'--mmproj',next(folder.glob('mmproj*.gguf')),'--host','127.0.0.1','--port',str(port),'-c','8192','-np','1','-ngl','99','--device','Vulkan0','--alias','studio','--no-webui'],stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(150):
                if proc.poll() is not None:raise RuntimeError('See logs/pipeline/vision.log')
                try:
                    with http.open(url+'/health',timeout=1) as r:
                        if r.status==200:break
                except OSError: time.sleep(.4)
            else: raise TimeoutError('Local model loading')
            yield http,url+'/v1/chat/completions'
        finally:
            proc.terminate()
            proc.wait()
