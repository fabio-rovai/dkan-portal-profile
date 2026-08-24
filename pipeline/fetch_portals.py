import json, urllib.request, os
UA="TesseractAcademy-OpenDataCensus/1.0 (research; fabio@thetesseractacademy.com)"
HOSTS=["data.medicaid.gov","data.healthcare.gov","data.sba.gov"]
def get(url, cap=80_000_000):
    req=urllib.request.Request(url, headers={"User-Agent":UA,"Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=180) as r: return r.read(cap)
for h in HOSTS:
    for label,path in [("datajson","/data.json"),("schemas","/api/1/metastore/schemas"),
                       ("items","/api/1/metastore/schemas/dataset/items?show-reference-ids")]:
        out=f"dkan_portals/{h}.{label}.json"
        if os.path.exists(out) and os.path.getsize(out)>0: print("cached",out,flush=True); continue
        try:
            b=get(f"https://{h}{path}"); open(out,"wb").write(b)
            print(f"{h} {label}: {len(b)} bytes", flush=True)
        except Exception as e:
            print(f"{h} {label}: FAILED {type(e).__name__} {e}", flush=True)
print("DKAN_PULL_DONE", flush=True)
