import requests,hashlib,time,zipfile,json,sys
from pathlib import Path
from urllib.parse import urlparse

client=requests.Session()
client.mount("https://",requests.adapters.HTTPAdapter(max_retries=4))
def get(url,target,size,sha):
    target=Path(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    def valid(p):
        if not p.exists() or p.stat().st_size!=size:return False
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()==sha
    if valid(target):return
    temp=target.with_suffix(target.suffix+'.part')
    for attempt in range(5):
        try:
            start=temp.stat().st_size if temp.exists() else 0
            if start==size:break
            u=url
            for _ in range(6):
                host=urlparse(u).hostname
                if host not in ('huggingface.co','us.aws.cdn.hf.co','modelscope.cn','cdn-lfs-cn-1.modelscope.cn','cdn-lfs-cn-2.modelscope.cn','github.com','release-assets.githubusercontent.com','mirror.sjtu.edu.cn','s3.jcloud.sjtu.edu.cn','image-url-2-feature-1251524319.cos.ap-shanghai.myqcloud.com'):raise SystemExit('PAUSED '+host)
                r=client.get(u,headers={'Range':f'bytes={start}-','Accept-Encoding':'identity'},stream=True,timeout=35,allow_redirects=False)
                if not r.is_redirect:break
                u=r.headers['location']
            r.raise_for_status()
            if start and not r.headers.get('Content-Range','').startswith(f'bytes {start}-'):raise ValueError('resume unsupported')
            print(host,target,start,size,flush=True)
            with temp.open('ab') as f:
                for chunk in r.iter_content(1024*1024):f.write(chunk)
            if temp.stat().st_size==size:break
        except Exception as e:
            print(type(e).__name__,flush=True);time.sleep(2**attempt)
    if not valid(temp): raise ValueError(target)
    temp.replace(target)
    with open('logs/downloads/verified.jsonl','a') as f:f.write(json.dumps(dict(url=url,path=str(target),size=size,sha256=sha,time=time.time()))+'\n')

def binary(repo,version,suffix,folder):
    j=client.get(f'https://api.github.com/repos/{repo}/releases/{version}').json()
    a=next(x for x in j['assets'] if x['name'].endswith(suffix))
    dst=Path('downloads/installers')/a['name']
    get(a['browser_download_url'],dst,a['size'],a['digest'].split(':')[1])
    with zipfile.ZipFile(dst) as z:z.extractall('tools/'+folder)
def model(repo,folder):
    files=client.get(f'https://modelscope.cn/api/v1/models/{repo}/repo/files?Recursive=true').json()['Data']['Files']
    if folder=='speech':
        hf=client.get('https://huggingface.co/api/models/audio-cpp/audio.cpp-gguf?blobs=true').json()['siblings']
        hashes={x['rfilename']:x['lfs']['sha256'] for x in hf if 'lfs' in x}
    for a in files:
        p=a['Path']
        if folder=='vision':
            if not p.endswith('Q8_0.gguf'):continue
        else:
            if not ('1.7B' in p and ('VoiceDesign' in p or 'Base' in p) and 'qwen3-tts' in p and 'q8_0' in p):continue
            if hashes.get(p)!=a['Sha256']:raise ValueError('upstream mismatch '+p)
        get(f'https://modelscope.cn/models/{repo}/resolve/master/{p}',Path('models')/folder/a['Name'],a['Size'],a['Sha256'])
if __name__=='__main__':
    if 'vision' in sys.argv:model('Qwen/Qwen3-VL-2B-Instruct-GGUF','vision')
    if 'speech' in sys.argv:model('HereIsMark/audio.cpp-gguf','speech')
    if 'bin' in sys.argv:
        binary('ggml-org/llama.cpp','tags/b10621','bin-win-vulkan-x64.zip','llama')
        binary('0xShug0/audio.cpp','tags/v0.9.8-mr3-acemusic','bin-windows-x64-vulkan-portable.zip','audio')
