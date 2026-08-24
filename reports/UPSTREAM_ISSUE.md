# Draft issue for GetDKAN/dkan (NOT FILED)

Status: draft. Not filed. A prior-art search on the DKAN tracker was inconclusive, so a maintainer
should be asked whether this is already tracked before anything is opened.

---

**Title:** Default catalog template ships `"@id": "http://dkan/data.json"`, which reaches production catalogues

**Body:**

`schema/collections/catalog.json` line 3 sets the catalogue's JSON-LD identity to a fixed internal
hostname:

```json
{
  "@context": "https://project-open-data.cio.gov/v1.1/schema/catalog.jsonld",
  "@id": "http://dkan/data.json",
  ...
}
```

Because `data.json` is served as JSON-LD, `@id` is the subject that every statement in the document
hangs from. A deployment that does not override this value publishes a catalogue that identifies
itself by a hostname resolvable only inside its own network.

**Observed in production.** I probed 20,135 US government hostnames (all 16,535 registrable `.gov`
domains from CISA's `dotgov-data`, plus 3,600 DNS-resolving open data subdomains) for a DKAN 2.x
response at `/api/1/metastore/schemas`. Three portals answered, and all three publish the default:

| Portal | Operator |
|---|---|
| data.medicaid.gov | Centers for Medicare and Medicaid Services |
| data.healthcare.gov | Centers for Medicare and Medicaid Services |
| data.sba.gov | Small Business Administration |

```bash
curl -s https://data.medicaid.gov/data.json | python3 -c "import sys,json;print(json.load(sys.stdin)['@id'])"
# http://dkan/data.json
```

**Why it matters.** Any consumer that expands these catalogues into RDF and merges them gets all
three publishers' datasets attached to a single catalogue node, because they share a subject IRI.
This is the ordinary case for anyone aggregating DCAT-US, which is what data.gov itself does.

**Suggested fix.** Derive `@id` from the site's configured base URL when the catalogue is rendered,
falling back to the template only when no base URL is configured. If a hard-coded default has to
remain for tests, a documented placeholder that is obviously not a real host would at least make an
unoverridden deployment visible.

Happy to open a PR if that would be welcome, and happy to be told this is already known or
intentional.
