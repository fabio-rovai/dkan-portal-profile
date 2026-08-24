"""Offline tests pinning the DKAN profile's published claims against committed snapshots."""
import json, os, re, csv
import pytest
from rdflib import Graph, Literal, XSD

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
HOSTS = ["data.medicaid.gov", "data.healthcare.gov", "data.sba.gov"]

def doc(h): return json.load(open(os.path.join(DATA, f"{h}.datajson.json")))

# ---- P1: the platform default reaches production, on every portal found ----
@pytest.mark.parametrize("host", HOSTS)
def test_every_portal_publishes_the_shipped_default_identity(host):
    assert doc(host)["@id"] == "http://dkan/data.json"

def test_the_default_is_the_upstream_template_value():
    tmpl = json.load(open(os.path.join(HERE, "fixtures", "catalog_template.json")))
    assert tmpl["@id"] == "http://dkan/data.json"
    assert all(doc(h)["@id"] == tmpl["@id"] for h in HOSTS), (
        "the finding is that portals inherit the template, not that they coincide")

# ---- P2: phantom terms come from @vocab, and are attributed to the context not to DKAN ----
def _dcat_terms():
    return set(open(os.path.join(DATA, "dcat_terms.txt")).read().split())

@pytest.mark.parametrize("term", ["references", "_update"])
def test_claimed_phantom_terms_are_genuinely_undefined_by_dcat(term):
    assert f"http://www.w3.org/ns/dcat#{term}" not in _dcat_terms()

@pytest.mark.parametrize("term", ["dataset", "distribution", "keyword", "theme", "contactPoint"])
def test_control_terms_really_are_defined_by_dcat(term):
    assert f"http://www.w3.org/ns/dcat#{term}" in _dcat_terms()

# ---- P3: SBA omits a field its profile requires ----
def test_sba_omits_bureau_code_on_every_dataset():
    ds = doc("data.sba.gov")["dataset"]
    assert len(ds) == 25
    assert all(not d.get("bureauCode") for d in ds)

# ---- P4: the ill-typed date literal, pinned by locating it in the parsed graph ----
def test_healthcare_publishes_a_space_separated_datetime_in_an_xsd_date_field():
    target = [d for d in doc("data.healthcare.gov")["dataset"]
              if d.get("identifier") == "3ddf85bc-f71b-4417-b271-410cbf9e0905"]
    assert len(target) == 1
    v = target[0]["modified"]
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", v)
    assert "T" not in v                      # so it is not a valid xsd:dateTime either
    assert Literal(v, datatype=XSD.date).value is None   # and has no value as xsd:date

# ---- the null result is a claim too, so it is pinned ----
def test_cms_portals_are_clean_on_bureau_codes():
    pairs = set()
    with open(os.path.join(DATA, "omb_bureau_codes.csv")) as f:
        for r in csv.DictReader(f):
            pairs.add(f"{r['Agency Code'].strip().zfill(3)}:{r['Bureau Code'].strip().zfill(2)}")
    total = 0
    for h in ["data.medicaid.gov", "data.healthcare.gov"]:
        for d in doc(h)["dataset"]:
            for v in (d.get("bureauCode") or []):
                total += 1
                assert re.fullmatch(r"[0-9]{3}:[0-9]{2}", str(v).strip())
                assert str(v).strip() in pairs
    assert total == 886

def test_profile_ontology_parses_and_subclasses_odco():
    from rdflib import URIRef, RDFS
    g = Graph(); g.parse(os.path.join(ROOT, "profile", "dkan.ttl"), format="turtle")
    assert len(g) > 0
    dkan_catalog = URIRef("https://gov.tesseract.academy/def/catalog/dkan#DkanCatalog")
    odco_catalog = URIRef("https://gov.tesseract.academy/def/catalog#Catalog")
    assert (dkan_catalog, RDFS.subClassOf, odco_catalog) in g

@pytest.mark.parametrize("d", ["README.md", "BUILD_REPORT.md", "reports/UPSTREAM_ISSUE.md"])
def test_no_em_dashes(d):
    assert "—" not in open(os.path.join(ROOT, d)).read()
