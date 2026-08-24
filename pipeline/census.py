import csv, json, os, socket, ssl, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
OUT="/tmp/AT/dkan/sub_census.jsonl"; RES="/tmp/AT/dkan/sub_resolved.jsonl"
UA="TesseractAcademy-OpenDataCensus/1.0 (research; fabio@thetesseractacademy.com)"
PREFIXES=["data","opendata","catalog","open","datacatalog"]
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
rows=list(csv.DictReader(open("/tmp/AT/dkan/dotgov.csv")))
cands=[(f"{p}.{r['Domain name']}", r) for r in rows for p in PREFIXES]
print(f"candidate hosts: {len(cands)}", flush=True)
done=set()
if os.path.exists(OUT):
    for l in open(OUT):
        try: done.add(json.loads(l)["host"])
        except Exception: pass
cands=[c for c in cands if c[0] not in done]
print(f"todo: {len(cands)}", flush=True)

def resolves(h):
    try: socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP); return True
    except Exception: return False

live=[]
with ThreadPoolExecutor(max_workers=100) as ex:
    futs={ex.submit(resolves,h):(h,r) for h,r in cands}
    n=0
    for fu in as_completed(futs):
        h,r=futs[fu]; n+=1
        if fu.result(): live.append((h,r))
        if n%10000==0: print(f"  dns {n}/{len(cands)} live={len(live)}", flush=True)
print(f"DNS pass done: {len(live)} live open-data hostnames", flush=True)
json.dump([h for h,_ in live], open(RES,"w"))

def probe(item):
    h,r=item
    rec={"host":h,"organization":r["Organization name"],"suborg":r["Suborganization name"],
         "domain_type":r["Domain type"],"state":r["State"]}
    try:
        req=urllib.request.Request(f"https://{h}/api/1/metastore/schemas",
              headers={"User-Agent":UA,"Accept":"application/json"})
        with urllib.request.urlopen(req, timeout=12, context=ctx) as resp:
            rec["http"]=resp.status; body=resp.read(300000)
            try:
                j=json.loads(body)
                rec["dkan"]= isinstance(j,dict) and ("dataset" in j or "catalog" in j)
                if rec["dkan"]: rec["schemas"]=sorted(j.keys())[:12]
            except Exception: rec["dkan"]=False
    except Exception as e:
        rec["http"]=getattr(e,"code",None); rec["dkan"]=False; rec["err"]=type(e).__name__
    return rec

hits=0; n=0
with ThreadPoolExecutor(max_workers=40) as ex, open(OUT,"a") as f:
    futs=[ex.submit(probe,item) for item in live]
    for fu in as_completed(futs):
        rec=fu.result(); f.write(json.dumps(rec)+"\n"); n+=1
        if rec.get("dkan"):
            hits+=1; f.flush(); print(f"  *** DKAN: {rec['host']} :: {rec['organization']}", flush=True)
        if n%500==0: f.flush(); print(f"  probed {n}/{len(live)} hits={hits}", flush=True)
print(f"SUB_CENSUS_DONE probed={n} dkan={hits}", flush=True)
