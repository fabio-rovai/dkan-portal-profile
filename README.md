# DKAN portal profile

A platform profile over the [Open Data Catalog Ontology](https://github.com/fabio-rovai/open-data-catalog-ontology),
plus a full census of DKAN in the United States federal estate.

DKAN is the Drupal open data portal maintained at [GetDKAN/dkan](https://github.com/GetDKAN/dkan)
under GPL-2.0. It is real, actively maintained and used by serious publishers. This repository asks a
narrow question about it: which defects in a DKAN catalogue come from the **platform's shipped
defaults**, rather than from anything the publisher did? That distinction decides who can fix a
finding, and whether it is fixed once upstream or reported separately to every operator.

## The census

Two frames, both exhaustive within their stated scope.

| Frame | Probed | DKAN 2.x found |
|---|---|---|
| Every registrable `.gov` domain (CISA `dotgov-data`) | 16,535 | 0 |
| Open data subdomains under those domains, DNS-gated | 3,600 resolving of 82,675 candidates | 3 |
| **Total hostnames probed** | **20,135** | **3** |

The three are `data.medicaid.gov` and `data.healthcare.gov`, both operated by the Centers for
Medicare and Medicaid Services, and `data.sba.gov` at the Small Business Administration.

The first frame returning zero is a **methodology failure, not a result**. The CISA registry lists
registrable domains only, never subdomains, so `data.medicaid.gov` was never probed. A known-answer
case caught it and forced the second frame. Both numbers are reported because the first one alone
would have been a confident, published, wrong answer.

Scope limits, stated rather than buried: the probe detects DKAN 2.x only, by requesting
`/api/1/metastore/schemas` and accepting a response only when it parses as a JSON object carrying a
`dataset` or `catalog` key. DKAN 1.x on Drupal 7 exposes different endpoints and is not detected.
Portals outside `.gov` are outside the frame.

## The platform-default finding

All three portals publish this as the catalogue's own identity:

```json
"@id": "http://dkan/data.json"
```

That is not three publishers making the same mistake. It is line 3 of
[`schema/collections/catalog.json`](https://github.com/GetDKAN/dkan/blob/2.x/schema/collections/catalog.json)
in DKAN itself, shipped as the default catalog template. Every deployment that does not override it
publishes a catalogue whose identity IRI is a hostname that exists only inside the publisher's own
network.

The consequence is small but real. A catalogue is a JSON-LD document, so its `@id` is the subject
that every statement in it hangs from. Three different federal catalogues currently assert their
contents about the same non-resolvable subject, which means that merging any two of them merges
their datasets onto one catalogue node.

A second finding is not DKAN's fault, and is credited accordingly. The federal DCAT-US 1.1 context
sets `"@vocab": "http://www.w3.org/ns/dcat#"`, so any key the context does not map is minted as a
term in the W3C DCAT namespace. Across the three portals this produces `dcat:references` 368 times
and `dcat:_update` 7 times. Neither term is defined by DCAT. This affects every publisher using the
federal context, not only DKAN.

## Per-portal measurements

| Portal | Datasets | Triples | bureauCode values | Missing required | Phantom DCAT terms |
|---|---|---|---|---|---|
| data.medicaid.gov | 549 | 13,925 | 549, all valid | none | `dcat:references` 354 |
| data.healthcare.gov | 337 | 8,477 | 337, all valid | `publisher` on 1 | `dcat:references` 9, `dcat:_update` 7 |
| data.sba.gov | 25 | 1,617 | 0 | `bureauCode` on all 25 | `dcat:references` 5 |

The Small Business Administration row is the one worth reading twice. All 25 datasets omit
`bureauCode` entirely. SBA is a federal agency, and under the DCAT-US 1.1 federal profile that field
is required. Nothing catches it, for the reason set out in the companion repository: federal
publishers are registered with data.gov under the non-federal schema, which does not require it.

Credit where it is due: on the checks that DKAN's operators do control, the two CMS portals are
clean. Every one of their 886 bureau codes is well formed and present in the authoritative OMB
register, which is a better record than most of the federal estate.

## Reproducing

```bash
pip install -r requirements.txt
python3 pipeline/census.py       # re-runs both census frames
python3 pipeline/measure.py      # re-measures the three portals
pytest tests/ -v
```

## Upstream

`reports/UPSTREAM_ISSUE.md` contains a reproducible issue report for the catalog template default,
written to be filed at GetDKAN/dkan. It is a draft and has not been filed. A prior-art search on the
DKAN tracker was inconclusive, so a maintainer should be asked whether this is already known before
anything is opened.

## Licence

Code is MIT. The profile and documentation are CC BY 4.0. DKAN itself is GPL-2.0 and no DKAN source
is redistributed here.

## Contact

Fabio Rovai, Tesseract Academy, fabio@thetesseractacademy.com
