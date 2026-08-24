# Build report

Harvest date: 2026-08-21. Measurement vantage: London, GB.

## Census method and its correction

The census ran in two frames. Frame 1 probed every registrable `.gov` domain in CISA's
`dotgov-data/current-full.csv`, 16,535 of them, at `/api/1/metastore/schemas`. It returned zero DKAN
portals.

That zero was wrong, and it was wrong in a way that would have been easy to publish. The CISA
registry lists registrable domains only, so the probe asked `medicaid.gov` and never asked
`data.medicaid.gov`, which is a confirmed DKAN portal. The known-answer case caught it. Frame 2 was
then added over five open data subdomain prefixes (`data`, `opendata`, `catalog`, `open`,
`datacatalog`), DNS-gated so that only resolving hostnames were fetched: 82,675 candidates, 3,600
resolving, 3 DKAN portals.

An earlier passive fingerprint had also counted `data.cms.gov` as DKAN. It returns HTTP 200 with an
HTML single-page shell at the DKAN API path. The probe now requires a parsed JSON object carrying a
`dataset` or `catalog` key, and `data.cms.gov` correctly falls out.

Both frames are reported. Frame 1's zero is kept in the record because a census that only shows the
frame that worked is not a census.

## Scope limits

- Detects DKAN 2.x only. DKAN 1.x on Drupal 7 exposes different endpoints and is not detected.
- `.gov` only. Portals on other domains are outside the frame.
- Single vantage point. A host that refuses London traffic would read as absent.

## Findings

**P1. All three portals publish the shipped default catalogue identity.** `@id` is
`http://dkan/data.json` on all three. Root cause is line 3 of `schema/collections/catalog.json` in
GetDKAN/dkan, so this is a platform default rather than three publisher errors. Draft issue in
`reports/UPSTREAM_ISSUE.md`, not filed.

**P2. Phantom DCAT terms, which are not DKAN's fault.** The federal DCAT-US 1.1 context sets
`@vocab` to the W3C DCAT namespace, so any unmapped key is minted as a DCAT IRI. Across the three
portals this yields `dcat:references` 368 times and `dcat:_update` 7 times. Neither is defined in the
W3C DCAT vocabulary, checked against `https://www.w3.org/ns/dcat.ttl`. This affects every publisher
using the federal context. It is attributed to the context, not to DKAN.

**P3. data.sba.gov omits bureauCode on all 25 datasets.** SBA is a federal agency and the field is
required by the DCAT-US 1.1 federal profile. Nothing catches it because federal publishers are
registered with data.gov under the non-federal schema, which does not require it. See the companion
repository.

**P4. One ill-typed date literal on data.healthcare.gov.** The dataset "Find Local Help"
(`3ddf85bc-f71b-4417-b271-410cbf9e0905`) publishes `modified` as `2026-08-19 06:36:11`. The federal
context types `modified` as `xsd:date`, and a space-separated datetime is neither a valid `xsd:date`
nor a valid `xsd:dateTime`, which requires a `T`. Across the wider federal estate this pattern occurs
2,499 times in 200,685 date values.

**Null result, reported because it is a result.** On the checks their operators control, the two CMS
portals are clean: all 886 bureau codes across them are well formed and present in the OMB register,
and only one required field is missing across 886 datasets. The DKAN population's defects are
overwhelmingly inherited from the platform default and the federal context, not authored by the
publishers.

## Verification

`profile/dkan.ttl` validates and lints clean under `open-ontologies` v1.2.0 (`ok:true`,
`issue_count:0`) and parses under rdflib. Measurements are reproduced by `pipeline/measure.py` from
the committed catalogue snapshots, and pinned by the offline tests in `tests/`.

## Not obtained

- Any DKAN 1.x population.
- Whether P1 is already tracked upstream. The GitHub issue search matched too loosely to be
  conclusive.
