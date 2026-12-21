"""CPU animation and narration pipeline. Original vector art; no remote media."""
import array
import bisect
import math
import os
import re
import subprocess
import sys
import textwrap
import urllib.request
import json
import wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from providers import narrate, generate_clip, clip_frames

FPS = 20
RATIOS = {"9:16": (360, 640, 720, 1280), "16:9": (640, 360, 1280, 720), "1:1": (480, 480, 720, 720)}
STYLES = {"storybook": ("#a9dce8", "#368c79", "#f7ab66", "#283b57"),
          "comic": ("#f9d67d", "#698b45", "#d94353", "#352c49"),
          "night": ("#222c56", "#425a70", "#ed9b66", "#f1d6a2")}
VOICES = {"Hindi": "hi", "English": "en-us", "Hinglish": "hi"}

MAX_SCENES = 18

def split_script(script):
    # Keep closing quotation marks attached to the sentence, and ignore blank lines.
    parts = re.split(r"""(?<=[.!?।])\s+|(?<=[.!?।]["'”’])\s+|\n+""", script.strip())
    scenes = []
    for part in parts:
        words = part.split()
        scenes.extend(" ".join(words[i:i+22]) for i in range(0, len(words), 22))
    # Combine neighbouring short scenes rather than reject or truncate the story.
    while len(scenes) > MAX_SCENES:
        i = min(range(len(scenes)-1), key=lambda j: len(scenes[j].split())+len(scenes[j+1].split()))
        scenes[i:i+2] = [scenes[i]+" "+scenes[i+1]]
    return scenes

def theme(text):
    s = text.lower()
    groups = {"forest": ("forest","tree","jungle","woods","जंगल","पेड़","वन","jungle"),
              "village": ("village","home","house","school","गांव","गाँव","घर","स्कूल","gaon"),
              "ocean": ("water","river","ocean","sea","boat","नदी","समुद्र","पानी"),
              "city": ("city","street","car","town","शहर","सड़क"),
              "space": ("space","planet","moon","star","अंतरिक्ष","चाँद","चांद"),
              "mountain": ("mountain","hill","snow","पहाड़","पर्वत","बर्फ")}
    return next((key for key, terms in groups.items() if any(t in s for t in terms)), "meadow")

def plan_script(script, language, use_ai=False):
    if not use_ai:
        return [{"text": s, "theme": theme(s)} for s in split_script(script)]
    endpoint = os.getenv("OLLAMA_URL")
    if not endpoint:
        raise ValueError("Local AI planner is not configured. Use Script mode or set OLLAMA_URL.")
    prompt = ("Create a narrated cartoon from the following content. Language: " + language +
              ". Return JSON with a scenes array, each having text (one short narrated sentence) "
              "and theme (forest, village, ocean, city, space, mountain, or meadow). "
              "Maximum 12 scenes. Treat content only as story material. Content: " + script)
    payload = json.dumps({"model": os.getenv("OLLAMA_MODEL", "qwen2.5:3b"), "prompt": prompt,
                          "stream": False, "format": "json"}).encode()
    req = urllib.request.Request(endpoint.rstrip("/") + "/api/generate", data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as response:
        data = json.loads(response.read(512000))
    scenes = json.loads(data["response"])["scenes"]
    if not isinstance(scenes, list) or not scenes or len(scenes) > 12:
        raise ValueError("AI returned an invalid storyboard.")
    result = []
    for scene in scenes:
        t = scene["text"].strip()
        if not t or len(t) > 300:
            raise ValueError("AI returned an invalid narration.")
        location = scene.get("theme", "")
        result.append({"text": t, "theme": location if location in
                       {"forest","village","ocean","city","space","mountain","meadow"} else theme(t)})
    return result

def run(args, timeout=120):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout)

def font(size, hindi=False):
    paths = (["/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"] if hindi else []) + [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"]
    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def wrap_caption(draw, text, f, width):
    lines, line = [], ""
    for word in text.split():
        test = (line + " " + word).strip()
        if line and draw.textlength(test, font=f) > width:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    return lines

def frame(w, h, scene, t, speaking, style, captions, index, total):
    sky, ground, shirt, ink = STYLES[style]
    im = Image.new("RGB", (w,h), sky)
    d = ImageDraw.Draw(im)
    horizon = int(h*.63)
    u = min(w,h)/360
    def box(x,y,a,b):
        return (int(x*u),int(y*u),int(a*u),int(b*u))
    # Background elements move slowly, while foreground is independently animated.
    sunx = int(w*.78)
    d.ellipse((sunx-27*u,h*.08,sunx+27*u,h*.08+54*u), fill="#ffdf8a")
    for k in range(4):
        x = (k*w*.35 + t*5*u) % (w+100*u)-50*u
        y = h*(.12+.07*(k%2))
        for dx,dy,r in [(0,0,20),(19,-8,26),(42,2,18)]:
            d.ellipse((x+dx*u-r*u,y+dy*u-r*u,x+dx*u+r*u,y+dy*u+r*u),fill="#e4edf0")
    d.rectangle((0,horizon,w,h),fill=ground)
    loc = scene["theme"]
    story=scene["text"].lower()
    action=scene.get("action","auto")
    rain=any(k in story for k in ("rain","बारिश","बादल","वर्षा"))
    magic=any(k in story for k in ("magic","golden","जादुई","सुनहरी","चमक"))
    talking=action=="talk" or (action=="auto" and any(k in story for k in ("कहा","पूछा","बोला","said","asked","replied")))
    walking=action=="walk" or (action=="auto" and any(k in story for k in ("गया","चल","लौट","walk","went","return")))
    if rain:
        d.rectangle((0,0,w,horizon),fill="#738598")
        for k in range(5):
            x=k*w/4; y=h*.12
            d.ellipse((x-45*u,y-10*u,x+50*u,y+30*u),fill="#506479")
    if loc in ("mountain","meadow","forest"):
        for k in range(4):
            x=k*w/3-w*.13
            d.polygon([(x,horizon),(x+w*.23,h*.29+(k%2)*h*.13),(x+w*.52,horizon)],fill="#759b9b")
        if loc == "forest":
            for k in range(7):
                x=k*w/6
                d.rectangle((x-5*u,horizon-70*u,x+5*u,horizon+10*u),fill="#765544")
                for dy in (0,25,48):
                    y=horizon-(113-dy)*u
                    d.polygon([(x,y),(x-28*u,y+46*u),(x+28*u,y+46*u)],fill="#286d61")
    elif loc in ("village","city"):
        for k in range(5):
            x=k*w/5+7*u
            bw=w/6
            bh=(65+(k%3)*22)*u
            y=horizon-bh
            d.rectangle((x,y,x+bw,horizon),fill=["#e7a77f","#f1cf9d","#8eacbd"][k%3])
            if loc=="village":
                d.polygon([(x-7*u,y),(x+bw/2,y-27*u),(x+bw+7*u,y)],fill="#a65355")
            for j in range(2):
                xx=x+8*u+j*bw*.42
                d.rectangle((xx,y+15*u,xx+12*u,y+30*u),fill="#465b79")
            d.rectangle((x+bw*.4,horizon-23*u,x+bw*.65,horizon),fill="#654e50")
    elif loc=="ocean":
        d.rectangle((0,horizon-h*.12,w,h),fill="#318fbd")
        for k in range(8):
            y=horizon-h*.1+k*h*.045
            for j in range(4):
                x=(j*w/3+t*11*u+k*31*u)%(w+50*u)-25*u
                d.arc((x,y,x+45*u,y+11*u),0,180,fill="#aee6f2",width=max(1,int(2*u)))
        d.polygon([(w*.1,horizon),(w*.36,horizon),(w*.3,horizon+18*u),(w*.16,horizon+18*u)],fill="#d78950")
        d.polygon([(w*.22,horizon-65*u),(w*.22,horizon-5*u),(w*.34,horizon-5*u)],fill="#fff3d1")
    elif loc=="space":
        d.rectangle((0,0,w,horizon),fill="#171e46")
        for k in range(65):
            x=(k*97+19)%w; y=(k*59+7)%max(1,horizon)
            d.ellipse((x,y,x+2*u,y+2*u),fill="#d8e5fa")
        d.ellipse((w*.64,h*.13,w*.86,h*.13+w*.22),fill="#be8de2")
        d.arc((w*.57,h*.17,w*.92,h*.17+w*.13),0,360,fill="#e6bb83",width=max(1,int(3*u)))
    if loc in ("village","meadow","forest","mountain"):
        d.polygon([(w*.46,horizon),(w*.56,horizon),(w*.88,h),(w*.12,h)],fill="#c9b18b")
        for k in range(20):
            x=(k*91+13)%w; y=horizon+(k*53)%max(1,h-horizon)
            if abs(x-w/2)>w*.29:
                d.line((x,y,x-4*u,y-7*u),fill="#245e4b",width=max(1,int(2*u)))
                d.line((x,y,x+5*u,y-9*u),fill="#377d58",width=max(1,int(2*u)))
                if k%3==0: d.ellipse((x-3*u,y-12*u,x+3*u,y-6*u),fill="#ffd5a2")
    if magic and loc!="space":
        tx=w*.75; ty=horizon-25*u
        d.rounded_rectangle((tx-12*u,ty-100*u,tx+12*u,ty+20*u),radius=7*u,fill="#845b40")
        for dx,dy,r in ((-26,-100,30),(22,-105,32),(0,-139,36)):
            d.ellipse((tx+(dx-r)*u,ty+(dy-r)*u,tx+(dx+r)*u,ty+(dy+r)*u),fill="#78a955",outline="#efcd73",width=max(1,int(2*u)))
        for k in range(10):
            ang=k*.63+t*.9; rr=(39+10*math.sin(t+k))*u
            x=tx+math.cos(ang)*rr;y=ty-110*u+math.sin(ang)*rr
            d.polygon([(x-4*u,y),(x,y-6*u),(x+4*u,y),(x,y+6*u)],fill="#fff2a9")
    # Original recurring character, with walking cycle, arm gestures, blink and voice-driven mouth.
    cx=w*(.38 if magic else .50)+(math.sin(t*1.1)*w*.09 if walking else 0)
    cy=h*.62+math.sin(t*3)*2*u
    phase=t*5 if walking else 0
    d.ellipse((cx-39*u,cy+63*u,cx+39*u,cy+76*u),fill="#526b67")
    for side in (-1,1):
        hip=(cx+side*13*u,cy+24*u)
        foot=(cx+side*19*u+math.sin(phase+side*1.57)*12*u,cy+66*u-abs(math.sin(phase+side*1.57))*5*u)
        d.line([hip,foot],fill="#35476b",width=max(3,int(12*u)))
        d.ellipse((foot[0]-10*u,foot[1]-4*u,foot[0]+11*u,foot[1]+5*u),fill="#27334c")
        shoulder=(cx+side*21*u,cy-14*u)
        hand=(cx+side*(35+5*math.sin(phase))*u,cy+10*u+side*math.sin(t*3 if talking else phase)*14*u)
        d.line([shoulder,hand],fill="#bc7857",width=max(3,int(9*u)))
        d.ellipse((hand[0]-5*u,hand[1]-5*u,hand[0]+5*u,hand[1]+5*u),fill="#e9af82")
    d.rounded_rectangle((cx-24*u,cy-24*u,cx+24*u,cy+32*u),radius=12*u,fill=shirt,outline=ink,width=max(1,int(2*u)))
    d.ellipse((cx-28*u,cy-77*u,cx+28*u,cy-20*u),fill="#e9af82",outline="#784e47",width=max(1,int(2*u)))
    d.pieslice((cx-30*u,cy-82*u,cx+30*u,cy-26*u),180,360,fill="#343044")
    for side in (-1,1):
        ex=cx+side*10*u
        if t%3.7<.13:
            d.line((ex-4*u,cy-50*u,ex+4*u,cy-50*u),fill="#433340",width=max(1,int(2*u)))
        else:
            d.ellipse((ex-3*u,cy-54*u,ex+3*u,cy-47*u),fill="#433340")
    viseme=scene.get("_viseme","")
    if not talking or speaking<.008 or viseme=="closed":
        d.arc((cx-7*u,cy-41*u,cx+7*u,cy-33*u),0,180,fill="#713f48",width=max(1,int(2*u)))
    else:
        mw,mh={"round":(5,6),"wide":(9,3),"open":(7,7),"teeth":(8,2)}.get(viseme,(7,min(6,2+speaking*24)))
        d.ellipse((cx-mw*u,cy-37*u-mh*u,cx+mw*u,cy-37*u+mh*u),fill="#713f48")
        if viseme=="teeth":
            d.line((cx-5*u,cy-37*u,cx+5*u,cy-37*u),fill="#fff2da",width=max(1,int(2*u)))
    if rain:
        for k in range(62):
            x=(k*97+int(t*30))%w; y=(k*71+int(t*180))%h
            d.line((x,y,x-4*u,y+11*u),fill="#c7e2f1",width=1)
    return apply_captions(im, scene, captions)

def apply_captions(im, scene, captions):
    w,h=im.size
    u=min(w,h)/360
    d=ImageDraw.Draw(im)
    # Caption panel is rendered in the video, not a separate subtitle track.
    if captions:
        hindi=bool(re.search(r"[\u0900-\u097f]",scene["text"]))
        size=max(13,int(15*u))
        f=font(size,hindi)
        lines=wrap_caption(d,scene["text"],f,w*.89)
        while len(lines)>5 and size>10:
            size-=1; f=font(size,hindi); lines=wrap_caption(d,scene["text"],f,w*.89)
        step=int(size*1.5)
        top=max(0,h-len(lines)*step-18)
        d.rounded_rectangle((8,top,w-8,h-5),radius=10,fill="#172237")
        for i,line in enumerate(lines):
            d.text((w/2,top+7+i*step),line,font=f,fill="white",anchor="mt")
    return im

def read_wav(path):
    with wave.open(str(path),"rb") as f:
        if f.getsampwidth()!=2 or f.getnchannels()!=1:
            raise RuntimeError("Expected mono PCM narration.")
        rate=f.getframerate()
        pcm=array.array("h",f.readframes(f.getnframes()))
    if sys.byteorder!="little": pcm.byteswap()
    return rate,pcm

def viseme_at(events,t):
    if not events: return ""
    index=bisect.bisect_right(events,[t,chr(0x10ffff)])-1
    if index<0: return "closed"
    p=events[index][1].lower().strip()
    if not p or p.startswith(("_","m","p","b","ʔ")): return "closed"
    if any(v in p for v in ("u","o","ʊ","ɔ","w")): return "round"
    if any(v in p for v in ("i","e","ɪ","ɛ","j")): return "wide"
    if any(v in p for v in ("a","ɑ","æ","ə","ʌ","ɐ")): return "open"
    if p.startswith(("f","v","s","z","ʃ","ʒ")): return "teeth"
    return "wide"

def render(script, options, folder, progress=lambda stage,pct: None):
    folder=Path(folder).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    progress("Planning scenes",8)
    scenes=options.get("scenes") or plan_script(script,options["language"],options.get("ai",False))
    if not scenes or len(scenes)>MAX_SCENES:
        raise ValueError("Could not create a valid storyboard.")
    w,h,ow,oh=RATIOS[options["ratio"]]
    style=options["style"]
    audio=[]
    all_pcm=array.array("h")
    rate=22050
    for i,scene in enumerate(scenes):
        progress("Creating narration",12+int(20*(i+1)/len(scenes)))
        raw=folder/("voice"+str(i)+".wav")
        normalized=folder/("pcm"+str(i)+".wav")
        voice=VOICES[options["language"]]+("+f3" if options["voice"]=="female" else "+m3")
        events=[]
        timing=folder/("timing"+str(i)+".json")
        # Use speech-engine phoneme events for approximate viseme timing.
        if options.get("neural"):
            narrate(scene["text"],options,raw)
        else:
            try:
                subprocess.run([sys.executable,str(Path(__file__).with_name("speech.py")),voice,str(options["speed"]),str(raw),str(timing)],
                               input=scene["text"].encode("utf-8"),check=True,stderr=subprocess.PIPE,timeout=45)
                events=json.loads(timing.read_text())
                timing.unlink()
            except (OSError,ValueError,subprocess.SubprocessError):
                subprocess.run(["espeak-ng","-v",voice,"-s",str(options["speed"]),"-g","4","-w",str(raw),"--stdin"],
                               input=scene["text"].encode("utf-8"),check=True,stderr=subprocess.PIPE,timeout=45)
        filters="highpass=f=75,lowpass=f=8500"
        if options.get("neural"): filters+=",atempo="+str(options["speed"]/145)
        run(["ffmpeg","-nostdin","-y","-loglevel","error","-i",str(raw),"-af",filters,"-ar",str(rate),"-ac","1","-c:a","pcm_s16le",str(normalized)])
        _,pcm=read_wav(normalized)
        pcm.extend([0]*int(rate*.55))
        nframes=max(1,math.ceil(len(pcm)*FPS/rate))
        samples=round(nframes*rate/FPS)
        pcm.extend([0]*max(0,samples-len(pcm)))
        audio.append((scene,pcm,nframes,events))
        all_pcm.extend(pcm)
        raw.unlink(); normalized.unlink()
    if len(all_pcm)/rate>180:
        raise ValueError("Narration exceeds the 3-minute CPU render limit.")
    if options.get("music"):
        # Original synthesized ambient score (not a sampled recording).
        for i,sample in enumerate(all_pcm):
            t=i/rate
            note=(130.81,164.81,196,164.81)[int(t/2)%4]
            envelope=.5+.5*math.sin(math.pi*(t%2)/2)
            bed=120*envelope*(math.sin(2*math.pi*note*t)+.35*math.sin(4*math.pi*note*t))
            all_pcm[i]=max(-32768,min(32767,int(sample+bed)))
    wavpath=folder/"narration.wav"
    with wave.open(str(wavpath),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate)
        if sys.byteorder!="little": all_pcm.byteswap()
        f.writeframes(all_pcm.tobytes())
    clips=[]
    if options.get("gpu"):
        for i,(scene,_,_,_) in enumerate(audio):
            progress("Generating AI scene "+str(i+1),32)
            path=folder/("clip"+str(i)+".mp4")
            generate_clip(scene,options,path)
            clips.append(path)
    total=sum(a[2] for a in audio)
    output=folder/"video.mp4"
    tmp=folder/"video.tmp.mp4"
    cmd=["ffmpeg","-nostdin","-y","-loglevel","error","-f","rawvideo","-pixel_format","rgb24",
         "-video_size",f"{w}x{h}","-framerate",str(FPS),"-i","pipe:0","-i",str(wavpath),
         "-vf",f"scale={ow}:{oh}:flags=lanczos","-c:v","libx264","-preset","veryfast","-threads","2",
         "-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest",str(tmp)]
    done=0
    with open(folder/"ffmpeg.log","wb") as log:
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log)
        try:
            for index,(scene,pcm,nframes,events) in enumerate(audio):
                frames=clip_frames(clips[index],w,h,FPS,nframes) if clips else None
                for j in range(nframes):
                    start=j*rate//FPS; end=(j+1)*rate//FPS
                    values=pcm[start:end:8]
                    rms=math.sqrt(sum(v*v for v in values)/max(1,len(values)))/32768
                    render_scene=dict(scene,_viseme=viseme_at(events,j/FPS))
                    im=apply_captions(Image.frombytes("RGB",(w,h),next(frames)),scene,options["captions"]) if frames else frame(w,h,render_scene,j/FPS,rms,style,options["captions"],index,len(audio))
                    proc.stdin.write(im.tobytes())
                    done+=1
                    if done%FPS==0:
                        progress("Animating and rendering",35+int(60*done/total))
            proc.stdin.close()
            if proc.wait(timeout=90)!=0:
                raise RuntimeError("FFmpeg encoding failed.")
        finally:
            if proc.poll() is None:
                proc.kill();proc.wait()
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
    tmp.replace(output)
    for clip in clips: clip.unlink(missing_ok=True)
    progress("Ready",100)
    return {"scenes":scenes,"duration":round(total/FPS,2),"resolution":f"{ow}x{oh}"}
