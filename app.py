import hmac
import os
import shutil
import threading
import time
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, abort, jsonify, render_template, request, send_file
from engine import render, split_script, plan_script, STYLES, RATIOS, VOICES
from providers import neural_available, gpu_available

app=Flask(__name__)
app.config["MAX_CONTENT_LENGTH"]=24*1024
ROOT=Path(os.getenv("RENDER_DIR","renders")).resolve()
ROOT.mkdir(parents=True,exist_ok=True)
JOBS={}
LOCK=threading.Lock()
EXEC=ThreadPoolExecutor(max_workers=1)
TOKEN=os.getenv("STUDIO_PASSWORD","")
MAX_ACTIVE=3

@app.before_request
def protect():
    if TOKEN and request.path!="/health":
        auth=request.authorization
        if not auth or auth.type!="basic" or not hmac.compare_digest(auth.password or "",TOKEN):
            return ("Studio login required",401,{"WWW-Authenticate":'Basic realm="ToonForge Studio"'})
    if request.method=="POST" and not request.is_json:
        return jsonify(error="JSON request required."),415

@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Cache-Control"]="no-store"
    return response

@app.get("/")
def home():
    return render_template("index.html",ai=bool(os.getenv("OLLAMA_URL")),neural=neural_available(),gpu=gpu_available())

@app.get("/health")
def health():
    ready=all(shutil.which(name) for name in ("ffmpeg","espeak-ng"))
    return jsonify(status="ok" if ready else "missing dependencies",engine="cpu-vector"),200 if ready else 503

def sweep():
    now=time.time()
    for job_id,job in list(JOBS.items()):
        if job["state"] in ("ready","failed") and now-job["updated"]>3600:
            shutil.rmtree(ROOT/job_id,ignore_errors=True)
            del JOBS[job_id]

def update(job_id,**fields):
    with LOCK:
        JOBS[job_id].update(fields,updated=time.time())

def work(job_id,script,options):
    try:
        update(job_id,state="running")
        result=render(script,options,ROOT/job_id,lambda s,p:update(job_id,stage=s,progress=min(p,99)))
        update(job_id,state="ready",stage="Video ready",progress=100,result=result)
    except Exception as exc:
        app.logger.exception("Render failed for %s",job_id)
        shutil.rmtree(ROOT/job_id,ignore_errors=True)
        msg=str(exc) if isinstance(exc,ValueError) else "Rendering failed. Check server logs and installed dependencies."
        update(job_id,state="failed",stage="Failed",error=msg)

@app.post("/api/storyboard")
def storyboard():
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or not isinstance(data.get("script"),str) or not 1<=len(data["script"].strip())<=2200:
        return jsonify(error="Enter 1–2200 characters of story content."),400
    return jsonify(scenes=plan_script(data["script"],"Hindi",False))

@app.post("/api/jobs")
def create():
    data=request.get_json(silent=True)
    if not isinstance(data,dict):
        return jsonify(error="Invalid JSON."),400
    script=data.get("script")
    if not isinstance(script,str) or not script.strip() or len(script)>2200:
        return jsonify(error="Enter 1–2200 characters of story content."),400
    options={k:data.get(k,v) for k,v in {"language":"Hindi","ratio":"9:16","style":"storybook",
            "voice":"female","speed":115,"captions":True,"music":True,"ai":False,"neural":False,"gpu":False}.items()}
    for key,allowed in {"language":VOICES,"ratio":RATIOS,"style":STYLES,"voice":("male","female")}.items():
        if not isinstance(options[key],str) or options[key] not in allowed:
            return jsonify(error="Invalid "+key),400
    if type(options["speed"]) is not int or not 85<=options["speed"]<=170:
        return jsonify(error="Voice speed must be 85–170."),400
    if any(type(options[k]) is not bool for k in ("captions","music","ai","neural","gpu")):
        return jsonify(error="Invalid toggle."),400
    edited=data.get("scenes")
    if edited is not None:
        if not isinstance(edited,list) or not 1<=len(edited)<=18:
            return jsonify(error="Invalid storyboard."),400
        clean=[]
        for s in edited:
            if not isinstance(s,dict) or not isinstance(s.get("text"),str) or not 1<=len(s["text"].strip())<=600 or s.get("theme") not in ("forest","village","ocean","city","space","mountain","meadow") or s.get("action","auto") not in ("auto","talk","walk","still"):
                return jsonify(error="Invalid scene."),400
            clean.append({"text":s["text"].strip(),"theme":s["theme"],"action":s.get("action","auto")})
        if sum(len(s["text"]) for s in clean)>2200:
            return jsonify(error="Storyboard exceeds 2200 characters."),400
        options["scenes"]=clean
    if options["neural"] and not neural_available():
        return jsonify(error="Neural voice worker is not configured."),400
    if options["gpu"] and not gpu_available():
        return jsonify(error="GPU video worker is not configured."),400
    if options["ai"] and not os.getenv("OLLAMA_URL"):
        return jsonify(error="AI planner is not configured."),400
    if not all(shutil.which(name) for name in ("ffmpeg","espeak-ng")):
        return jsonify(error="FFmpeg and eSpeak NG are required."),503
    with LOCK:
        sweep()
        if len(JOBS)>=30 or sum(j["state"] in ("queued","running") for j in JOBS.values())>=MAX_ACTIVE:
            return jsonify(error="Studio is busy. Try again later."),429
        job_id=uuid.uuid4().hex
        JOBS[job_id]={"state":"queued","stage":"Queued","progress":0,"updated":time.time()}
    EXEC.submit(work,job_id,script.strip(),options)
    return jsonify(id=job_id),202

@app.get("/api/jobs/<job_id>")
def status(job_id):
    with LOCK:
        job=JOBS.get(job_id)
        if job is None: abort(404)
        result={k:v for k,v in job.items() if k!="updated"}
    if result["state"]=="ready":
        result["video"]="/api/jobs/"+job_id+"/video"
    return jsonify(result)

@app.get("/api/jobs/<job_id>/video")
def video(job_id):
    with LOCK:
        job=JOBS.get(job_id)
        if not job or job["state"]!="ready": abort(404)
    return send_file(ROOT/job_id/"video.mp4",mimetype="video/mp4",conditional=True,
                     as_attachment=request.args.get("download")=="1",download_name="toonforge-video.mp4")

if __name__=="__main__":
    app.run(host="127.0.0.1",port=int(os.getenv("PORT","8000")),debug=False)
