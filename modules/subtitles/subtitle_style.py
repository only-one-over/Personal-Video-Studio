from pathlib import Path


def clock(t, ass=False):
    s, f = divmod(round(t * (100 if ass else 1000)), 100 if ass else 1000)
    h, r = divmod(s, 3600)
    return f"{h:02}:{r // 60:02}:{r % 60:02}" + (f".{f:02}" if ass else f",{f:03}")


def export(tl):
    style = tl["style"]
    ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
"""
    for name, size, color, align, y in [
        ("Title", style["title_size"], "&H007ED8FF", 8, 194),
        ("Sub", style["size"], "&H00FFFFFF", 2, 389),
    ]:
        ass += f"Style: {name},{style['font']},{size},{color},&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,2,1,{align},50,50,{y},1\n"
    ass += "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"

    def event(a, b, name, text):
        text = text.replace("{", "").replace("}", "").replace("\n", " ")
        return f"Dialogue: 0,{clock(a, True)},{clock(b, True)},{name},,0,0,0,,{{\\fad(75,75)}}{text}\n"

    ass += event(0, tl["duration"], "Title", tl["title"])
    srt = ""
    for i, s in enumerate(tl["subtitles"], 1):
        ass += event(s["start"], s["end"], "Sub", s["text"])
        srt += f"{i}\n{clock(s['start'])} --> {clock(s['end'])}\n{s['text']}\n\n"
    Path("generated/subtitles/main.ass").write_text(ass, encoding="utf8")
    Path("output/subtitles/main.srt").write_text(srt, encoding="utf-8-sig")
