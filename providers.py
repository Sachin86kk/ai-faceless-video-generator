"""Optional self-hosted neural speech and ComfyUI video adapters."""
import os, json, shutil, subprocess, time, urllib.request, urllib.parse
from pathlib import Path

def neural_available():
    return bool(shutil.which("piper") and os.getenv("PIPER_MODELS"))

def gpu_available():
    return bool(os.getenv("COMFY_URL") and os.getenv("COMFY_WORKFLOW") and os.getenv("COMFY_VIDEO_NODE"))

def narrate(text, options, output):
    model=json.loads(os.environ["PIPER_MODELS"]).get(options["language"]+":"+options["voice"])
    if not model or not Path(model).is_file():
        raise ValueError("No neural model installed for this voice.")
    subprocess.run(["piper","--model",model,"--output_file",str(output)],input=text.encode(),check=True,timeout=90)

def request(path, data=None, timeout=30):
    headers={"Content-Type":"application/json"}
    if os.getenv("COMFY_TOKEN"): headers["Authorization"]="Bearer "+os.environ["COMFY_TOKEN"]
    return urllib.request.urlopen(urllib.request.Request(os.environ["COMFY_URL"].rstrip("/")+path,
        data=json.dumps(data).encode() if data is not None else None,headers=headers),timeout=timeout)

def substitute(value, mapping):
    if isinstance(value,dict): return {k:substitute(v,mapping) for k,v in value.items()}
    if isinstance(value,list): return [substitute(v,mapping) for v in value]
    if isinstance(value,str):
        if value in mapping: return mapping[value]
        for key,item in mapping.items(): value=value.replace(key,str(item))
    return value

def generate_clip(scene, options, path):
    template=json.loads(Path(os.environ["COMFY_WORKFLOW"]).read_text())
    prompt="Original cartoon animation, consistent young explorer with short dark hair, orange shirt and blue trousers. Style: "+options["style"]+". Setting: "+scene["theme"]+". Illustrate: "+scene["text"]
    graph=substitute(template,{"__PROMPT__":prompt,"__SEED__":123456})
    with request("/prompt",{"prompt":graph}) as response: pid=json.loads(response.read(1000000))["prompt_id"]
    deadline=time.monotonic()+600
    while time.monotonic()<deadline:
        with request("/history/"+urllib.parse.quote(pid,safe="")) as response: job=json.loads(response.read(2000000)).get(pid)
        if job:
            node=job.get("outputs",{}).get(os.environ["COMFY_VIDEO_NODE"],{})
            for item in node.get("gifs",[])+node.get("videos",[])+node.get("images",[]):
                if Path(item.get("filename","")).suffix.lower() not in (".mp4",".webm",".mov",".gif"): continue
                query=urllib.parse.urlencode({k:item.get(k,"") for k in ("filename","subfolder","type")})
                with request("/view?"+query,timeout=90) as response,open(path,"wb") as out:
                    total=0
                    while True:
                        chunk=response.read(65536)
                        if not chunk: break
                        total+=len(chunk)
                        if total>100*1024*1024: raise ValueError("GPU clip exceeds 100 MB.")
                        out.write(chunk)
                return
            raise ValueError("GPU workflow has no supported video output.")
        time.sleep(3)
    raise ValueError("GPU video generation timed out.")

def clip_frames(path,w,h,fps,count):
    proc=subprocess.Popen(["ffmpeg","-nostdin","-loglevel","error","-stream_loop","-1","-i",str(path),
        "-vf",f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}",
        "-frames:v",str(count),"-threads","1","-f","rawvideo","-pix_fmt","rgb24","pipe:1"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        for _ in range(count):
            raw=proc.stdout.read(w*h*3)
            if len(raw)!=w*h*3: raise ValueError("GPU video decode failed.")
            yield raw
    finally:
        proc.stdout.close()
        if proc.poll() is None: proc.kill()
        proc.wait()
