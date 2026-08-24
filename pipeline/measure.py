#!/usr/bin/env python3
"""Measure the three DKAN portals: required-field conformance, bureau code conformance against the
authoritative OMB register, and phantom terms minted into the W3C DCAT namespace by @vocab."""
import json, csv, os, re, collections, warnings
warnings.filterwarnings("ignore")
from rdflib import Graph
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
HOSTS = ["data.medicaid.gov", "data.healthcare.gov", "data.sba.gov"]
REQUIRED = ["bureauCode","programCode","title","description","keyword","modified",
            "publisher","contactPoint","identifier","accessLevel"]
BC = re.compile(r'^[0-9]{3}:[0-9]{2}$')

def omb_pairs(path):
    out=set()
    with open(path) as f:
        for r in csv.DictReader(f):
            out.add(f"{r['Agency Code'].strip().zfill(3)}:{r['Bureau Code'].strip().zfill(2)}")
    return out

def dcat_terms(path):
    return set(open(path).read().split())

def main():
    omb = omb_pairs(os.path.join(DATA, "omb_bureau_codes.csv"))
    auth = dcat_terms(os.path.join(DATA, "dcat_terms.txt"))
    out={}
    for h in HOSTS:
        doc=json.load(open(os.path.join(DATA, f"{h}.datajson.json")))
        ds=doc.get("dataset") or []
        miss=collections.Counter(); nbc=mal=notreg=0
        for d in ds:
            for k in REQUIRED:
                if not d.get(k): miss[k]+=1
            bc=d.get("bureauCode")
            for v in ((bc if isinstance(bc,list) else [bc]) if bc else []):
                v=str(v).strip(); nbc+=1
                if not BC.match(v): mal+=1
                elif v not in omb: notreg+=1
        g=Graph(); g.parse(data=json.dumps(doc), format="json-ld")
        preds=collections.Counter(str(p) for p in g.predicates())
        phantom={p.split('#')[-1]:n for p,n in preds.items()
                 if p.startswith("http://www.w3.org/ns/dcat#") and p not in auth}
        out[h]={"catalog_id":doc.get("@id"),"datasets":len(ds),"triples":len(g),
                "bureau_values":nbc,"bureau_malformed":mal,"bureau_not_in_register":notreg,
                "missing_required":dict(miss),"phantom_dcat_terms":phantom}
        print(f"{h}: @id={doc.get('@id')} datasets={len(ds)} triples={len(g)} "
              f"bureau={nbc}(mal={mal},notreg={notreg}) missing={dict(miss) or 'none'} phantom={phantom}")
    json.dump(out, open(os.path.join(ROOT,"reports","measurements.json"),"w"), indent=1)
    print("\nwrote reports/measurements.json")

if __name__ == "__main__":
    main()
