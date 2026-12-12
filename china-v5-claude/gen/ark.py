"""Volcano Engine Ark: Seedream stills and Seedance image-to-video.
Reads the key from ARK_API_KEY; inject it from a secret manager so it stays out of files and shell history:
  python3 gen/ark.py image <jobs.json> <out_dir> [name ...]
  python3 gen/ark.py video <jobs.json> <out_dir> [name ...]
jobs.json maps name -> {"prompt": ..., "size": "2560x1440"} for images,
or name -> {"prompt": ..., "image": first-frame path, "duration": 4, "resolution": "1080p"} for videos.
Each result gets a <name>.json next to it with the model, usage and seed (never the key)."""
import base64,json,os,sys,time,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
BASE='https://ark.cn-beijing.volces.com/api/v3'
IMAGE_MODEL='doubao-seedream-5-0-pro-260628'
VIDEO_MODEL='doubao-seedance-2-5-260628'
def call(method,url,body=None,timeout=300):
    req=urllib.request.Request(url,method=method,data=None if body is None else json.dumps(body).encode(),
        headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['ARK_API_KEY'].strip()})
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{e.code} {e.read().decode()[:400]}') from None
def fetch(url,path):
    with urllib.request.urlopen(url,timeout=300) as r:Path(path).write_bytes(r.read())
def data_url(p):
    ext=Path(p).suffix.lower().lstrip('.').replace('jpg','jpeg')
    return f'data:image/{ext};base64,'+base64.b64encode(Path(p).read_bytes()).decode()
def image(name,job,out):
    dst=out/f'{name}.png'
    if dst.exists():return f'skip {name}'
    body=dict(model=IMAGE_MODEL,prompt=job['prompt'],size=job.get('size','2560x1440'),output_format='png',response_format='url',watermark=False)
    if job.get('image'):body['image']=data_url(job['image'])
    r=call('POST',BASE+'/images/generations',body)
    fetch(r['data'][0]['url'],dst)
    (out/f'{name}.json').write_text(json.dumps(dict(job,model=r.get('model'),size_out=r['data'][0].get('size'),usage=r.get('usage')),ensure_ascii=False,indent=1))
    return f'OK {name} {r["data"][0].get("size")}'
def video(name,job,out):
    dst=out/f'{name}.mp4'
    if dst.exists():return f'skip {name}'
    content=[dict(type='text',text=job['prompt']),dict(type='image_url',image_url=dict(url=data_url(job['image'])),**({'role':'first_frame'} if job.get('last') else {}))]
    if job.get('last'):content.append(dict(type='image_url',image_url=dict(url=data_url(job['last'])),role='last_frame'))
    body=dict(model=job.get('model',VIDEO_MODEL),content=content,resolution=job.get('resolution','1080p'),ratio='adaptive',
              duration=job.get('duration',4),generate_audio=False,watermark=False)
    task=call('POST',BASE+'/contents/generations/tasks',body)['id']
    t0=time.time()
    while True:
        time.sleep(10)
        r=call('GET',f'{BASE}/contents/generations/tasks/{task}')
        if r['status']=='succeeded':break
        if r['status'] in ('failed','cancelled','expired'):return f'FAIL {name} {r["status"]} {json.dumps(r.get("error"))[:300]}'
        if time.time()-t0>1800:return f'FAIL {name} timeout'
    fetch(r['content']['video_url'],dst)
    (out/f'{name}.json').write_text(json.dumps(dict(job,task=task,model=r.get('model'),resolution=r.get('resolution'),duration=r.get('duration'),
        seed=r.get('seed'),fps=r.get('framespersecond'),usage=r.get('usage'),seconds=round(time.time()-t0)),ensure_ascii=False,indent=1))
    return f'OK {name} {r.get("usage")} {round(time.time()-t0)}s'
if __name__=='__main__':
    kind,jobs,out=sys.argv[1],json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
    names=sys.argv[4:] or list(jobs)
    fn=image if kind=='image' else video
    def run(n):
        try:return fn(n,jobs[n],out)
        except Exception as e:return f'FAIL {n} {e}'
    with ThreadPoolExecutor(6 if kind=='image' else 4) as ex:
        for msg in ex.map(run,names):print(msg,flush=True)
