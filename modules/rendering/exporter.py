import subprocess
from core.cache_manager import ROOT,Path,read,key,stamp
from core.timeline import path
from modules.rendering.renderer import compose
from modules.audio.audio_mixer import mix
def export_draft():
    tl=read('planning/timeline.json')
    folder=Path('workspace/composites')
    sig=key(tl,[stamp(path(c)) for c in tl['video']+tl['audio']])
    tag=folder/'draft.txt'
    if not tag.exists() or tag.read_text()!=sig or not (folder/'clean.mp4').exists():
        for role in ['game','music']:
            clips=[a for a in tl['audio'] if a['track']==role]
            if clips:mix(dict(tl,audio=clips),folder/(role+'.wav'),normalize=False)
        compose(tl,[1080,1920,30,17],None,folder/'clean.mp4')
        tag.write_text(sig)
    subprocess.run([ROOT/'environments/draft/Scripts/python.exe',ROOT/'adapters/draft.py'],check=True)
