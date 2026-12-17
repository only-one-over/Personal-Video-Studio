"""Run in the isolated pyJianYingDraft interpreter with project as cwd."""
import json,hashlib
from pathlib import Path
import pyJianYingDraft as d

root=Path(__file__).resolve().parents[1]
raw=Path('planning/timeline.json').read_bytes()
tl=json.loads(raw)
folder=Path('output/editable_project').resolve()
name='Studio-'+hashlib.sha256(raw).hexdigest()[:10]
if (folder/name/'draft_content.json').exists():
    print(folder/name)
    raise SystemExit
project=d.DraftFolder(str(folder)).create_draft(name,1080,1920,30)
def track(kind,name):
    return project.append_track(d.TrackSpec(kind,name))
def us(x):return round(x*1000000)
def span(a,b):return d.Timerange(us(a),us(b)-us(a))
video=track(d.TrackType.video,'画面')
plate=str(Path('workspace/composites/clean.mp4').resolve())
cuts=sorted({0,tl['duration'],*(a['start'] for a in tl['video'] if a['track']==0)})
for a,b in zip(cuts,cuts[1:]):
    project.add_segment(d.VideoSegment(plate,span(a,b),source_timerange=span(a,b),volume=0),video)
audio={}
for c in tl['audio']:
    src=str(((root if c.get('resource') else Path.cwd())/c['asset']).resolve())
    tag=c['track']
    if tag not in audio:audio[tag]=track(d.TrackType.audio,tag)
    a=c['start']
    b=a+(c['source_out']-c['source_in'])/c.get('speed',1)
    if tag=='game':
        src=str(Path('workspace/composites/game.wav').resolve())
        source=span(a,b)
    elif tag=='music':
        src=str(Path('workspace/composites/music.wav').resolve())
        source=span(a,b)
    else:source=span(c['source_in'],c['source_out'])
    project.add_segment(d.AudioSegment(src,span(a,b),source_timerange=source,volume=c['gain'] if tag not in ('game','music') else 1),audio[tag])
for label,entries,pos in [('字幕',tl['subtitles'],-.52),('标题',[dict(start=0,end=tl['duration'],text=tl['title'])],.75)]:
    ref=track(d.TrackType.text,label)
    for s in entries:
        if s['text']:project.add_segment(d.TextSegment(s['text'],span(s['start'],s['end']),style=d.TextStyle(size=5,bold=True,align=1,auto_wrapping=True),clip_settings=d.ClipSettings(transform_y=pos)),ref)
project.save()
print(folder/name)
