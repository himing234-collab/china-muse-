"""One Lyria 3 Pro generation through OpenRouter. The key comes from the environment
(OPENROUTER_API_KEY); it is never printed or stored.
Usage: python3 -I lyria_request.py <prompt.txt> <out_stem> [seed]
Every call is appended to ledger.jsonl with its billed cost; refuses to run past the budget."""
import base64, json, os, sys, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
here=Path(__file__).resolve().parent
BUDGET_USD=2.32            # $2.00 spent by 2026-12-01 00:50 + 8 Lyria clips ($0.32) approved 2026-12-01 00:5x for Peking opera voice with jinghu (cumulative)
# --clip: Lyria 3 clip (30 s WAV, $0.04) instead of Pro;  --out DIR: where the take goes (default gen/)
args=[a for a in sys.argv[1:] if not a.startswith('--')]; clip='--clip' in sys.argv
outdir=Path(sys.argv[sys.argv.index('--out')+1]) if '--out' in sys.argv else here/'gen'
if '--out' in sys.argv: args.remove(str(outdir)) if str(outdir) in args else None
PRICE=0.04 if clip else 0.08
ledger=here/'ledger.jsonl'
spent=sum(json.loads(l).get('cost',PRICE) for l in ledger.read_text().splitlines() if l.strip()) if ledger.exists() else 0.0
if spent+PRICE>BUDGET_USD+1e-9: sys.exit(f'budget stop: spent ${spent:.2f}, next call would pass ${BUDGET_USD:.2f}')
prompt_file=Path(args[0]); stem=args[1]; seed=int(args[2]) if len(args)>2 else None
prompt=prompt_file.read_text().strip()
body=dict(model='google/lyria-3-clip-preview' if clip else 'google/lyria-3-pro-preview',modalities=['audio','text'],messages=[dict(role='user',content=prompt)],stream=True)
if clip: body['audio']={'format':'wav'}
if seed is not None: body['seed']=seed
req=Request('https://openrouter.ai/api/v1/chat/completions',json.dumps(body).encode(),
            {'Authorization':'Bearer '+os.environ['OPENROUTER_API_KEY'],'Content-Type':'application/json'})
t0=time.time(); parts=[]; text=[]; usage=None; gid=None
try:
    with urlopen(req,timeout=600) as f:
        for line in f:
            if not line.startswith(b'data:'): continue
            raw=line[5:].strip()
            if raw==b'[DONE]': break
            r=json.loads(raw); gid=r.get('id',gid)
            if 'error' in r: raise RuntimeError(str(r['error'])[:400])
            for ch in r.get('choices',[]):
                d=ch.get('delta',{})
                a=d.get('audio') or {}
                if a.get('data'): parts.append(a['data'])
                if d.get('content'): text.append(d['content'])
            usage=r.get('usage') or usage
except HTTPError as e:
    sys.exit(f'HTTP {e.code}: '+e.read().decode()[:800])
cost=float((usage or {}).get('cost',PRICE))
with ledger.open('a') as L:
    L.write(json.dumps(dict(model=body['model'],stem=stem,prompt=prompt_file.name,seed=seed,id=gid,cost=cost,seconds=round(time.time()-t0,1),got_audio=bool(parts)))+'\n')
if not parts: sys.exit('no audio returned')
blob=b''.join(base64.b64decode(p) for p in parts) if any('=' in p for p in parts[:-1]) else base64.b64decode(''.join(parts))   # some providers pad every packet
ext='mp3' if blob[:3]==b'ID3' or blob[:2] in (b'\xff\xfb',b'\xff\xf3',b'\xff\xf2') else 'wav' if blob[:4]==b'RIFF' else 'bin'
out=outdir/f'{stem}.{ext}'; out.write_bytes(blob)
(outdir/f'{stem}.txt').write_text(''.join(text))
print(f'{stem}: {len(blob)} bytes -> {out.name}, {time.time()-t0:.0f} s, cost ${cost:.2f}, ledger total ${spent+cost:.2f}')
