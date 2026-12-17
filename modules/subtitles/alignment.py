import subprocess,json,wave
from core.cache_manager import ROOT,Path,key,read,save,stamp

def analyze(clip,task,text=''):
    folder,family={'align':('alignment','qwen3_forced_aligner'),'asr':('asr','qwen3_asr'),'sep':('audio','htdemucs')}[task]
    model=next((ROOT/'models'/folder).glob('*.gguf'))
    cache=Path('workspace/cache')/(key(stamp(model),stamp(clip),text)+'.json')
    if cache.exists():return read(cache)
    cmd=[ROOT/'tools/audio/audiocpp_cli.exe','--task',task,'--family',family,'--backend','vulkan','--device','0','--model',model,'--audio',clip]
    if task=='sep':
        dst=Path('generated/music')/cache.stem
        dst.mkdir(exist_ok=True)
        subprocess.run(cmd+['--out-dir',dst],check=True)
        return list(map(str,dst.glob('*.wav')))
    if text:cmd+=['--text',text]
    result=subprocess.run(cmd+['--language','Chinese'],capture_output=True,check=True,timeout=150)
    lines=(result.stdout+result.stderr).decode('utf8',errors='replace').splitlines()
    field='word_timestamps=' if task=='align' else 'text_output='
    raw=next(line[len(field):] for line in lines if line.startswith(field))
    answer=json.loads(raw) if task=='align' else raw
    save(cache,answer)
    return answer

def align(tl):
    voices=[a for a in tl['audio'] if a['track']=='voice']
    for a,s in zip(voices,tl['subtitles'],strict=True):
        with wave.open(a['asset']) as w:rate=w.getframerate()
        words=analyze(a['asset'],'align',s['text'])
        times=[dict(text=x['word'],start=a['start']+x['start_sample']/rate,end=min(s['end'],a['start']+x['end_sample']/rate)) for x in words]
        if times and all(w['end']>=w['start'] for w in times):
            s['words']=times
            s['start']=max(s['start'],times[0]['start']-.08)
            s['end']=min(s['end'],times[-1]['end']+.16)
    save('generated/subtitles/aligned.json',tl['subtitles'])
    save('planning/timeline.json',tl)
