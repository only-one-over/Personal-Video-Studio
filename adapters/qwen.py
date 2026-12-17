import subprocess,wave
from pathlib import Path
from core.cache_manager import ROOT,stamp,key

def synthesize(text,cfg):
    preset=ROOT/cfg['preset']
    model=next((ROOT/'models/speech').glob('*base*q8*.gguf'))
    target=Path('generated/voice')/(key(text,stamp(preset),stamp(model),cfg['reference'],cfg['seed'])+'.wav')
    if not target.exists():
        temp=target.with_suffix('.part.wav')
        with (ROOT/'logs/pipeline/qwen.log').open('a') as log:
            subprocess.run([ROOT/'tools/audio/audiocpp_cli.exe','--task','clon','--family','qwen3_tts','--backend','vulkan','--device','0','--model',model,'--text',text,'--language','Chinese','--voice-ref',preset,'--reference-text',cfg['reference'],'--seed',str(cfg['seed']),'--out',temp],stdout=log,stderr=log,check=True,timeout=240)
        with wave.open(str(temp)) as w:
            seconds=w.getnframes()/w.getframerate()
            if not .35<seconds<max(6,len(text)*.6):raise ValueError((text,seconds))
        temp.replace(target)
    return str(target)
