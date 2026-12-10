"""Tests for api/drug_dictionary.py

Covers:
- DRUG_CATEGORIES structure and expected keys
- DRUGS list data structure validation
- search_drugs() with various queries and filters
- get_drugs_by_category() for valid and invalid categories
- get_drugs_by_species() for dogs, cats, rabbits
- get_drug_by_id() for existing and non-existent drugs
- Flask Blueprint route endpoints via test client
"""

import sys
from pathlib import Path

import pytest
from flask import Flask

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.drug_dictionary import (
    DRUG_CATEGORIES,
    DRUGS,
    drug_bp,
    get_drug_by_id,
    get_drugs_by_category,
    get_drugs_by_species,
    search_drugs,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def app():
    """Minimal Flask application with drug_bp registered."""
    flask_app = Flask(__name__)
    flask_app.config["TESTING"] = True
    flask_app.register_blueprint(drug_bp)
    return flask_app


@pytest.fixture(scope="module")
def client(app):
    return app.test_client()


# ---------------------------------------------------------------------------
# DRUG_CATEGORIES tests
# ---------------------------------------------------------------------------

EXPECTED_CATEGORY_KEYS = [
    "antibiotics",
    "antifungals",
    "antiparasitics",
    "nsaids",
    "analgesics",
    "anesthetics",
    "corticosteroids",
    "gi_drugs",
    "cardiovascular",
    "respiratory",
    "endocrine",
    "dermatological",
    "ophthalmic",
    "neurological",
    "urinary",
    "immunosuppressives",
    "antineoplastics",
    "supplements",
    "sedatives",
    "antiemetics",
    "antidiarrheals",
    "hepatoprotectants",
    "antihistamines",
    "bronchodilators",
    "diuretics",
    "ace_inhibitors",
    "antiarrhythmics",
    "muscle_relaxants",
    "hormones",
    "antiseptics",
]


def test_drug_categories_is_dict():
    assert isinstance(DRUG_CATEGORIES, dict)


def test_drug_categories_has_expected_keys():
    for key in EXPECTED_CATEGORY_KEYS:
        assert key in DRUG_CATEGORIES, f"Missing category key: {key}"


def test_drug_categories_entry_structure():
    for cat_id, names in DRUG_CATEGORIES.items():
        assert "ja" in names, f"Category '{cat_id}' missing 'ja'"
        assert "en" in names, f"Category '{cat_id}' missing 'en'"
        assert isinstance(names["ja"], str) and names["ja"], f"Category '{cat_id}' has empty 'ja'"
        assert isinstance(names["en"], str) and names["en"], f"Category '{cat_id}' has empty 'en'"


def test_drug_categories_antibiotics_values():
    assert DRUG_CATEGORIES["antibiotics"]["en"] == "Antibiotics"
    assert DRUG_CATEGORIES["antibiotics"]["ja"] == "抗菌薬・抗生物質"


def test_drug_categories_nsaids_values():
    assert DRUG_CATEGORIES["nsaids"]["en"] == "NSAIDs"


# ---------------------------------------------------------------------------
# DRUGS list / data structure tests
# ---------------------------------------------------------------------------


def test_drugs_is_non_empty_list():
    assert isinstance(DRUGS, list)
    assert len(DRUGS) > 0


REQUIRED_DRUG_FIELDS = {"id", "name", "name_ja", "category", "species_info"}


def test_every_drug_has_required_fields():
    for drug in DRUGS:
        for field in REQUIRED_DRUG_FIELDS:
            assert field in drug, f"Drug '{drug.get('id', '?')}' missing field '{field}'"


def test_every_drug_category_is_known():
    for drug in DRUGS:
        assert drug["category"] in DRUG_CATEGORIES, f"Drug '{drug['id']}' has unknown category '{drug['category']}'"


def test_drug_species_info_structure():
    """Each species entry must have dosing information ('dosage' or 'dose' key)."""
    for drug in DRUGS:
        for species, info in drug.get("species_info", {}).items():
            has_dosage = "dosage" in info or "dose" in info
            assert has_dosage, f"Drug '{drug['id']}' / species '{species}' missing 'dosage' or 'dose'"
            if "safe" in info:
                assert isinstance(info["safe"], bool), f"Drug '{drug['id']}' / species '{species}': 'safe' must be bool"


def test_amoxicillin_present_and_correct():
    drug = next((d for d in DRUGS if d["id"] == "amoxicillin"), None)
    assert drug is not None
    assert drug["name"] == "Amoxicillin"
    assert drug["category"] == "antibiotics"
    assert drug["species_info"]["dog"]["safe"] is True
    assert drug["species_info"]["rabbit"]["safe"] is False


def test_nondepolarizing_nmba_reversal_agent_is_documented():
    """A non-depolarizing NMBA (atracurium) points clinicians to neostigmine for
    reversal, so neostigmine must itself be a discoverable entry with dosing.
    Guards the gap where the manual referenced a drug it did not document."""
    atracurium = next((d for d in DRUGS if d["id"] == "atracurium"), None)
    assert atracurium is not None
    referenced = {i["drug"] for i in atracurium.get("drug_interactions", [])}
    assert "neostigmine" in referenced

    neostigmine = next((d for d in DRUGS if d["id"] == "neostigmine"), None)
    assert neostigmine is not None, "neostigmine reversal agent missing from drug manual"
    assert neostigmine["category"] in DRUG_CATEGORIES
    for species in ("dog", "cat"):
        info = neostigmine["species_info"][species]
        assert info["dosage"].strip()
        # Reversal must be paired with an anticholinergic to prevent muscarinic
        # bradycardia — the dose string should name one.
        assert "glycopyrrolate" in info["dosage"].lower() or "atropine" in info["dosage"].lower()


def test_aspirin_present_with_feline_dosing_caution():
    """Aspirin is a staple antiplatelet (feline ATE, canine hypercoagulability).
    Cats eliminate salicylate slowly, so the entry must not imply daily dosing."""
    aspirin = next((d for d in DRUGS if d["id"] == "aspirin"), None)
    assert aspirin is not None, "aspirin missing from drug manual"
    assert aspirin["category"] in DRUG_CATEGORIES
    cat = aspirin["species_info"]["cat"]
    assert cat["safe"] is True
    # Feline dosing must be intermittent (q48-72h), never daily.
    assert "q72h" in cat["dosage"].lower() or "q48" in cat["dosage"].lower()
    assert "q24h" not in cat["dosage"].lower()


def test_sglt2_inhibitors_present_with_edka_warning():
    """The cat Diabetes Mellitus entry recommends bexagliflozin (Bexacat) and
    velagliflozin (Senvelgo), so both SGLT2 inhibitors must be documented with
    dosing and the class-defining euglycemic-DKA / insulin-naive-only warnings.
    Guards the referenced-but-absent gap for this drug class."""
    for drug_id, dose_marker in (("bexagliflozin", "15 mg"), ("velagliflozin", "1 mg/kg")):
        entry = next((d for d in DRUGS if d["id"] == drug_id), None)
        assert entry is not None, f"{drug_id} missing from drug manual"
        assert entry["category"] in DRUG_CATEGORIES
        cat = entry["species_info"]["cat"]
        assert cat["safe"] is True
        assert dose_marker in cat["dosage"]
        # Insulin-naive restriction must be stated where the dose is read.
        assert "insulin-naive" in cat["dosage"].lower()
        # The euglycemic-DKA hazard must be documented (ketones can rise while
        # glucose stays normal — the single most important safety fact).
        combined = (cat.get("notes", "") + entry.get("side_effects", "")).lower()
        assert "ketoacidosis" in combined or "dka" in combined
        assert "ketone" in combined
        # Insulin must be listed as a contraindicated interaction.
        referenced = {i["drug"] for i in entry.get("drug_interactions", [])}
        assert "insulin" in referenced
        # Dogs must be flagged unestablished/not indicated, never dosed.
        dog = entry["species_info"]["dog"]
        assert dog["safe"] is False


def test_batch33_referenced_drugs_present_with_complete_dosing():
    """The 2026-08 audit found 14 drugs that disease treatments, interaction
    lists and anesthesia protocols reference but the formulary did not carry.
    Guards that each is present, categorised, and fully dosed for every
    species flagged safe."""
    expected = [
        "pyrimethamine",
        "quinidine",
        "valacyclovir",
        "meclizine",
        "colchicine",
        "leuprolide",
        "niacinamide",
        "dexrazoxane",
        "methotrexate",
        "thiamine_b1",
        "l_carnitine",
        "paromomycin",
        "emla_cream",
        "dextrose_50",
    ]
    index = {d["id"]: d for d in DRUGS}
    for drug_id in expected:
        entry = index.get(drug_id)
        assert entry is not None, f"{drug_id} missing from drug manual"
        assert entry["category"] in DRUG_CATEGORIES
        assert entry["mechanism_ja"].strip() and entry["mechanism"].strip()
        for species, info in entry["species_info"].items():
            if info.get("safe"):
                assert info["dosage"].strip(), f"{drug_id}/{species} missing dosage"
                assert info["dosage_ja"].strip(), f"{drug_id}/{species} missing dosage_ja"


def test_valacyclovir_is_flagged_fatal_in_cats():
    """Valacyclovir is the equine EHV-1/EHM antiviral, but at herpes-therapeutic
    doses it causes fatal hepatic/renal necrosis and marrow suppression in cats
    (Nasisse 1997). The feline entry must be safe:False and say so; famciclovir
    must be named as the feline alternative."""
    vala = next((d for d in DRUGS if d["id"] == "valacyclovir"), None)
    assert vala is not None
    horse = vala["species_info"]["horse"]
    assert horse["safe"] is True
    assert "27 mg/kg" in horse["dosage"]
    cat = vala["species_info"]["cat"]
    assert cat["safe"] is False
    combined = (cat.get("notes", "") + cat.get("dosage", "")).lower()
    assert "fatal" in combined
    assert "famciclovir" in combined


def test_quinidine_equine_af_protocol_with_digoxin_interaction():
    """Quinidine is the classic conversion drug for equine atrial fibrillation
    (Reef 2014 ACVIM consensus): 22 mg/kg via NGT q2h with the QRS > 25%
    widening stop rule, and it roughly doubles plasma digoxin. Digoxin's own
    interaction list references it, so the entry must exist and document both."""
    quin = next((d for d in DRUGS if d["id"] == "quinidine"), None)
    assert quin is not None
    horse = quin["species_info"]["horse"]
    assert horse["safe"] is True
    assert "22 mg/kg" in horse["dosage"]
    assert "25%" in horse["dosage"] or "25%" in horse.get("notes", "")
    referenced = {i["drug"].lower() for i in quin.get("drug_interactions", [])}
    assert "digoxin" in referenced
    # Cats have safer alternatives; the entry must not present quinidine as usable.
    assert quin["species_info"]["cat"]["safe"] is False


def test_paromomycin_feline_absorption_warning():
    """Oral paromomycin caused acute renal failure and deafness in cats treated
    for cryptosporidiosis — the damaged mucosa absorbs the aminoglycoside
    (Gookin 1999). The feline entry must be flagged and explain the mechanism."""
    paro = next((d for d in DRUGS if d["id"] == "paromomycin"), None)
    assert paro is not None
    cat = paro["species_info"]["cat"]
    assert cat["safe"] is False
    notes = cat.get("notes", "").lower()
    assert "renal" in notes
    assert "deafness" in notes


def test_dextrose_and_emla_carry_route_safety_warnings():
    """Dextrose 50% must warn against undiluted peripheral administration
    (phlebitis/necrosis) and EMLA must carry the feline prilocaine
    methemoglobinemia caution — both referenced by anesthesia protocols."""
    dex = next((d for d in DRUGS if d["id"] == "dextrose_50"), None)
    assert dex is not None
    dog = dex["species_info"]["dog"]
    assert "dilut" in dog["dosage"].lower()
    assert "necrosis" in (dog.get("notes", "") + dex.get("side_effects", "")).lower()
    # Ferret insulinoma rebound warning (the anesthesia protocol referencing it)
    ferret = dex["species_info"]["ferret"]
    assert "rebound" in (ferret.get("notes", "") + ferret.get("dosage", "")).lower()

    emla = next((d for d in DRUGS if d["id"] == "emla_cream"), None)
    assert emla is not None
    for sp in ("rabbit", "guinea_pig"):
        assert emla["species_info"][sp]["safe"] is True
        assert emla["species_info"][sp]["dosage"].strip()
    assert "methemoglobin" in (emla["species_info"]["cat"].get("notes", "") + emla.get("side_effects", "")).lower()


def test_pyrimethamine_epm_regimen_matches_consensus():
    """EPM disease entries reference pyrimethamine/sulfadiazine; the entry must
    carry the FDA-approved ReBalance regimen (1 + 20 mg/kg PO q24h) and the
    folate-antagonist marrow-suppression monitoring note."""
    pyri = next((d for d in DRUGS if d["id"] == "pyrimethamine"), None)
    assert pyri is not None
    horse = pyri["species_info"]["horse"]
    assert horse["safe"] is True
    assert "1 mg/kg" in horse["dosage"]
    assert "20 mg/kg" in horse["dosage"]
    combined = (horse.get("notes", "") + pyri.get("side_effects", "")).lower()
    assert "marrow" in combined or "cbc" in combined


def test_allopurinol_present_with_azathioprine_interaction():
    """Allopurinol is referenced as an interacting drug by azathioprine,
    cyclophosphamide and the aminopenicillins, and is itself a staple for urate
    urolithiasis and canine leishmaniasis. Guards the referenced-but-absent gap and
    the clinically critical xanthine-oxidase interaction with thiopurines."""
    allo = next((d for d in DRUGS if d["id"] == "allopurinol"), None)
    assert allo is not None, "allopurinol missing from drug manual"
    assert allo["category"] in DRUG_CATEGORIES
    dog = allo["species_info"]["dog"]
    assert dog["safe"] is True
    assert dog["dosage"].strip()
    # The dangerous azathioprine interaction must be documented on the entry.
    referenced = {i["drug"] for i in allo.get("drug_interactions", [])}
    assert "azathioprine" in referenced
    # And azathioprine's own entry must point back at allopurinol (bidirectional).
    aza = next((d for d in DRUGS if d["id"] == "azathioprine"), None)
    if aza is not None:
        aza_refs = {i.get("drug", "").lower() for i in aza.get("drug_interactions", [])}
        assert any("allopurinol" in r for r in aza_refs)


def test_enrofloxacin_present_and_correct():
    drug = next((d for d in DRUGS if d["id"] == "enrofloxacin"), None)
    assert drug is not None
    assert drug["name"] == "Enrofloxacin"
    assert drug["species_info"]["cat"]["safe"] is True
    assert drug["species_info"]["rabbit"]["safe"] is True


def test_all_drug_ids_unique():
    ids = [d["id"] for d in DRUGS]
    assert len(ids) == len(set(ids)), "Duplicate drug IDs found"


# ---------------------------------------------------------------------------
# search_drugs() tests
# ---------------------------------------------------------------------------


def test_search_drugs_returns_list():
    result = search_drugs("")
    assert isinstance(result, list)


def test_search_drugs_empty_query_returns_all():
    result = search_drugs("")
    assert len(result) == len(DRUGS)


def test_search_drugs_by_english_name():
    result = search_drugs("Amoxicillin")
    ids = [d["id"] for d in result]
    assert "amoxicillin" in ids


def test_search_drugs_case_insensitive():
    lower = search_drugs("amoxicillin")
    upper = search_drugs("AMOXICILLIN")
    assert {d["id"] for d in lower} == {d["id"] for d in upper}


def test_search_drugs_by_japanese_name():
    result = search_drugs("アモキシシリン")
    ids = [d["id"] for d in result]
    assert "amoxicillin" in ids


def test_search_drugs_by_mechanism_keyword():
    result = search_drugs("fluoroquinolone")
    ids = [d["id"] for d in result]
    assert "enrofloxacin" in ids


def test_search_drugs_no_match_returns_empty():
    result = search_drugs("xyznonexistentdrug12345")
    assert result == []


def test_search_drugs_with_category_filter():
    result = search_drugs("", category="antibiotics")
    assert len(result) > 0
    assert all(d["category"] == "antibiotics" for d in result)


def test_search_drugs_with_invalid_category_returns_empty():
    result = search_drugs("", category="not_a_real_category")
    assert result == []


def test_search_drugs_with_species_dog_excludes_unsafe():
    result = search_drugs("", species="dog")
    # All returned drugs must be safe for dogs (safe=True or safe absent means safe)
    for drug in result:
        info = drug["species_info"].get("dog", {})
        assert info.get("safe", True) is True, f"Drug '{drug['id']}' returned for 'dog' but is not safe"


def test_search_drugs_with_species_rabbit_excludes_amoxicillin():
    # Amoxicillin is contraindicated (safe=False) for rabbits
    result = search_drugs("", species="rabbit")
    ids = [d["id"] for d in result]
    assert "amoxicillin" not in ids


def test_search_drugs_with_species_rabbit_includes_enrofloxacin():
    result = search_drugs("", species="rabbit")
    ids = [d["id"] for d in result]
    assert "enrofloxacin" in ids


def test_search_drugs_species_with_no_species_info_excluded():
    # A drug with no rabbit entry at all should be excluded when filtering by rabbit
    result = search_drugs("", species="rabbit")
    for drug in result:
        assert "rabbit" in drug.get("species_info", {}), f"Drug '{drug['id']}' has no rabbit info but was returned"


def test_search_drugs_combined_query_and_category():
    result = search_drugs("amoxicillin", category="antibiotics")
    assert len(result) > 0
    assert all(d["category"] == "antibiotics" for d in result)
    ids = [d["id"] for d in result]
    assert "amoxicillin" in ids


def test_search_drugs_combined_query_and_species():
    result = search_drugs("doxycycline", species="cat")
    ids = [d["id"] for d in result]
    assert "doxycycline" in ids
    for drug in result:
        if "cat" in drug["species_info"]:
            assert drug["species_info"]["cat"]["safe"] is True


def test_search_drugs_none_query_treated_as_empty():
    result = search_drugs(None)
    assert isinstance(result, list)
    assert len(result) == len(DRUGS)


# ---------------------------------------------------------------------------
# get_drugs_by_category() tests
# ---------------------------------------------------------------------------


def test_get_drugs_by_category_antibiotics():
    result = get_drugs_by_category("antibiotics")
    assert isinstance(result, list)
    assert len(result) > 0
    assert all(d["category"] == "antibiotics" for d in result)


def test_get_drugs_by_category_contains_amoxicillin():
    result = get_drugs_by_category("antibiotics")
    ids = [d["id"] for d in result]
    assert "amoxicillin" in ids


def test_get_drugs_by_category_nsaids():
    result = get_drugs_by_category("nsaids")
    assert isinstance(result, list)
    # NSAIDs category may have drugs; all must be in that category
    assert all(d["category"] == "nsaids" for d in result)


def test_get_drugs_by_category_invalid_returns_empty():
    result = get_drugs_by_category("not_a_real_category")
    assert result == []


def test_get_drugs_by_category_empty_string_returns_empty():
    result = get_drugs_by_category("")
    assert result == []


def test_get_drugs_by_category_all_categories_return_lists():
    for cat_id in DRUG_CATEGORIES:
        result = get_drugs_by_category(cat_id)
        assert isinstance(result, list), f"Expected list for category '{cat_id}'"


# ---------------------------------------------------------------------------
# get_drugs_by_species() tests
# ---------------------------------------------------------------------------


def test_get_drugs_by_species_dog_returns_list():
    result = get_drugs_by_species("dog")
    assert isinstance(result, list)
    assert len(result) > 0


def test_get_drugs_by_species_dog_all_have_species_dosage():
    result = get_drugs_by_species("dog")
    for drug in result:
        assert "_species_dosage" in drug, f"Drug '{drug['id']}' missing '_species_dosage' key"


def test_get_drugs_by_species_dog_species_dosage_structure():
    result = get_drugs_by_species("dog")
    for drug in result:
        dosage_info = drug["_species_dosage"]
        has_dosage = "dosage" in dosage_info or "dose" in dosage_info
        assert has_dosage, f"Drug '{drug['id']}' missing 'dosage' or 'dose' in _species_dosage"


def test_get_drugs_by_species_dog_includes_amoxicillin():
    result = get_drugs_by_species("dog")
    ids = [d["id"] for d in result]
    assert "amoxicillin" in ids


def test_get_drugs_by_species_cat_returns_list():
    result = get_drugs_by_species("cat")
    assert isinstance(result, list)
    assert len(result) > 0


def test_get_drugs_by_species_cat_includes_enrofloxacin():
    result = get_drugs_by_species("cat")
    ids = [d["id"] for d in result]
    assert "enrofloxacin" in ids


def test_get_drugs_by_species_cat_species_dosage_matches_source():
    """_species_dosage must match the original species_info['cat'] entry."""
    result = get_drugs_by_species("cat")
    for drug in result:
        original_info = drug["species_info"]["cat"]
        assert drug["_species_dosage"] == original_info


def test_get_drugs_by_species_rabbit_returns_list():
    result = get_drugs_by_species("rabbit")
    assert isinstance(result, list)
    assert len(result) > 0


def test_get_drugs_by_species_rabbit_includes_enrofloxacin():
    result = get_drugs_by_species("rabbit")
    ids = [d["id"] for d in result]
    assert "enrofloxacin" in ids


def test_get_drugs_by_species_rabbit_includes_unsafe_drugs():
    """get_drugs_by_species returns ALL drugs with a species entry, including unsafe ones."""
    result = get_drugs_by_species("rabbit")
    ids = [d["id"] for d in result]
    # Amoxicillin has a rabbit entry (safe=False) so it must be included
    assert "amoxicillin" in ids


def test_get_drugs_by_species_unknown_species_returns_empty():
    result = get_drugs_by_species("dragon")
    assert result == []


def test_get_drugs_by_species_only_includes_drugs_with_that_species():
    result = get_drugs_by_species("hamster")
    for drug in result:
        assert "hamster" in drug.get("species_info", {}), f"Drug '{drug['id']}' has no hamster info but was returned"


# ---------------------------------------------------------------------------
# get_drug_by_id() tests
# ---------------------------------------------------------------------------


def test_get_drug_by_id_amoxicillin():
    drug = get_drug_by_id("amoxicillin")
    assert drug is not None
    assert drug["id"] == "amoxicillin"
    assert drug["name"] == "Amoxicillin"


def test_get_drug_by_id_enrofloxacin():
    drug = get_drug_by_id("enrofloxacin")
    assert drug is not None
    assert drug["id"] == "enrofloxacin"
    assert drug["category"] == "antibiotics"


def test_get_drug_by_id_doxycycline():
    drug = get_drug_by_id("doxycycline")
    assert drug is not None
    assert drug["name"] == "Doxycycline"


def test_get_drug_by_id_nonexistent_returns_none():
    result = get_drug_by_id("nonexistent_drug_xyz")
    assert result is None


def test_get_drug_by_id_empty_string_returns_none():
    result = get_drug_by_id("")
    assert result is None


def test_get_drug_by_id_returns_full_drug_dict():
    drug = get_drug_by_id("amoxicillin")
    for field in REQUIRED_DRUG_FIELDS:
        assert field in drug


def test_get_drug_by_id_case_sensitive():
    # IDs are lowercase; uppercase should not match
    result = get_drug_by_id("AMOXICILLIN")
    assert result is None


# ---------------------------------------------------------------------------
# Flask route tests
# ---------------------------------------------------------------------------


class TestApiListDrugs:
    def test_get_all_drugs_status_200(self, client):
        resp = client.get("/api/drugs")
        assert resp.status_code == 200

    def test_get_all_drugs_response_keys(self, client):
        resp = client.get("/api/drugs")
        data = resp.get_json()
        assert "drugs" in data
        assert "total" in data
        assert "categories" in data

    def test_get_all_drugs_total_matches_list(self, client):
        resp = client.get("/api/drugs")
        data = resp.get_json()
        assert data["total"] == len(data["drugs"])
        assert data["total"] == len(DRUGS)

    def test_drug_list_item_structure(self, client):
        resp = client.get("/api/drugs")
        data = resp.get_json()
        assert len(data["drugs"]) > 0
        for drug in data["drugs"]:
            assert "id" in drug
            assert "name" in drug
            assert "name_ja" in drug
            assert "category" in drug
            assert "category_ja" in drug
            assert "species_info" in drug

    def test_list_fields_always_serialized_as_lists(self, client):
        """side_effects/routes/formulations must be arrays in the API response.

        Some source entries store these as comma-separated strings; the
        frontend maps/joins them, so a stray string crashed the entire drug
        list render. The API normalizes them to lists at the boundary.
        """
        resp = client.get("/api/drugs")
        data = resp.get_json()
        list_fields = (
            "side_effects",
            "side_effects_ja",
            "routes",
            "routes_ja",
            "formulations",
            "formulations_ja",
        )
        for drug in data["drugs"]:
            for field in list_fields:
                if field in drug:
                    assert isinstance(drug[field], list), (
                        f"{drug['id']}.{field} should be a list, got {type(drug[field]).__name__}"
                    )

    def test_string_side_effects_split_into_list(self, client):
        """A drug whose source side_effects is a comma string is split to tags.

        Targets the canonical ``gabapentin`` id: the duplicate entries
        (``gabapentin_oral`` / ``gabapentin_pain``) are now logically merged into
        it, so they no longer appear as separate rows. Old ids still resolve via
        ``resolve_drug_id`` — covered by ``test_merged_drug_id_still_resolves``.
        """
        resp = client.get("/api/drugs?search=gabapentin")
        data = resp.get_json()
        gaba = next((d for d in data["drugs"] if d["id"] == "gabapentin"), None)
        assert gaba is not None
        assert isinstance(gaba["side_effects"], list)
        assert len(gaba["side_effects"]) >= 2

    def test_search_by_query_param(self, client):
        resp = client.get("/api/drugs?search=amoxicillin")
        data = resp.get_json()
        ids = [d["id"] for d in data["drugs"]]
        assert "amoxicillin" in ids

    def test_search_no_match_returns_empty_drugs(self, client):
        resp = client.get("/api/drugs?search=xyznonexistentdrug99999")
        data = resp.get_json()
        assert data["total"] == 0
        assert data["drugs"] == []

    def test_filter_by_category(self, client):
        resp = client.get("/api/drugs?category=antibiotics")
        data = resp.get_json()
        assert data["total"] > 0
        assert all(d["category"] == "antibiotics" for d in data["drugs"])

    def test_filter_by_invalid_category(self, client):
        resp = client.get("/api/drugs?category=fake_category")
        data = resp.get_json()
        assert data["total"] == 0

    def test_filter_by_species_dog(self, client):
        resp = client.get("/api/drugs?species=dog")
        data = resp.get_json()
        assert data["total"] > 0
        # All returned drugs must have dog info and be safe (safe=True or absent)
        for drug in data["drugs"]:
            dog_info = drug["species_info"].get("dog", {})
            assert dog_info.get("safe", True) is True

    def test_filter_by_species_rabbit_excludes_amoxicillin(self, client):
        resp = client.get("/api/drugs?species=rabbit")
        data = resp.get_json()
        ids = [d["id"] for d in data["drugs"]]
        assert "amoxicillin" not in ids

    def test_filter_by_species_and_query_combined(self, client):
        resp = client.get("/api/drugs?search=enrofloxacin&species=rabbit")
        data = resp.get_json()
        ids = [d["id"] for d in data["drugs"]]
        assert "enrofloxacin" in ids

    def test_categories_in_response(self, client):
        resp = client.get("/api/drugs")
        data = resp.get_json()
        assert "antibiotics" in data["categories"]
        assert data["categories"]["antibiotics"]["en"] == "Antibiotics"

    def test_list_includes_clinical_detail_fields(self, client):
        """The list payload must carry the fields the detail panel renders, so
        the expandable drug view shows mechanism / side effects / interactions /
        contraindications rather than blank sections."""
        resp = client.get("/api/drugs?search=meloxicam")
        data = resp.get_json()
        mel = next(d for d in data["drugs"] if d["id"] == "meloxicam")
        assert mel.get("mechanism_ja")
        assert mel.get("side_effects_ja") and isinstance(mel["side_effects_ja"], list)
        assert mel.get("drug_interactions") and len(mel["drug_interactions"]) > 0
        assert mel.get("contraindications")  # English contraindications
        assert mel.get("contraindications_ja")

    def test_list_omits_empty_optional_fields(self, client):
        """Optional fields absent from the source drug should not be emitted,
        keeping the payload lean."""
        resp = client.get("/api/drugs?search=meloxicam")
        data = resp.get_json()
        mel = next(d for d in data["drugs"] if d["id"] == "meloxicam")
        # meloxicam has no route/formulation/sponsor data → keys should be absent
        assert "routes" not in mel
        assert "sponsor" not in mel

    def test_sponsor_drugs_expose_sponsor_metadata(self, client):
        resp = client.get("/api/drugs")
        data = resp.get_json()
        sponsored = [d for d in data["drugs"] if d.get("sponsor")]
        assert sponsored, "expected at least one sponsor drug in catalog"
        for d in sponsored:
            assert d.get("sponsor_name")
            # frontend falls back sponsor_url -> sponsor_url_dog -> default
            assert d.get("sponsor_url") or d.get("sponsor_url_dog")


class TestApiGetDrug:
    def test_get_existing_drug_status_200(self, client):
        resp = client.get("/api/drugs/amoxicillin")
        assert resp.status_code == 200

    def test_get_existing_drug_response_structure(self, client):
        resp = client.get("/api/drugs/amoxicillin")
        data = resp.get_json()
        assert "drug" in data
        drug = data["drug"]
        assert drug["id"] == "amoxicillin"
        assert drug["name"] == "Amoxicillin"

    def test_get_enrofloxacin(self, client):
        resp = client.get("/api/drugs/enrofloxacin")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["drug"]["id"] == "enrofloxacin"

    def test_get_doxycycline(self, client):
        resp = client.get("/api/drugs/doxycycline")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["drug"]["name"] == "Doxycycline"

    def test_get_nonexistent_drug_status_404(self, client):
        resp = client.get("/api/drugs/nonexistent_drug_xyz")
        assert resp.status_code == 404

    def test_get_nonexistent_drug_error_message(self, client):
        resp = client.get("/api/drugs/nonexistent_drug_xyz")
        data = resp.get_json()
        assert "error" in data
        assert data["error"] == "Drug not found"

    def test_get_drug_contains_species_info(self, client):
        resp = client.get("/api/drugs/amoxicillin")
        data = resp.get_json()
        drug = data["drug"]
        assert "species_info" in drug
        assert "dog" in drug["species_info"]
        assert drug["species_info"]["dog"]["safe"] is True

    def test_get_drug_contraindicated_species(self, client):
        resp = client.get("/api/drugs/amoxicillin")
        data = resp.get_json()
        rabbit_info = data["drug"]["species_info"]["rabbit"]
        assert rabbit_info["safe"] is False


class TestApiDrugCategories:
    def test_categories_status_200(self, client):
        resp = client.get("/api/drug-categories")
        assert resp.status_code == 200

    def test_categories_response_keys(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        assert "categories" in data
        assert "total_drugs" in data

    def test_total_drugs_matches_drugs_list(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        assert data["total_drugs"] == len(DRUGS)

    def test_categories_list_structure(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        assert isinstance(data["categories"], list)
        assert len(data["categories"]) > 0
        for cat in data["categories"]:
            assert "id" in cat
            assert "name_ja" in cat
            assert "name_en" in cat
            assert "count" in cat
            assert isinstance(cat["count"], int)

    def test_categories_sorted_by_count_descending(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        counts = [cat["count"] for cat in data["categories"]]
        assert counts == sorted(counts, reverse=True)

    def test_antibiotics_in_categories(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        cat_ids = [c["id"] for c in data["categories"]]
        assert "antibiotics" in cat_ids

    def test_antibiotics_category_names(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        antibiotics = next(c for c in data["categories"] if c["id"] == "antibiotics")
        assert antibiotics["name_en"] == "Antibiotics"
        assert antibiotics["name_ja"] == "抗菌薬・抗生物質"

    def test_categories_cover_all_drug_categories(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        returned_ids = {c["id"] for c in data["categories"]}
        for cat_id in DRUG_CATEGORIES:
            assert cat_id in returned_ids, f"Category '{cat_id}' missing from response"

    def test_category_counts_are_accurate(self, client):
        resp = client.get("/api/drug-categories")
        data = resp.get_json()
        for cat in data["categories"]:
            expected = len([d for d in DRUGS if d["category"] == cat["id"]])
            assert cat["count"] == expected, (
                f"Category '{cat['id']}' count mismatch: got {cat['count']}, expected {expected}"
            )


# =============================================================================
# Drug-Disease Linking
# =============================================================================


class TestDrugDiseaseLinking:
    """Auto-extraction of drugs mentioned in disease treatment text."""

    def test_keyword_index_built(self):
        from api.drug_dictionary import _DRUG_KEYWORD_INDEX

        assert len(_DRUG_KEYWORD_INDEX) > 100
        # Common drugs should be indexed
        assert "amoxicillin" in _DRUG_KEYWORD_INDEX
        assert "アモキシシリン" in _DRUG_KEYWORD_INDEX

    def test_keyword_index_indexes_japanese_base_name(self):
        """Japanese names with a parenthetical brand suffix must index the base
        name, so treatment text that writes only the generic drug name matches.

        Regression: "メチマゾール（タパゾール/フェリマゾール）" was indexed only as
        the full string, so Japanese treatment text saying "メチマゾール" matched
        nothing — Japanese users (the primary audience) got no drug links even
        though the English side matched fine.
        """
        from api.drug_dictionary import _DRUG_KEYWORD_INDEX

        assert _DRUG_KEYWORD_INDEX.get("メチマゾール") == "methimazole"
        assert _DRUG_KEYWORD_INDEX.get("マロピタント") == "maropitant"
        assert _DRUG_KEYWORD_INDEX.get("ピモベンダン") == "pimobendan"

    def test_find_drugs_in_text_japanese_generic_name(self):
        """The generic Japanese drug name in treatment text should match the
        drug even when the dictionary entry carries a brand suffix."""
        from api.drug_dictionary import find_drugs_in_text

        text = "内科治療：メチマゾール（フェリマゾール 2.5 mg PO q12h）で甲状腺ホルモンを抑制。"
        ids = {d["id"] for d in find_drugs_in_text(text)}
        assert "methimazole" in ids

    def test_find_drugs_in_text_basic(self):
        from api.drug_dictionary import find_drugs_in_text

        text = "Treat with amoxicillin 10 mg/kg PO q12h; add enrofloxacin if severe."
        result = find_drugs_in_text(text)
        ids = {d["id"] for d in result}
        assert "amoxicillin" in ids
        assert "enrofloxacin" in ids

    def test_find_drugs_in_text_empty(self):
        from api.drug_dictionary import find_drugs_in_text

        assert find_drugs_in_text("") == []
        assert find_drugs_in_text(None) == []

    def test_find_drugs_for_disease_dog(self):
        from api.drug_dictionary import find_drugs_for_disease

        result = find_drugs_for_disease("dog", "Sepsis and SIRS", lang="en")
        assert len(result) > 0
        ids = {d["id"] for d in result}
        # Sepsis treatment should mention common antibiotics
        assert any(i in ids for i in ("enrofloxacin", "metronidazole", "ampicillin"))

    def test_find_drugs_for_disease_unknown_returns_empty(self):
        from api.drug_dictionary import find_drugs_for_disease

        assert find_drugs_for_disease("dog", "Definitely Not A Real Disease 12345") == []

    def test_find_drugs_for_disease_unknown_species_returns_empty(self):
        from api.drug_dictionary import find_drugs_for_disease

        assert find_drugs_for_disease("dragon", "Anything") == []

    def test_api_drugs_for_disease_endpoint(self, client):
        resp = client.get("/api/drugs/for-disease?species=dog&name=Sepsis%20and%20SIRS")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "drugs" in data
        assert data["count"] >= 1

    def test_api_drugs_for_disease_missing_params(self, client):
        resp = client.get("/api/drugs/for-disease")
        assert resp.status_code == 400
        resp = client.get("/api/drugs/for-disease?species=dog")
        assert resp.status_code == 400

    # --- Reverse: drug → diseases ---
    def test_find_diseases_for_drug_returns_list(self):
        from api.drug_dictionary import find_diseases_for_drug

        diseases = find_diseases_for_drug("enrofloxacin", limit=20)
        assert isinstance(diseases, list)
        assert len(diseases) > 0
        for d in diseases:
            assert "species" in d and "name" in d and "urgency" in d

    def test_find_diseases_for_drug_species_filter(self):
        from api.drug_dictionary import find_diseases_for_drug

        all_results = find_diseases_for_drug("doxycycline", limit=200)
        dog_only = find_diseases_for_drug("doxycycline", species="dog", limit=200)
        assert len(dog_only) <= len(all_results)
        assert all(d["species"] == "dog" for d in dog_only)

    def test_find_diseases_for_drug_unknown_returns_empty(self):
        from api.drug_dictionary import find_diseases_for_drug

        assert find_diseases_for_drug("nonexistent_drug_xyz_12345") == []

    def test_find_diseases_for_drug_sorted_by_urgency(self):
        from api.drug_dictionary import find_diseases_for_drug

        results = find_diseases_for_drug("epinephrine", limit=50)
        urgencies = [d.get("urgency", "") for d in results]
        emergency_indices = [i for i, u in enumerate(urgencies) if u == "emergency"]
        normal_indices = [i for i, u in enumerate(urgencies) if u in ("normal", "")]
        if emergency_indices and normal_indices:
            assert max(emergency_indices) < min(normal_indices)

    def test_api_diseases_for_drug_endpoint(self, client):
        resp = client.get("/api/drugs/enrofloxacin/diseases?limit=10")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "diseases" in data
        assert data["drug_id"] == "enrofloxacin"
        assert isinstance(data["count"], int)

    def test_api_diseases_for_drug_not_found(self, client):
        resp = client.get("/api/drugs/nonexistent_xyz/diseases")
        assert resp.status_code == 404

    def test_api_diseases_for_drug_with_species_filter(self, client):
        resp = client.get("/api/drugs/doxycycline/diseases?species=cat&limit=20")
        assert resp.status_code == 200
        data = resp.get_json()
        assert all(d["species"] == "cat" for d in data["diseases"])


# =============================================================================
# Emergency Protocols additions (sepsis/mamushi/hemorrhagic/PTE/eclampsia)
# =============================================================================


class TestEmergencyProtocolsAdditions:
    """5 new emergency scenarios added to EMERGENCY_PROTOCOLS."""

    def test_new_protocols_present(self):
        from api.emergency_protocols import EMERGENCY_PROTOCOLS

        ids = {p["id"] for p in EMERGENCY_PROTOCOLS}
        for new_id in (
            "sepsis_septic_shock",
            "mamushi_envenomation",
            "hemorrhagic_shock",
            "ards_pulmonary_thromboembolism",
            "postpartum_eclampsia",
        ):
            assert new_id in ids, f"Missing new emergency protocol: {new_id}"

    def test_new_protocols_have_required_fields(self):
        from api.emergency_protocols import EMERGENCY_PROTOCOLS

        new_ids = {
            "sepsis_septic_shock",
            "mamushi_envenomation",
            "hemorrhagic_shock",
            "ards_pulmonary_thromboembolism",
            "postpartum_eclampsia",
        }
        for p in EMERGENCY_PROTOCOLS:
            if p["id"] in new_ids:
                assert p.get("category")
                assert p.get("title_ja") and p.get("title_en")
                assert p.get("trigger_signs_ja") and p.get("trigger_signs_en")
                assert p.get("steps") and len(p["steps"]) >= 3
                assert p.get("key_drugs") and len(p["key_drugs"]) >= 3
                assert p.get("monitoring")
                assert p.get("ref")


def test_batch33_referenced_but_absent_drugs_present():
    """2026-08 audit: five drugs referenced by the manual's own interaction
    lists or by the anesthesia protocols had no formulary entry. Guard the gap:
    methotrexate (10 interaction refs), quinidine (equine AF treatment of
    choice), pyrimethamine (EPM backbone), EMLA cream (named by rabbit
    anesthesia protocols), niacinamide (tetracycline/niacinamide combination
    for canine immune-mediated dermatoses)."""
    by_id = {d["id"]: d for d in DRUGS}
    for drug_id in ("methotrexate", "quinidine", "pyrimethamine", "emla_cream", "niacinamide"):
        entry = by_id.get(drug_id)
        assert entry is not None, f"{drug_id} missing from drug manual"
        assert entry["category"] in DRUG_CATEGORIES
        assert entry.get("mechanism") and entry.get("mechanism_ja")
        assert entry.get("side_effects_ja") and entry.get("contraindications_ja")
        for sp, info in entry["species_info"].items():
            if info.get("safe"):
                assert (info.get("dosage") or "").strip(), f"{drug_id}/{sp}: safe but no dosage"
                assert (info.get("dosage_ja") or "").strip(), f"{drug_id}/{sp}: safe but no dosage_ja"


def test_quinidine_equine_af_protocol_is_evidence_based():
    """Quinidine sulfate is the pharmacologic conversion agent for equine atrial
    fibrillation. The horse entry must state the 22 mg/kg q2h NGT protocol and
    the QRS-widening stop criterion (Reed & Bayly; ACVIM consensus 2014)."""
    quinidine = next(d for d in DRUGS if d["id"] == "quinidine")
    horse = quinidine["species_info"]["horse"]
    assert horse["safe"] is True
    assert "22 mg/kg" in horse["dosage"]
    assert "q2h" in horse["dosage"]
    assert "25%" in horse["dosage"]  # QRS widening >25% = stop signal
    # The classic digoxin doubling interaction must be documented.
    refs = {i["drug"].lower() for i in quinidine.get("drug_interactions", [])}
    assert "digoxin" in refs


def test_pyrimethamine_epm_combination_and_pregnancy_caution():
    """EPM therapy is pyrimethamine 1 mg/kg WITH sulfadiazine 20 mg/kg PO q24h
    (ReBalance, FDA NADA 141-240); folic acid supplementation in pregnant mares
    on this protocol is associated with congenital defects and must be warned."""
    pyri = next(d for d in DRUGS if d["id"] == "pyrimethamine")
    horse = pyri["species_info"]["horse"]
    assert "1 mg/kg" in horse["dosage"]
    assert "sulfadiazine" in horse["dosage"].lower()
    assert "20 mg/kg" in horse["dosage"]
    notes = horse.get("notes", "").lower()
    assert "folic" in notes and "pregnan" in notes


def test_emla_cream_feline_methemoglobinemia_caution():
    """EMLA is named by the rabbit anesthesia protocols; the entry must carry
    the prilocaine methemoglobinemia caution for cats and an occlusion/timing
    instruction for rabbits (Flecknell, BSAVA Manual of Rabbit Medicine)."""
    emla = next(d for d in DRUGS if d["id"] == "emla_cream")
    rabbit = emla["species_info"]["rabbit"]
    assert rabbit["safe"] is True
    assert "30-60" in rabbit["dosage"]
    cat_combined = (emla["species_info"]["cat"].get("notes", "") + emla.get("side_effects", "")).lower()
    assert "methemoglobin" in cat_combined


def test_batch34_referenced_drugs_present_with_complete_dosing():
    """The 2026-08 second referenced-but-absent sweep found 11 agents that
    disease treatments and interaction lists reference but the formulary did
    not carry (vinblastine alone is named by 408 treatment entries; the
    crystalloid fluids by 1,700+). Guards that each is present, categorised,
    bilingual, and fully dosed for every species flagged safe."""
    expected = [
        "vinblastine",
        "lactated_ringers",
        "normosol_r",
        "l_theanine",
        "alpha_casozepine",
        "povidone_iodine",
        "folic_acid",
        "dmso",
        "mineral_oil",
        "lugols_iodine",
        "fluorescein",
    ]
    index = {d["id"]: d for d in DRUGS}
    for drug_id in expected:
        entry = index.get(drug_id)
        assert entry is not None, f"{drug_id} missing from drug manual"
        assert entry["category"] in DRUG_CATEGORIES
        assert entry["mechanism_ja"].strip() and entry["mechanism"].strip()
        for species, info in entry["species_info"].items():
            if info.get("safe"):
                assert info["dosage"].strip(), f"{drug_id}/{species} missing dosage"
                assert info["dosage_ja"].strip(), f"{drug_id}/{species} missing dosage_ja"


def test_vinblastine_mct_protocol_and_vesicant_warning():
    """Mast cell tumor protocols across the disease DB name vinblastine +
    prednisolone (Thamm 2006). The entry must carry the protocol dose, the
    CBC/neutrophil gate, and the vesicant handling that differs from
    doxorubicin (WARM compress for vinca extravasation)."""
    vin = next((d for d in DRUGS if d["id"] == "vinblastine"), None)
    assert vin is not None
    dog = vin["species_info"]["dog"]
    assert dog["safe"] is True
    assert "2 mg/m²" in dog["dosage"] or "2 mg/m2" in dog["dosage"]
    assert "3,000" in dog["dosage"]  # neutrophil hold threshold
    notes = dog["notes"].lower()
    assert "vesicant" in notes
    assert "warm" in notes  # vinca extravasation uses warm compress, not cold
    # It must not be presented as interchangeable with vincristine.
    assert "vincristine" in vin["contraindications"].lower()


def test_crystalloid_fluids_present_with_species_rates():
    """Fluid therapy is the single most-referenced intervention in the disease
    DB (乳酸リンゲル 710 entries, ノルモソル 1,059) yet the formulary carried no
    crystalloid. Guards shock/maintenance rates and the two class-defining
    safety facts: LRS clots citrated blood in the same line (calcium), and
    Normosol-R/Plasma-Lyte is the calcium-free, blood-compatible alternative."""
    lrs = next((d for d in DRUGS if d["id"] == "lactated_ringers"), None)
    assert lrs is not None
    dog = lrs["species_info"]["dog"]
    assert "10-20 mL/kg" in dog["dosage"]  # canine shock bolus
    cat = lrs["species_info"]["cat"]
    assert "5-10 mL/kg" in cat["dosage"]  # feline shock bolus is smaller
    referenced = " ".join(i["drug"].lower() for i in lrs["drug_interactions"])
    assert "blood products" in referenced
    assert "ceftriaxone" in referenced
    norm = next((d for d in DRUGS if d["id"] == "normosol_r"), None)
    assert norm is not None
    assert "calcium-free" in norm["mechanism"].lower()
    # Small-exotic support: warmed SC maintenance documented for rabbits.
    assert "80-100 mL/kg" in norm["species_info"]["rabbit"]["dosage"]
    assert "80-100 mL/kg" in lrs["species_info"]["rabbit"]["dosage"]


def test_folic_acid_pregnant_mare_warning():
    """Folic acid is referenced by the pyrimethamine/sulfadiazine EPM regimen,
    but oral folic acid given to pregnant mares on that combination is
    associated with congenital defects in their foals (Toribio 1998). The
    horse entry must carry that warning where the dose is read, and the
    methotrexate interaction must point to folinic acid instead."""
    fol = next((d for d in DRUGS if d["id"] == "folic_acid"), None)
    assert fol is not None
    horse = fol["species_info"]["horse"]
    assert "pregnant" in horse["dosage"].lower()
    assert "妊娠馬" in horse["dosage_ja"]
    interactions = {i["drug"].lower(): i["effect"].lower() for i in fol["drug_interactions"]}
    assert "pyrimethamine" in interactions
    assert "folinic" in interactions.get("methotrexate", "")


def test_mineral_oil_and_dmso_carry_route_safety_warnings():
    """Mineral oil's one fatal failure mode is aspiration (lipoid pneumonia):
    the equine dose must demand NGT placement confirmation and the small-animal
    doses must forbid direct syringing. DMSO IV must state the <= 10% dilution
    (haemolysis above that)."""
    oil = next((d for d in DRUGS if d["id"] == "mineral_oil"), None)
    assert oil is not None
    assert "confirm" in oil["species_info"]["horse"]["dosage"].lower()
    for sp in ("dog", "cat"):
        combined = (oil["species_info"][sp]["dosage"] + oil["species_info"][sp].get("notes", "")).lower()
        assert "never syringe" in combined or "syringe" in combined
    dmso = next((d for d in DRUGS if d["id"] == "dmso"), None)
    assert dmso is not None
    horse = dmso["species_info"]["horse"]
    assert "10%" in horse["dosage"]
    assert "hemolysis" in (horse.get("notes", "") + dmso["side_effects"]).lower()


def test_treatment_text_drug_matcher_precision_and_recall():
    """The related-drug keyword index must (a) resolve the names treatment
    texts actually use — fluid names without the 液 suffix, slash alternates,
    parenthetical-stripped stems — and (b) no longer surface a drug for bare
    generic words ('sodium restriction', 'critical care monitoring',
    'vitamin supplementation'), which previously mapped to nitroprusside,
    Oxbow Critical Care and vitamin K1. Capitalised 'Critical Care' (the
    product, 1,000+ treatment entries) must still match case-sensitively."""
    from api.drug_dictionary import find_drugs_in_text

    def ids(text):
        return [d["id"] for d in find_drugs_in_text(text)]

    # Recall: the spellings treatment texts actually use.
    assert "lactated_ringers" in ids("輸液: 乳酸リンゲル 10-20 mL/kg IV")
    assert "normosol_r" in ids("温輸液（ノルモソルR） 25 mL/kg SC")
    assert "mineral_oil" in ids("ミネラルオイル2-4 LをNGT投与")
    assert "fluorescein" in ids("フルオレセイン染色で潰瘍を確認")
    assert "critical_care_herbivore" in ids("Syringe-feed Critical Care q6-8h")
    # Precision: bare generic words must not resolve to a drug.
    assert ids("sodium restriction and vitamin supplementation") == []
    assert ids("critical care monitoring overnight") == []
    # Full compound names keep working.
    assert "calcium_gluconate" in ids("calcium gluconate 10% IV slowly")
    assert "nitroprusside" in ids("sodium nitroprusside CRI")


def test_batch35_referenced_drugs_present_with_complete_dosing():
    """The 2026-08 third referenced-but-absent sweep (katakana token frequency
    over treatment texts + the antidote cross-reference audit) found 15 agents
    the DB's own protocols dose but the formulary did not carry — pralidoxime
    alone is named by 184 treatment references. Guards that each is present,
    categorised, bilingual, and fully dosed for every species flagged safe."""
    expected = [
        "pralidoxime",
        "insulin_regular",
        "triamcinolone",
        "imidocarb",
        "succimer",
        "cidofovir_ophthalmic",
        "albendazole",
        "enilconazole",
        "esmolol",
        "oseltamivir",
        "flurbiprofen_ophthalmic",
        "idoxuridine_ophthalmic",
        "triclabendazole",
        "dimercaprol",
        "celecoxib",
    ]
    index = {d["id"]: d for d in DRUGS}
    for drug_id in expected:
        entry = index.get(drug_id)
        assert entry is not None, f"{drug_id} missing from drug manual"
        assert entry["category"] in DRUG_CATEGORIES
        assert entry["mechanism_ja"].strip() and entry["mechanism"].strip()
        for species, info in entry["species_info"].items():
            if info.get("safe"):
                assert info["dosage"].strip(), f"{drug_id}/{species} missing dosage"
                assert info["dosage_ja"].strip(), f"{drug_id}/{species} missing dosage_ja"


def test_pralidoxime_op_antidote_pairing_and_carbamate_caveat():
    """Organophosphate toxicosis entries across the DB instruct 'atropine +
    pralidoxime'. The 2-PAM entry must carry the 20 mg/kg dose, the atropine
    pairing, the early-administration/aging window, and the carbamate relative
    contraindication (reactivation unnecessary; worsens carbaryl toxicosis)."""
    pam = next((d for d in DRUGS if d["id"] == "pralidoxime"), None)
    assert pam is not None
    dog = pam["species_info"]["dog"]
    assert "20 mg/kg" in dog["dosage"]
    assert "atropine" in dog["dosage"].lower()
    combined = (dog.get("notes", "") + pam["mechanism"]).lower()
    assert "age" in combined  # enzyme aging window
    assert "carbamate" in pam["contraindications"].lower()
    assert "カーバメート" in pam["contraindications_ja"]


def test_regular_insulin_dka_and_hyperkalemia_protocols():
    """DKA CRI protocols (0.05-0.1 U/kg/h) and hyperkalemia shifting doses
    (0.25-0.5 U/kg IV + dextrose) are quoted throughout the disease DB
    (blocked cat, AKI, Addisonian crisis) — the entry must match them, demand
    dextrose co-administration, warn about IV-tubing adsorption, and forbid
    starting insulin before severe hypokalemia is being corrected."""
    ins = next((d for d in DRUGS if d["id"] == "insulin_regular"), None)
    assert ins is not None
    dog = ins["species_info"]["dog"]
    assert "0.05-0.1" in dog["dosage"]
    assert "0.25-0.5" in dog["dosage"]
    assert "dextrose" in dog["dosage"].lower()
    assert "adsorb" in dog["dosage"].lower() or "tubing" in dog["dosage"].lower()
    assert "hypokalemia" in ins["contraindications"].lower()
    cat = ins["species_info"]["cat"]
    assert "0.25-0.5" in cat["dosage"]
    # Equine hyperlipemia use is documented (McKenzie 2011).
    assert "hyperlipemia" in ins["species_info"]["horse"]["dosage"].lower()


def test_imidocarb_piroplasmosis_doses_and_donkey_warning():
    """Imidocarb is the large-Babesia standard of care (6.6 mg/kg IM x2) and
    the USDA T. equi clearance drug (4 mg/kg q72h x4) — but donkeys are highly
    sensitive to that dose, small Babesia responds poorly, and cholinergic
    premedication is standard. All four facts must be on the entry."""
    imi = next((d for d in DRUGS if d["id"] == "imidocarb"), None)
    assert imi is not None
    dog = imi["species_info"]["dog"]
    assert "6.6 mg/kg" in dog["dosage"]
    assert "gibsoni" in dog["dosage"]  # small Babesia responds poorly
    assert "atropine" in dog.get("notes", "").lower()
    horse = imi["species_info"]["horse"]
    assert "4 mg/kg" in horse["dosage"]
    assert "donkey" in horse.get("notes", "").lower()
    assert "ロバ" in horse.get("notes_ja", "")


def test_heavy_metal_antidote_set_complete():
    """With succimer (DMSA) and dimercaprol (BAL) added, every classic
    heavy-metal chelator the disease DB references is carried: CaEDTA (lead),
    DMSA (avian lead/zinc, narrow margin), penicillamine (copper), BAL
    (arsenic; iron contraindication). Guards the avian overdose ceiling and
    the BAL-iron prohibition."""
    index = {d["id"]: d for d in DRUGS}
    for chelator in ("calcium_edta", "succimer", "penicillamine", "dimercaprol"):
        assert chelator in index, f"{chelator} missing"
    dmsa = index["succimer"]
    bird = dmsa["species_info"]["bird"]
    assert "25-35 mg/kg" in bird["dosage"]
    assert "80 mg/kg" in bird.get("notes", "")  # avian death threshold
    bal = index["dimercaprol"]
    contra = bal["contraindications"].lower()
    assert "iron" in contra and "cadmium" in contra
    interactions = " ".join(i["drug"].lower() for i in bal["drug_interactions"])
    assert "iron" in interactions


def test_batch35_species_toxicity_gates():
    """Species-specific safety gates: albendazole is not for routine feline
    use (aplastic anemia), enilconazole is not licensed for cats (grooming
    ingestion), and oseltamivir must not be presented as a canine parvo drug
    (Savigny 2010 showed no significant benefit)."""
    index = {d["id"]: d for d in DRUGS}
    alb_cat = index["albendazole"]["species_info"]["cat"]
    assert alb_cat["safe"] is False
    assert "fenbendazole" in alb_cat["dosage"].lower()
    enil_cat = index["enilconazole"]["species_info"]["cat"]
    assert enil_cat["safe"] is False
    assert "grooming" in enil_cat["dosage"].lower() or "lime sulfur" in enil_cat["dosage"].lower()
    osel_dog = index["oseltamivir"]["species_info"]["dog"]
    assert osel_dog["safe"] is False
    assert "parvo" in osel_dog["dosage"].lower()
    # Rabbit albendazole stays second-line to fenbendazole for E. cuniculi.
    alb_rab = index["albendazole"]["species_info"]["rabbit"]
    assert "フェンベンダゾール" in alb_rab["dosage_ja"]


def test_katakana_variant_aliases_resolve_in_text_matcher():
    """Treatment texts use legitimate katakana spelling variants that differ
    from the formulary's canonical name_ja (64 occurrences of デキサメサゾン
    alone). The keyword index must resolve them — and the new batch-35 agents
    — so the related-drug chips under treatment protocols actually appear."""
    from api.drug_dictionary import find_drugs_in_text

    cases = [
        ("デキサメサゾン 0.1 mg/kg IV", "dexamethasone"),
        ("ニスタチン 300,000 IU/kg PO", "nystatin"),
        ("シルバースルファジアジンクリーム塗布", "silver_sulfadiazine"),
        ("スルファサラジン 20 mg/kg PO", "sulfasalazine"),
        ("エチレングリコール中毒にはフォメピゾール", "fomepizole"),
        ("チアマゾール 2.5 mg PO q12h", "methimazole"),
        ("プロカインペニシリンG 42,000 IU/kg SC", "penicillin_g"),
        ("プラリドキシム 20 mg/kg IM", "pralidoxime"),
        ("2-PAM 20 mg/kg IM q8-12h", "pralidoxime"),
        ("レギュラーインスリン 0.1 U/kg/h CRI", "insulin_regular"),
        ("イミドカルブ 6.6 mg/kg IM", "imidocarb"),
        ("トリアムシノロン関節内注射", "triamcinolone"),
        ("DMSA 30 mg/kg PO", "succimer"),
        ("シドフォビル点眼 q12h", "cidofovir_ophthalmic"),
        ("フルルビプロフェン点眼", "flurbiprofen_ophthalmic"),
        ("イドクスウリジン0.1%点眼", "idoxuridine_ophthalmic"),
        ("セレコキシブ 10-20 mg/kg PO q24h", "celecoxib"),
    ]
    for text, expected_id in cases:
        ids = [d["id"] for d in find_drugs_in_text(text)]
        assert expected_id in ids, f"{text!r} did not resolve to {expected_id} (got {ids})"


def test_ja_form_suffix_and_combination_stems_resolve_in_text_matcher():
    """2026-08 4th sweep: treatment texts cite drugs without the formulary's
    dose-form/salt suffixes (オフロキサシン点眼 → 「オフロキサシン 1滴」,
    キニジン硫酸塩 → 「キニジン 22 mg/kg」) and cite one half of ・-joined
    combinations (トリメトプリム・スルファメトキサゾール). Before the suffix-strip
    and ・-split index rules 900+ treatment references — 732 for ペニシリン
    alone — never surfaced a related-drug chip although the drug was carried."""
    from api.drug_dictionary import find_drugs_in_text

    cases = [
        ("ペニシリン禁忌（モルモット・チンチラ）", "penicillin_g"),
        ("オフロキサシン 1滴 q6h", "ofloxacin_ophthalmic"),
        ("カルニチン 50 mg/kg PO", "l_carnitine"),
        ("チモロール 1滴 q12h", "timolol_ophthalmic"),
        ("シスプラチン化学療法", "cisplatin_injectable"),
        ("ナタマイシン点眼を頻回投与", "natamycin_ophthalmic"),
        ("リュープロレリン 700 μg/kg IM", "leuprolide"),
        ("スルファメトキサゾール 15 mg/kg", "trimethoprim_sulfa"),
        ("ピペラシリン 40 mg/kg IV", "piperacillin_tazobactam"),
        ("イミペネム 5 mg/kg SC", "imipenem_cilastatin"),
        ("キニジン 22 mg/kg NGT q2h", "quinidine"),
        ("ダルベポエチン 1 μg/kg SC 週1回", "darbepoetin"),
        ("ダーベポエチン投与", "darbepoetin"),
        ("アルブテロール吸入", "salbutamol"),
        ("ビタミンB1 25 mg/kg IM", "thiamine_b1"),
    ]
    for text, expected_id in cases:
        ids = [d["id"] for d in find_drugs_in_text(text)]
        assert expected_id in ids, f"{text!r} did not resolve to {expected_id} (got {ids})"

    # Precision guards: generic words must NOT surface chips.
    for text, forbidden in [
        ("ジョイントサポートを推奨", "ecvn_for_joint"),
        ("アンチオキシダント療法", "ecvn_for_antioxidant"),
        ("ビタミンB1欠乏", "vitamin_b12"),  # B1 text must never chip the B12 entry
    ]:
        ids = [d["id"] for d in find_drugs_in_text(text)]
        assert forbidden not in ids, f"{text!r} wrongly resolved to {forbidden}"


def test_enoxaparin_present_with_anti_xa_based_dosing():
    """Batch 36: 13 DIC/thromboembolism disease entries instruct enoxaparin with
    explicit doses, but the formulary carried only UFH and dalteparin. The entry
    must exist with the anti-Xa-based canine/feline regimens (Lunsford 2009 /
    Alwood 2007) and the hypocoagulable-DIC contraindication."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    d = get_drug_by_id("enoxaparin")
    assert d is not None, "enoxaparin missing from formulary"
    dog = d["species_info"]["dog"]
    cat = d["species_info"]["cat"]
    assert "0.8 mg/kg" in dog["dosage"] and "q6h" in dog["dosage"]
    assert "1.25 mg/kg" in cat["dosage"]
    for sp in ("dog", "cat", "horse", "rabbit"):
        info = d["species_info"][sp]
        assert info.get("dosage") and info.get("dosage_ja"), f"enoxaparin {sp} dosing incomplete"
    assert "DIC" in d["contraindications"]
    # The treatment texts' own wording must resolve to the new entry.
    ids = [x["id"] for x in find_drugs_in_text("エノキサパリン 0.8-1 mg/kg SC q12h、抗Xaモニタ")]
    assert "enoxaparin" in ids


def test_batch37_taurine_calcitonin_ampicillin_sulbactam():
    """Batch 37 (2026-08 5th referenced-but-absent sweep): taurine was the most
    referenced absent agent in the formulary's own treatment texts (768
    references — feline taurine-deficiency DCM's definitive therapy, Pion 1987);
    salmon calcitonin is cited with doses in rabbit/bird hypervitaminosis-D
    entries; ampicillin-sulbactam is the named empirical sepsis antibiotic in
    the parvo/panleukopenia protocols."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    tau = get_drug_by_id("taurine")
    assert tau is not None, "taurine missing from formulary"
    assert "250" in tau["species_info"]["cat"]["dosage"] and "q12h" in tau["species_info"]["cat"]["dosage"]
    assert "500" in tau["species_info"]["dog"]["dosage"]
    for sp in ("cat", "dog", "ferret", "guinea_pig"):
        info = tau["species_info"][sp]
        assert info.get("dosage") and info.get("dosage_ja"), f"taurine {sp} dosing incomplete"

    cal = get_drug_by_id("calcitonin_salmon")
    assert cal is not None, "calcitonin missing from formulary"
    assert "4-6 IU/kg" in cal["species_info"]["dog"]["dosage"]
    # Reptile NSHP: giving calcitonin before calcium correction is fatal —
    # the normocalcemia precondition must be stated (Mader 3rd ed).
    rep = cal["species_info"]["reptile"]
    assert "50 IU/kg" in rep["dosage"] and "normaliz" in rep["dosage"].lower()
    assert "テタニー" in rep["notes_ja"]
    assert "Hypocalcemia" in cal["contraindications"]

    amp = get_drug_by_id("ampicillin_sulbactam")
    assert amp is not None, "ampicillin-sulbactam missing from formulary"
    assert "22" in amp["species_info"]["dog"]["dosage"] and "q8h" in amp["species_info"]["dog"]["dosage"]
    # Hindgut fermenters: penicillins cause fatal enterotoxemia.
    for sp in ("rabbit", "guinea_pig", "hamster", "chinchilla"):
        assert amp["species_info"][sp]["safe"] is False, f"{sp} must be flagged unsafe"

    # The treatment texts' own wording must resolve to the new entries.
    ids = [x["id"] for x in find_drugs_in_text("タウリン補充 250-500 mg/cat PO q12h")]
    assert "taurine" in ids
    ids = [x["id"] for x in find_drugs_in_text("カルシトニン 4-6 IU/kg SC BID（重度高Ca血症時）")]
    assert "calcitonin_salmon" in ids
    ids = [x["id"] for x in find_drugs_in_text("アンピシリン・スルバクタム 22-30 mg/kg IV q8h")]
    assert "ampicillin_sulbactam" in ids


def test_batch38_pancrelipase_benzbromarone_metformin():
    """Batch 38 (2026-08 6th referenced-but-absent sweep): the dog/cat EPI
    flagship entries prescribe powdered pancreatic enzyme with a dose
    (1 tsp/10kg/meal) yet no PERT product was carried; the avian/reptile gout
    protocols name benzbromarone 5 mg/kg PO q24h; the horse EMS/insulin
    resistance entries name metformin 15-30 mg/kg (Durham 2008)."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    pert = get_drug_by_id("pancrelipase")
    assert pert is not None, "pancrelipase missing from formulary"
    assert "1 tsp" in pert["species_info"]["dog"]["dosage"]
    # Cobalamin co-supplementation is near-universal in EPI — must be stated.
    assert "B12" in pert["species_info"]["cat"]["notes_ja"]
    for sp in ("dog", "cat"):
        info = pert["species_info"][sp]
        assert info.get("dosage") and info.get("dosage_ja"), f"pancrelipase {sp} dosing incomplete"

    benz = get_drug_by_id("benzbromarone")
    assert benz is not None, "benzbromarone missing from formulary"
    assert "5 mg/kg" in benz["species_info"]["bird"]["dosage"]
    # Auto-extrapolation must reach the bird/reptile sub-species views.
    for sp in ("parakeet", "parrot", "reptile", "tortoise", "snake", "lizard"):
        assert sp in benz["species_info"], f"benzbromarone missing {sp} extrapolation"
    # Hydration precondition (urate deposition risk) must be stated.
    assert "水和" in benz["species_info"]["bird"]["notes_ja"]

    met = get_drug_by_id("metformin")
    assert met is not None, "metformin missing from formulary"
    horse = met["species_info"]["horse"]
    assert "15-30 mg/kg" in horse["dosage"] and "Durham" in horse["dosage"]
    # Canine diabetes is insulin-dependent — metformin must be flagged
    # not-indicated, and renal-impairment lactic acidosis must be warned.
    assert met["species_info"]["dog"]["safe"] is False
    assert "乳酸アシドーシス" in met["contraindications_ja"]

    # The treatment texts' own wording must resolve to the new entries.
    ids = [x["id"] for x in find_drugs_in_text("粉末状膵酵素（パンクレアチン/パンクレリパーゼ）を毎食に混合")]
    assert "pancrelipase" in ids
    ids = [x["id"] for x in find_drugs_in_text("ベンズブロマロン 5 mg/kg PO q24h（試験的）")]
    assert "benzbromarone" in ids
    ids = [x["id"] for x in find_drugs_in_text("メトホルミン30 mg/kg PO q12h（インスリン抵抗性改善）")]
    assert "metformin" in ids
    # Precision guard: the diagnostic phrase 膵酵素上昇 (elevated pancreatic
    # enzymes — a zinc-toxicosis lab finding) must NOT chip the PERT product.
    ids = [x["id"] for x in find_drugs_in_text("膵酵素上昇（>2 ppm = 中毒）")]
    assert "pancrelipase" not in ids


def test_katakana_sweep6_variant_aliases_resolve_in_text_matcher():
    """2026-08 sweep #6: treatment texts cite nine formulary drugs by bare or
    variant katakana spellings the canonical name never reduces to (フルニキシン
    198 refs, アセチルシステイン 131, デキストロース 81, リファンピシン 39,
    インターフェロンω 44, …). Each must resolve to its canonical entry."""
    from api.drug_dictionary import find_drugs_in_text

    cases = {
        "フルニキシン 1.1 mg/kg IV q12h": "flunixin",
        "アセチルシステイン 70 mg/kg PO": "n_acetylcysteine",
        "デキストロース 2.5%を輸液に添加": "dextrose_50",
        "アンホテリシンB リポソーム製剤": "amphotericin_b",
        "リファンピシン 5 mg/kg PO q12h": "rifampin",
        "サルファジメトキシン 50 mg/kg": "sulfadimethoxine",
        "インターフェロンω 1 MU/kg SC": "interferon_omega",
        "インターフェロンオメガ皮下投与": "interferon_omega",
        "ピリメサミン 0.25 mg/kg": "pyrimethamine",
        "α-カソゼピン 15 mg/kg": "alpha_casozepine",
    }
    for text, want in cases.items():
        ids = [x["id"] for x in find_drugs_in_text(text)]
        assert want in ids, f"{text!r} must resolve to {want}, got {ids}"


def test_no_garbled_pradofloxacin_or_sulbactam_typo_in_disease_json():
    """The feline mycobacteriosis protocol carried a garbled drug name
    (プラジコフロキサシン — a corruption of pradofloxacin prefixed with a
    nonsensical 'not praziquantel' clause), and the parvo/panleukopenia sepsis
    protocols misspelled sulbactam as サルバクタム. Both are corrected to real,
    resolvable formulary names; neither corruption may return."""
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    raw = (root / "diseases_all_species.json").read_text(encoding="utf-8")
    assert "プラジコフロキサシン" not in raw
    assert "サルバクタム" not in raw  # correct spelling is スルバクタム
    assert "プラジカンテルではなく" not in raw

    data = json.loads(raw)
    myco = [e for e in data if e.get("species") == "Cat" and "Mycobacterial Infection" in (e.get("name") or "")]
    assert myco, "feline mycobacteriosis entry missing"
    assert "プラドフロキサシン" in myco[0]["treatment_ja"], (
        "ISFM triple therapy must name pradofloxacin (Gunn-Moore, JFMS 2013)"
    )

    # Same corruption existed in the cat species module.
    mod = (root / "api" / "species" / "cat_diseases.py").read_text(encoding="utf-8")
    assert "プラジコフロキサシン" not in mod
    assert "サルバクタム" not in mod


def test_batch39_protamine_hydrocortisone_hypertonic_saline():
    """2026-08 sweep #7 (referenced-but-absent): the formulary's own heparin /
    enoxaparin / dalteparin entries name protamine as the reversal agent, the
    Addisonian-crisis protocols name hydrocortisone, and the shock/GDV/TBI
    protocols name 7.2% hypertonic saline — yet none was carried. All three
    must exist with complete bilingual dosing and their defining safety facts."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    protamine = get_drug_by_id("protamine_sulfate")
    assert protamine is not None, "protamine_sulfate missing from formulary"
    dog = protamine["species_info"]["dog"]
    assert "100 IU" in dog["dosage"], "protamine must be dosed per 100 IU heparin"
    assert "60%" in protamine["mechanism"], "partial LMWH reversal (~60%) must be stated"
    assert "緩徐" in dog["dosage_ja"] or "緩徐" in dog["notes_ja"], (
        "slow-injection requirement (hypotension/anaphylactoid risk) must be in Japanese text"
    )

    hydro = get_drug_by_id("hydrocortisone_succinate")
    assert hydro is not None, "hydrocortisone_succinate missing from formulary"
    dd = hydro["species_info"]["dog"]
    assert "0.5 mg/kg/h" in dd["dosage"], "Addisonian-crisis CRI dose (Lathan 2018) required"
    assert "ACTH" in dd["notes"], "assay cross-reactivity note (draw ACTH stim first) required"

    hts = get_drug_by_id("hypertonic_saline")
    assert hts is not None, "hypertonic_saline missing from formulary"
    assert "4-7 mL/kg" in hts["species_info"]["dog"]["dosage"], "canine shock dose (Silverstein)"
    assert "2-4 mL/kg" in hts["species_info"]["cat"]["dosage"], "feline dose is lower"
    assert "脱水" in hts["contraindications_ja"], (
        "dehydration contraindication (interstitial water is the volume source) required"
    )

    # All three resolve from treatment-text spellings.
    for text, want in {
        "プロタミンで部分中和": "protamine_sulfate",
        "ヒドロコルチゾン 0.5 mg/kg/h CRI": "hydrocortisone_succinate",
        "高張食塩水 4 mL/kg を5-10分で静注": "hypertonic_saline",
    }.items():
        ids = [x["id"] for x in find_drugs_in_text(text)]
        assert want in ids, f"{text!r} must resolve to {want}, got {ids}"


def test_katakana_sweep7_variant_aliases_resolve_in_text_matcher():
    """2026-08 sweep #7: treatment texts cite six formulary drugs by variant
    spellings the canonical name never reduces to (ドーパミン 19 refs,
    重炭酸ナトリウム, フィトナジオン, カルシウムグルコネート, ウルソジオール,
    炭酸カルシウム 13 refs). Each must resolve to its canonical entry."""
    from api.drug_dictionary import find_drugs_in_text

    cases = {
        "ドーパミン 5 µg/kg/分 CRI": "dopamine",
        "重炭酸ナトリウム 1 mEq/kg 緩徐静注": "sodium_bicarbonate",
        "フィトナジオン 2.5 mg/kg SC": "vitamin_k1",
        "カルシウムグルコネート 10%液": "calcium_gluconate",
        "ウルソジオール 10-15 mg/kg PO": "ursodiol",
        "炭酸カルシウム 50-100 mg/kg PO SID": "calcium_supplement_reptile",
    }
    for text, want in cases.items():
        ids = [x["id"] for x in find_drugs_in_text(text)]
        assert want in ids, f"{text!r} must resolve to {want}, got {ids}"


def test_digit_boundary_guard_b1_alias_never_chips_b12_text():
    """The ビタミンB1→thiamine alias used plain substring matching, so every
    ビタミンB12 mention spuriously chipped the thiamine entry. A keyword ending
    in a digit must not match inside a longer number; the true B1 spelling must
    still resolve."""
    from api.drug_dictionary import find_drugs_in_text

    b12_ids = [x["id"] for x in find_drugs_in_text("ビタミンB12 250 μg SC 週1回")]
    assert "thiamine_b1" not in b12_ids, f"B12 text must not chip thiamine, got {b12_ids}"
    assert "vitamin_b12" in b12_ids

    b1_ids = [x["id"] for x in find_drugs_in_text("ビタミンB1（チアミン）25-50 mg IM")]
    assert "thiamine_b1" in b1_ids, f"true B1 text must still resolve, got {b1_ids}"


def test_batch40_ethambutol_and_dihydrostreptomycin():
    """2026-08 sweep #8 (referenced-but-absent): the avian/reptile/dog/cat
    mycobacteriosis multi-drug protocols name ethambutol (13 disease entries),
    and the classic canine brucellosis regimen names dihydrostreptomycin
    10 mg/kg IM (9 entries) — yet neither was carried in the formulary."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    etb = get_drug_by_id("ethambutol")
    assert etb is not None, "ethambutol missing from formulary"
    for sp in ("dog", "cat", "bird", "reptile"):
        info = etb["species_info"][sp]
        assert info["safe"] is True
        assert info["dosage"].strip() and info["dosage_ja"].strip()
    # Never monotherapy — the defining resistance-prevention fact.
    assert "単剤" in etb["contraindications_ja"]
    assert "monotherapy" in etb["contraindications"].lower()
    # Avian dosing per Carpenter: 20-30 mg/kg within multi-drug protocols.
    assert "20-30 mg/kg" in etb["species_info"]["bird"]["dosage"]

    dsm = get_drug_by_id("dihydrostreptomycin")
    assert dsm is not None, "dihydrostreptomycin missing from formulary"
    dog = dsm["species_info"]["dog"]
    assert "10 mg/kg" in dog["dosage"] and "doxycycline" in dog["dosage"].lower()
    assert "ドキシサイクリン" in dog["dosage_ja"]
    # Defining safety fact: the most vestibulotoxic aminoglycoside.
    assert "前庭毒性" in dsm["side_effects_ja"]
    assert "vestibulotoxic" in dsm["side_effects"].lower()

    # Both resolve from actual treatment-text spellings, including the
    # bare-streptomycin form the brucellosis protocols use.
    for text, want in {
        "エタンブトール 30 mg/kg PO q24h": "ethambutol",
        "ジヒドロストレプトマイシン（10 mg/kg IM q12h×7日）": "dihydrostreptomycin",
        "ストレプトマイシン併用": "dihydrostreptomycin",
    }.items():
        ids = [x["id"] for x in find_drugs_in_text(text)]
        assert want in ids, f"{text!r} must resolve to {want}, got {ids}"


def test_no_garbled_ethiobutol_in_disease_content():
    """The avian TB triple-therapy protocols carried a garbled drug name
    エチオブトール (a corruption of エタンブトール / ethambutol) in the bird and
    parrot modules and the JSON overlay. The corruption may not return."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for rel in (
        "diseases_all_species.json",
        "api/species/bird_diseases.py",
        "api/species/parrot_diseases.py",
        "scripts/template_elimination/template_content_library.py",
    ):
        raw = (root / rel).read_text(encoding="utf-8")
        assert "エチオブトール" not in raw, f"garbled ethambutol name found in {rel}"


def test_sweep8_variant_aliases_resolve():
    """アティパメゾール (ティ variant of アチパメゾール, emergency-kit texts) and
    bare ミルベマイシン (canonical name carries the オキシム suffix) must resolve
    through the katakana variant-alias registry."""
    from api.drug_dictionary import find_drugs_in_text

    cases = {
        "緊急機材：アティパメゾール（α2拮抗薬）": "atipamezole",
        "ミルベマイシンA錠 0.5-1 mg/kg PO 月1回": "milbemycin_oxime",
    }
    for text, want in cases.items():
        ids = [x["id"] for x in find_drugs_in_text(text)]
        assert want in ids, f"{text!r} must resolve to {want}, got {ids}"


def test_batch41_leishmania_first_line_pair_present():
    """Batch 41 (2026-08 9th referenced-but-absent sweep): the canine
    leishmaniosis entries prescribe both LeishVet first-line drugs with doses
    (miltefosine 2 mg/kg PO q24h ×28d; meglumine antimoniate SC 4-8 weeks,
    each + allopurinol) yet neither was carried."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    mil = get_drug_by_id("miltefosine")
    assert mil is not None, "miltefosine missing from formulary"
    dog = mil["species_info"]["dog"]
    assert "2 mg/kg" in dog["dosage"] and "28" in dog["dosage"]
    # Always combined with allopurinol (monotherapy = resistance risk).
    assert "アロプリノール" in dog["dosage_ja"]
    # Teratogenicity + pregnant-owner handling warning must be stated.
    assert "催奇形" in mil["contraindications_ja"]

    meg = get_drug_by_id("meglumine_antimoniate")
    assert meg is not None, "meglumine antimoniate missing from formulary"
    dog = meg["species_info"]["dog"]
    assert dog.get("dosage") and dog.get("dosage_ja")
    # Renal assessment before use is the defining safety fact for antimonials.
    assert "腎" in dog["notes_ja"]

    # The treatment texts' own wording must resolve to the new entries.
    ids = [x["id"] for x in find_drugs_in_text("ミルテホシン 2 mg/kg PO q24h（28日）")]
    assert "miltefosine" in ids
    ids = [x["id"] for x in find_drugs_in_text("メグルミンアンチモン酸塩 100 mg/kg SC q24h")]
    assert "meglumine_antimoniate" in ids
    # Flunixin meglumine must not be shadowed by the new antimonial alias.
    ids = [x["id"] for x in find_drugs_in_text("フルニキシン・メグルミン 1.1 mg/kg IV q12h")]
    assert "flunixin" in ids and "meglumine_antimoniate" not in ids


def test_batch41_hivig_single_dose_and_thromboprophylaxis():
    """hIVIG is referenced ~30-40 times as the IMHA/ITP refractory rescue
    (0.5-1 g/kg IV). Single-use (anti-human-protein sensitization) and
    thromboembolism cautions are the class-defining safety facts."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    ivig = get_drug_by_id("human_ivig")
    assert ivig is not None, "hIVIG missing from formulary"
    dog = ivig["species_info"]["dog"]
    assert "0.5-1.5 g/kg" in dog["dosage"]
    # Single infusion only — re-exposure anaphylaxis risk must be stated.
    assert "単回" in dog["dosage_ja"] or "単回" in dog["notes_ja"]
    assert "アナフィラキシー" in ivig["contraindications_ja"]
    # IMHA patients are hypercoagulable — thromboprophylaxis must be advised.
    assert "血栓" in dog["notes_ja"]

    ids = [x["id"] for x in find_drugs_in_text("ヒト免疫グロブリン（IVIG）0.5-1 g/kg IV 単回")]
    assert "human_ivig" in ids


def test_batch41_interferon_alpha_does_not_shadow_omega():
    """Human IFN-α (~33 refs: avian PBFD adjunct, feline retrovirus oral
    low-dose) was absent — only feline IFN-ω was carried. The new aliases
    must not capture interferon-omega references."""
    from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

    ifn = get_drug_by_id("interferon_alpha")
    assert ifn is not None, "interferon alpha missing from formulary"
    cat = ifn["species_info"]["cat"]
    assert "30 IU" in cat["dosage"]
    # Neutralizing-antibody limitation of high-dose parenteral use.
    assert "中和抗体" in cat["dosage_ja"]
    # Omega preference where licensed must be stated.
    assert "オメガ" in cat["notes_ja"] or "ω" in cat["notes_ja"]
    bird = ifn["species_info"]["bird"]
    assert bird.get("dosage") and bird.get("dosage_ja")

    ids = [x["id"] for x in find_drugs_in_text("組換えαインターフェロン 1-10万IU/kg SC q24h")]
    assert "interferon_alpha" in ids
    # Omega references must still resolve to interferon_omega, not alpha.
    ids = [x["id"] for x in find_drugs_in_text("インターフェロンオメガ 1 MU/kg SC q48h")]
    assert "interferon_omega" in ids and "interferon_alpha" not in ids


class TestBatch42IsotonicSalineAndCholecalciferol:
    """2026-08 10th referenced-but-absent sweep: 0.9% normal saline (293
    treatment references — the formulary carried LRS/Normosol and 7.2%
    hypertonic but no isotonic saline) and cholecalciferol/vitamin D3 (96
    references — only the active metabolite calcitriol was carried)."""

    def test_normal_saline_present_with_species_dosing_and_never_confused_with_hypertonic(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        ns = get_drug_by_id("normal_saline")
        assert ns is not None
        for sp in ("dog", "cat", "horse", "rabbit", "bird", "reptile"):
            info = ns["species_info"][sp]
            assert info.get("safe") is True
            assert (info.get("dosage") or "").strip()
            assert (info.get("dosage_ja") or "").strip()
        # class-defining safety facts: chloride-rich/acidifying, K-free,
        # slow correction of chronic hyponatremia
        assert "hyperchloremic" in ns["side_effects"].lower()
        assert "0.5 mEq/L" in ns["contraindications"]
        # the 7.2% small-volume fluid must never be conflated with isotonic
        assert any(
            i.get("drug") == "Hypertonic Saline 7.2-7.5%" and i.get("severity") == "major"
            for i in ns["drug_interactions"]
        )
        # treatment-text resolution (saline nebulization protocols)
        ids = [h["id"] for h in find_drugs_in_text("ネブライザー 生理食塩水 q4-6h")]
        assert "normal_saline" in ids and "hypertonic_saline" not in ids
        # and the hypertonic complaint text still resolves to hypertonic only
        ids2 = [h["id"] for h in find_drugs_in_text("高張食塩水 4 mL/kg IV")]
        assert "hypertonic_saline" in ids2 and "normal_saline" not in ids2

    def test_cholecalciferol_present_with_narrow_margin_warnings(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("cholecalciferol")
        assert d is not None
        # calcitriol preferred for titratability; reptile NSHP husbandry-first
        assert "カルシトリオール" in d["species_info"]["dog"]["dosage_ja"]
        assert "UV-B" in d["species_info"]["reptile"]["notes"]
        # rodenticide-syndrome warning (same molecule)
        assert "rodenticide" in d["side_effects"].lower() or "rodenticide" in d["contraindications"].lower()
        ids = [h["id"] for h in find_drugs_in_text("ビタミンD3（コレカルシフェロール）4,000-6,000 IU/kg/日 PO")]
        assert "cholecalciferol" in ids
        # the numeric-boundary guard must keep B12 references clean
        ids_b12 = [h["id"] for h in find_drugs_in_text("ビタミンB12 250 μg SC 週1回")]
        assert "cholecalciferol" not in ids_b12

    def test_variant_aliases_resolve_zinc_salts_tmp_sulfa_and_bare_ringer(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = {
            "硫酸亜鉛 10 mg/kg/日 PO（食事と別に）": "zinc_acetate",
            "グルコン酸亜鉛に変更可": "zinc_acetate",
            "TMP-スルファ 15-30 mg/kg 経口 12時間ごと": "trimethoprim_sulfa",
            "TMP/S 30 mg/kg PO q12h": "trimethoprim_sulfa",
            "4°Cリンゲル液IVで冷却輸液": "lactated_ringers",
        }
        for text, target in cases.items():
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert target in ids, f"{text!r} -> {ids}"


class TestBatch43CytarabineImiquimodAndMmfAlias:
    """2026-08 11th referenced-but-absent sweep: cytarabine (8 dosed MUO
    references) and imiquimod 5% cream (5 dosed references — equine sarcoid /
    aural plaques, feline SCC in situ) were absent; mycophenolate turned out
    to be present already, so only its bare acid-stem alias was added."""

    def test_cytarabine_present_with_muo_cycle_and_safe_handling(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("cytarabine")
        assert d is not None, "cytarabine missing from formulary"
        dog = d["species_info"]["dog"]
        # the exact MUO cycle VetDict's own neurology entries reference
        assert "50 mg/m²" in dog["dosage"] and "q12h" in dog["dosage"]
        assert "50 mg/m²" in dog["dosage_ja"]
        # blood-brain barrier property is the defining reason this drug exists here
        assert "blood-brain" in d["mechanism"].lower()
        assert "血液脳関門" in d["mechanism_ja"]
        # myelosuppression nadir + cytotoxic handling must be stated
        assert "5-7" in dog["notes"] or "5-7" in d["side_effects"]
        assert "手袋" in dog["notes_ja"] or "手袋" in d["contraindications_ja"]
        cat = d["species_info"]["cat"]
        assert (cat.get("dosage") or "").strip() and (cat.get("dosage_ja") or "").strip()
        ids = [h["id"] for h in find_drugs_in_text("シタラビン（Ara-C）50 mg/m² SC q12h × 2日間、4週毎")]
        assert "cytarabine" in ids

    def test_imiquimod_present_for_equine_sarcoid_and_feline_scc_in_situ(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("imiquimod")
        assert d is not None, "imiquimod missing from formulary"
        horse = d["species_info"]["horse"]
        assert "サルコイド" in horse["dosage_ja"]
        # painful application / sedation caveat (Torres 2010) must be stated
        assert "鎮静" in horse["dosage_ja"] or "鎮静" in horse["notes_ja"]
        cat = d["species_info"]["cat"]
        # grooming-ingestion prevention is the defining feline safety fact
        assert "エリザベスカラー" in cat["dosage_ja"] or "エリザベスカラー" in cat["notes_ja"]
        ids = [h["id"] for h in find_drugs_in_text("イミキモド5%クリーム外用q48h×数ヶ月")]
        assert "imiquimod" in ids

    def test_bare_mycophenolic_acid_resolves_to_existing_entry(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        # MMF itself must remain a single entry (no duplicate card)
        assert get_drug_by_id("mycophenolate") is not None
        assert get_drug_by_id("mycophenolate_mofetil") is None
        # the SARDS entry cites the bare acid stem without モフェチル
        ids = [h["id"] for h in find_drugs_in_text("IVIg 0.5 g/kg IV × 1回 + ミコフェノール酸 20 mg/kg PO q12h")]
        assert "mycophenolate" in ids
        # and the full spelling still resolves to the same entry
        ids2 = [h["id"] for h in find_drugs_in_text("ミコフェノール酸モフェチル（MMF）10 mg/kg PO q12h")]
        assert ids2.count("mycophenolate") == 1 and "mycophenolate_mofetil" not in ids2


class TestBatch44SimethiconeTrientineOlopatadine:
    """2026-08 12th referenced-but-absent sweep: simethicone (37 dosed GI-stasis
    references across 6 herbivore/small-mammal species), trientine (the named
    second-line copper chelator in the canine copper-hepatopathy entries) and
    olopatadine 0.1% ophthalmic were absent; DOCP turned out to be present
    already (desoxycorticosterone) — only the bare acronym failed to resolve,
    fixed via _KATAKANA_VARIANT_ALIASES."""

    def test_simethicone_present_with_herbivore_stasis_dosing(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("simethicone")
        assert d is not None, "simethicone missing from formulary"
        # luminal-only action is the defining safety fact
        assert "not absorbed" in d["mechanism"].lower()
        assert "吸収されない" in d["mechanism_ja"]
        for sp in ("rabbit", "guinea_pig", "chinchilla", "hamster", "dog", "cat"):
            info = d["species_info"][sp]
            assert (info.get("dosage") or "").strip() and (info.get("dosage_ja") or "").strip(), sp
        # adjunct-not-substitute + obstruction caveat must be stated
        assert "閉塞" in d["contraindications_ja"]
        ids = [h["id"] for h in find_drugs_in_text("ガス軽減：シメチコン40-50mg/kg PO q6-8h")]
        assert "simethicone" in ids

    def test_trientine_present_as_second_line_copper_chelator(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("trientine")
        assert d is not None, "trientine missing from formulary"
        dog = d["species_info"]["dog"]
        assert "10-15 mg/kg" in dog["dosage"] and "10-15 mg/kg" in dog["dosage_ja"]
        # empty-stomach administration and penicillamine relationship are defining facts
        assert "空腹時" in dog["dosage_ja"]
        assert "ペニシラミン" in d["mechanism_ja"]
        interactions = {i["drug"].lower(): i for i in d["drug_interactions"]}
        assert any("zinc" in k for k in interactions)
        ids = [h["id"] for h in find_drugs_in_text("トリエンチン 10-15 mg/kg PO q12h（空腹時）")]
        assert "trientine" in ids

    def test_olopatadine_present_and_feline_herpes_caveat(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("olopatadine_ophthalmic")
        assert d is not None, "olopatadine missing from formulary"
        cat = d["species_info"]["cat"]
        # FHV-1-first caveat is the defining feline safety fact
        assert "FHV-1" in (cat.get("notes") or "") or "FHV-1" in (cat.get("notes_ja") or "")
        ids = [h["id"] for h in find_drugs_in_text("オロパタジン0.1%点眼 q12h（抗ヒスタミン+マスト細胞安定化）")]
        assert "olopatadine_ophthalmic" in ids

    def test_docp_acronym_resolves_to_existing_entry(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        assert get_drug_by_id("desoxycorticosterone") is not None
        ids = [h["id"] for h in find_drugs_in_text("長期：DOCP（2.2 mg/kg IM q25日）が鉱質コルチコイド第一選択")]
        assert "desoxycorticosterone" in ids


def test_sweep13_acronym_and_word_order_aliases_resolve():
    """2026-08 sweep #13: chelation/hepatoprotectant/fluid texts cite CaEDTA
    (51 refs), UDCA (41 refs), ヘタスターチ and the reversed word order
    カルシウムグルコン酸(塩) (21 refs) — none of which the canonical names
    reduce to, so the related-drug chips silently failed to resolve."""
    from api.drug_dictionary import find_drugs_in_text

    cases = {
        "キレート療法：CaEDTA 75 mg/kg IV slow q12h×5日": "calcium_edta",
        "UDCA 10-15 mg/kg PO q24h: 利胆作用": "ursodiol",
        "膠質液（ヘタスターチ 10-20 mL/kg/日）で循環血液量を回復": "hetastarch",
        "カルシウムグルコン酸23% 250-500 mL IV slow": "calcium_gluconate",
        "カルシウムグルコン酸塩100 mg/kg ICe q12h": "calcium_gluconate",
    }
    for text, expected in cases.items():
        ids = [h["id"] for h in find_drugs_in_text(text)]
        assert expected in ids, (text, ids)
    # precision guards: generic mentions must not produce chips
    for text in ("カルシウム補給を行う", "educated guess による経験的治療"):
        ids = [h["id"] for h in find_drugs_in_text(text)]
        assert "calcium_gluconate" not in ids and "ursodiol" not in ids, (text, ids)


class TestBatch45FinasterideOsateroneFilgrastim:
    """2026-08 14th referenced-but-absent sweep: the canine BPH entries dose
    finasteride and osaterone acetate verbatim, and 7 entries dose filgrastim
    (rhG-CSF 5 µg/kg SC q24h) — none existed in the formulary. The same sweep
    caught the tylosin mis-transliteration (チロシン = tyrosine, the amino
    acid; the antibiotic is タイロシン) in 6 dog/cat GI entries."""

    def test_finasteride_present_with_bph_dosing_and_teratogenic_warning(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("finasteride")
        assert d is not None, "finasteride missing from formulary"
        dog = d["species_info"]["dog"]
        assert "0.1-0.5 mg/kg" in dog["dosage"] and "0.1-0.5 mg/kg" in dog["dosage_ja"]
        # fertility preservation is the defining clinical fact vs castration
        assert "繁殖" in d["mechanism_ja"] or "精液" in d["mechanism_ja"]
        # teratogenicity / pregnant-handler warning is the defining safety fact
        assert "催奇形" in d["contraindications_ja"]
        assert d["species_info"]["cat"]["safe"] is False
        ids = [h["id"] for h in find_drugs_in_text("フィナステリド 0.1-0.5 mg/kg 経口 24時間ごと")]
        assert "finasteride" in ids
        ids_en = [h["id"] for h in find_drugs_in_text("Finasteride 0.1-0.5 mg/kg PO")]
        assert "finasteride" in ids_en

    def test_osaterone_present_with_seven_day_course_and_cortisol_caveat(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("osaterone")
        assert d is not None, "osaterone missing from formulary"
        dog = d["species_info"]["dog"]
        assert "0.25-0.5 mg/kg" in dog["dosage"] and "7" in dog["dosage"]
        assert "0.25-0.5 mg/kg" in dog["dosage_ja"] and "7日間" in dog["dosage_ja"]
        # transient ACTH/cortisol attenuation is the defining safety fact (SPC)
        assert "ACTH" in (dog.get("notes_ja") or "") or "コルチゾール" in (dog.get("notes_ja") or "")
        ids = [h["id"] for h in find_drugs_in_text("酢酸オサテロン（Ypozane 0.25-0.5 mg/kg PO 7日間）")]
        assert "osaterone" in ids

    def test_filgrastim_present_with_short_course_antibody_warning(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("filgrastim")
        assert d is not None, "filgrastim missing from formulary"
        for sp in ("dog", "cat", "ferret"):
            info = d["species_info"][sp]
            assert "5 µg/kg" in info["dosage"] or "5 μg/kg" in info["dosage"], sp
            assert (info.get("dosage_ja") or "").strip(), sp
        # heterologous-protein antibody formation → short course is the
        # defining safety fact for rhG-CSF in dogs and cats
        assert "抗体" in d["mechanism_ja"] and "抗体" in d["contraindications_ja"]
        ids = [h["id"] for h in find_drugs_in_text("G-CSF（フィルグラスチム5 μg/kg SC q24h）は急性好中球減少に有効")]
        assert "filgrastim" in ids
        # bare acronym in the parvo protocol must also resolve
        ids2 = [h["id"] for h in find_drugs_in_text("組換え犬G-CSF 5 µg/kg SC q24h（重度好中球減少）")]
        assert "filgrastim" in ids2
        # precision guard: GM-CSF is a different cytokine
        assert "filgrastim" not in [h["id"] for h in find_drugs_in_text("GM-CSF投与")]


def test_no_tyrosine_typo_for_tylosin_in_disease_content():
    """The antibiotic tylosin (タイロシン) was mis-transliterated as チロシン
    (tyrosine, the amino acid) in the dog IBD/EPI/SIBO/ARD/CCE and cat EPI
    entries — a wrong drug name a clinician would trip over. Legitimate
    tyrosine-kinase (チロシンキナーゼ) mentions must survive, as must the
    genuine tyrosine amino-acid supplement in the equine anhidrosis entry."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    raw = (root / "diseases_all_species.json").read_text(encoding="utf-8")
    # any non-kinase チロシン immediately followed by a dose is the typo
    assert not re.search(r"チロシン(?!キナーゼ)[（(]?\s*[0-9]", raw), (
        "tylosin must be written タイロシン, not チロシン, in dose contexts"
    )
    assert "チロシン（タイロシン" not in raw

    for mod in ("dog_diseases.py", "cat_diseases.py"):
        src = (root / "api" / "species" / mod).read_text(encoding="utf-8")
        assert not re.search(r"チロシン(?!キナーゼ)", src), mod

    # tylosin itself must resolve so the corrected texts produce drug chips
    from api.drug_dictionary import find_drugs_in_text

    ids = [h["id"] for h in find_drugs_in_text("タイロシン（15-25 mg/kg PO q12h×6-8週）")]
    assert "tylosin" in ids


def test_sweep15_paren_brand_names_resolve_in_text_matcher():
    """2026-08 sweep #15: treatment texts cite Japanese brand names that only
    exist inside the canonical name's paren suffix ("PZIインスリン（プロジンク）",
    "フルニキシンメグルミン（バナミン）") — the stem index strips parens, so
    these references never produced related-drug chips (ProZinc 19 refs,
    コバラミン 22, アポキル/サイトポイント 9 each). Pure-katakana paren parts
    are now indexed at the lowest tier; insulin analogue INN stems and the
    tiludronate transliteration variants resolve via the variant registry."""
    from api.drug_dictionary import find_drugs_in_text

    cases = {
        "プロジンク 0.5-1 IU/動物 SC q12h": "insulin_pzi",
        "ランタス 1 U SC q12h": "insulin_glargine",
        "グラルギン 1-2 U/猫 SC q12h": "insulin_glargine",
        "ベトスリン 0.25 IU/kg SC q12h": "insulin_vetsulin",
        "デテミル 0.1 U/kg SC q12h": "insulin_detemir",
        "ティルドロネート 1 mg/kg IV（ナビキュラー症候群）": "tiludronate",
        "チルドロネート 1 mg/kg IV": "tiludronate",
        "バナミン 1.1 mg/kg IV q12h": "flunixin",
        "セレニア 1 mg/kg SC q24h": "maropitant",
        "ガスコン 40-50 mg/kg PO q6-8h": "simethicone",
        "コバラミン 250 μg SC 週1回": "vitamin_b12",  # 2026-08 第27弾: cobalamin_injection は vitamin_b12 に統合
        "アポキル 0.4-0.6 mg/kg PO q12h": "oclacitinib",
    }
    for text, expected in cases.items():
        ids = [h["id"] for h in find_drugs_in_text(text)]
        assert expected in ids, (text, ids)
    # Precision guards: generic katakana words that appear inside name parens
    # must never chip from ordinary prose (バリウム = barium contrast in every
    # one of its 104 content refs, never the Valium brand).
    for text in (
        "バリウム造影で通過時間を評価",
        "リハビリプログラムを開始",
        "ホルモンインプラントの検討",
        "メトロノミック化学療法へ移行",
        "エキゾチック動物の診療に紹介",
    ):
        ids = [h["id"] for h in find_drugs_in_text(text)]
        assert not ids, (text, ids)


def test_sweep16_brand_paren_skip_fix_and_variant_aliases():
    """2026-08 sweep #15: treatment texts cite ProZinc (プロジンク, 41 refs),
    tiludronate by its standard transliteration (ティルドロネート — canonical
    name_ja uses チルドロン酸), sodium selenite for white-muscle disease, and
    the reversed word order 銀スルファジアジン (47 refs). ProZinc also exposed
    a systemic gap: brand aliases contained only in a name's parenthetical
    suffix were skipped by the brand merge, yet the keyword index strips
    parentheses — so they were unreachable in both search and text matching."""
    from api.drug_dictionary import find_drugs_in_text, search_drugs

    cases = {
        "プロジンク 0.5-1 IU/動物 SC q12hから開始": "insulin_pzi",
        "グラルギン（ランタス）0.25 U/kg SC q12h": "insulin_glargine",
        "ティルドロネート 1 mg/kg IV（ビスホスホネート）": "tiludronate",
        "セレン酸ナトリウム0.05-0.1 mg/kg IM単回": "selenium_vitamin_e",
        "クロルヘキシジン洗浄＋銀スルファジアジンクリーム塗布": "silver_sulfadiazine",
    }
    for text, expected in cases.items():
        ids = [h["id"] for h in find_drugs_in_text(text)]
        assert expected in ids, (text, ids)
    # brand search must also resolve (hiragana input normalised)
    assert any(r["id"] == "insulin_pzi" for r in search_drugs("ぷろじんく"))
    # precision guards: unrelated mentions must not chip
    for text, banned in (
        ("セレギリン 0.5 mg/kg PO q24h", "selenium_vitamin_e"),
        ("ビタミンB12 250 μg SC 週1", "selenium_vitamin_e"),
        ("スルファジアジン銀ではなく全身投与のスルファジアジン 25 mg/kg", None),
    ):
        ids = [h["id"] for h in find_drugs_in_text(text)]
        if banned:
            assert banned not in ids, (text, ids)


class TestBatch46DiazoxideRivaroxabanAntivenomGlucagon:
    """2026-08 15th referenced-but-absent sweep, surfaced by the emergency-tab
    key-drug linkification audit: diazoxide (standard second-line insulinoma
    therapy, 44 treatment refs), rivaroxaban (the only oral factor Xa
    inhibitor — feline ATE emergency key drug), mamushi antivenom (the most
    Japan-clinically-relevant antivenom, an emergency key drug), and glucagon
    (refractory-hypoglycemia CRI, 20 refs) were all absent from the
    formulary."""

    def test_diazoxide_present_with_insulinoma_dosing(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("diazoxide")
        assert d is not None, "diazoxide missing from formulary"
        for sp in ("ferret", "dog"):
            info = d["species_info"][sp]
            assert info["safe"] and "5" in info["dosage"] and "30" in info["dosage"]
            assert info["dosage_ja"]
        # defining safety facts: give with food, never a dextrose substitute
        assert "食事と共に" in d["species_info"]["ferret"]["dosage_ja"]
        assert "50%ブドウ糖" in d["contraindications_ja"]
        ids = [h["id"] for h in find_drugs_in_text("ジアゾキシド 5-30 mg/kg PO q12h を追加")]
        assert "diazoxide" in ids

    def test_rivaroxaban_present_with_curative_dosing_and_bleeding_gates(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("rivaroxaban")
        assert d is not None, "rivaroxaban missing from formulary"
        cat = d["species_info"]["cat"]
        assert "2.5 mg" in cat["dosage"] and "2.5 mg" in cat["dosage_ja"]
        # clopidogrel stays the evidence-based feline first line (FATCAT)
        assert "クロピドグレル" in cat["notes_ja"]
        dog = d["species_info"]["dog"]
        assert "1-2 mg/kg" in dog["dosage"]
        # therapeutic-anticoagulant co-administration must be flagged major
        assert any(
            i.get("severity") == "major" and "heparin" in i.get("drug", "").lower() for i in d["drug_interactions"]
        )
        ids = [h["id"] for h in find_drugs_in_text("リバロキサバン 2.5 mg/頭 PO q24h")]
        assert "rivaroxaban" in ids

    def test_mamushi_antivenom_present_with_anaphylaxis_precautions(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("mamushi_antivenom")
        assert d is not None, "mamushi antivenom missing from formulary"
        dog = d["species_info"]["dog"]
        assert "6,000" in dog["dosage"] and "エピネフリン" in dog["dosage_ja"]
        # supportive-care-first triage note (most canine bites survive without it)
        assert "支持療法" in dog["notes_ja"]
        assert "血清病" in d["side_effects_ja"]
        ids = [h["id"] for h in find_drugs_in_text("マムシ抗毒素血清 1バイアル 緩徐静注")]
        assert "mamushi_antivenom" in ids

    def test_glucagon_present_with_cri_dosing_and_rebound_warning(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("glucagon")
        assert d is not None, "glucagon missing from formulary"
        dog = d["species_info"]["dog"]
        assert "50 ng/kg" in dog["dosage"] and "5-40 ng/kg" in dog["dosage"]
        assert "反跳" in d["side_effects_ja"] or "反跳" in dog["notes_ja"]
        ids = [h["id"] for h in find_drugs_in_text("グルカゴン CRI 5-40 ng/kg/分")]
        assert "glucagon" in ids

    def test_emergency_key_drugs_resolve_to_formulary_links(self):
        """The emergency API must resolve key-drug rows to formulary links so
        the救急 tab's drug names are one-tap navigable; only blood products /
        thrombolytics absent from the formulary may stay unlinked."""
        from api.emergency_api import _resolve_key_drug_links
        from api.emergency_protocols import EMERGENCY_PROTOCOLS

        _resolve_key_drug_links()
        total = linked = 0
        unlinked = []
        by_name = {}
        for p in EMERGENCY_PROTOCOLS:
            for d in p.get("key_drugs", []):
                total += 1
                if d.get("link_name"):
                    linked += 1
                    by_name[d.get("name", "")] = d["link_name"]
                else:
                    unlinked.append(d.get("name", ""))
        assert linked / total >= 0.9, (linked, total, unlinked)
        # combination row must land on the combination entry, not bare ampicillin
        assert "Sulbactam" in by_name.get("Ampicillin/sulbactam", ""), by_name.get("Ampicillin/sulbactam")
        assert "Mamushi" in by_name.get("Mamushi antivenin", "")
        assert "Dextrose" in by_name.get("50% Dextrose", "")
        # blood products stay plain text (no dead-end links)
        assert all(n in {"FFP", "tPA (alteplase)"} for n in unlinked), unlinked


class TestBatch50AndSweep16Parallel:
    """2026-08 audit (16th sweep, parallel session): referenced-but-absent drugs
    (shipped as batch 50 — sibling sessions claimed the 47/48/49 slots first) +
    duplicate-card consolidation + katakana variant aliases."""

    def test_batch50_drugs_present_with_bilingual_dosing(self):
        from api.drug_dictionary import DRUGS

        by_id = {d["id"]: d for d in DRUGS}
        for did in ("memantine", "procarbazine", "phenytoin", "biotin"):
            d = by_id.get(did)
            assert d is not None, f"{did} missing from formulary"
            for sp, info in d["species_info"].items():
                assert (info.get("dosage") or "").strip(), f"{did}/{sp} missing dosage"
                assert (info.get("dosage_ja") or "").strip(), f"{did}/{sp} missing dosage_ja"

    def test_phenytoin_is_cat_unsafe_with_accumulation_warning(self):
        # Cats eliminate phenytoin over 24-108 h — chronic use is hepatotoxic
        # (Plumb's 10th ed). The safety gate must be closed for cats.
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "phenytoin")
        cat = d["species_info"]["cat"]
        assert cat["safe"] is False
        assert "24-108" in cat["dosage_ja"] or "蓄積" in cat["dosage_ja"]
        dog = d["species_info"]["dog"]
        assert "5-10 mg/kg" in dog["dosage"] and "IV" in dog["dosage"]

    def test_procarbazine_cites_muo_and_mopp_regimens(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "procarbazine")
        dog = d["species_info"]["dog"]["dosage"]
        assert "25-50 mg/m²" in dog and "50 mg/m²" in dog
        assert d["category"] == "antineoplastics"

    def test_duplicate_display_cards_are_consolidated(self):
        # hydrocodone_antitussive displayed as a second identical ヒドロコドン
        # card; silymarin / s_adenosylmethionine / vitamin_d3 were near-identical
        # subset twins. All are merged into the richer canonical entry.
        from api.drug_dictionary import DRUGS

        ids = {d["id"] for d in DRUGS}
        for gone in ("hydrocodone_antitussive", "silymarin", "s_adenosylmethionine", "vitamin_d3"):
            assert gone not in ids, f"{gone} should be merged away"
        hydro = next(d for d in DRUGS if d["id"] == "hydrocodone")
        assert "hydrocodone_antitussive" in (hydro.get("aliases") or [])
        # the calcitriol merge must carry the reptile UVB-first rows across
        calc = next(d for d in DRUGS if d["id"] == "calcitriol")
        assert "reptile" in calc["species_info"] and "tortoise" in calc["species_info"]
        # and never a cholecalciferol IU/kg dose mislabeled as calcitriol
        assert "IU/kg" not in (calc["species_info"]["dog"].get("dosage") or "")

    def test_sweep16_variant_aliases_resolve_in_text_matcher(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("メタドン 0.1-0.3 mg/kg IV/IM q4-6h", "methadone"),
            ("ハイドロコドン 0.22 mg/kg PO q8-12h で鎮咳", "hydrocodone"),
            ("毎日の創洗浄+SSDクリーム", "silver_sulfadiazine"),
            ("鉛中毒にはCa-EDTA 75 mg/kg IV slow", "calcium_edta"),
            ("メマンチン（0.3-0.5 mg/kg PO q12h — NMDA拮抗薬）", "memantine"),
            ("フェニトイン5-10 mg/kg IV slow", "phenytoin"),
            ("ビオチン単体 0.5-1.0 mg/kg PO q24h × 2-4週", "biotin"),
        ]
        for text, want in cases:
            hits = [h["id"] for h in find_drugs_in_text(text)]
            assert want in hits, f"{want} not resolved from {text!r}: {hits}"


class TestBatch47ReferencedButAbsentSweep16:
    """2026-08 16th referenced-but-absent sweep (dosage-context katakana token
    audit): haloperidol (avian feather-destructive behavior, 17 refs),
    atovaquone (VetDict's own B. gibsoni / Cytauxzoon protocols name it as
    first-line, 12 refs), primaquine/chloroquine (avian malaria standard
    combination, 20 refs each; primaquine is the only effective drug for
    Babesia felis with a lethal dose only 2x therapeutic), naltrexone
    (self-directed behavior, 9 refs) and N-butylscopolammonium bromide
    (Buscopan — the FDA-approved equine spasmolytic, 10 refs) were absent."""

    def test_batch47_drugs_present_with_bilingual_dosing(self):
        from api.drug_dictionary import get_drug_by_id

        for drug_id, sp in [
            ("haloperidol", "bird"),
            ("atovaquone", "dog"),
            ("primaquine", "cat"),
            ("chloroquine", "bird"),
            ("naltrexone", "dog"),
            ("butylscopolamine", "horse"),
        ]:
            d = get_drug_by_id(drug_id)
            assert d is not None, f"{drug_id} missing from formulary"
            info = d["species_info"][sp]
            assert info["safe"], f"{drug_id}/{sp} should be safe"
            assert info["dosage"].strip(), f"{drug_id}/{sp} missing dosage"
            assert info["dosage_ja"].strip(), f"{drug_id}/{sp} missing dosage_ja"

    def test_primaquine_feline_narrow_margin_is_documented(self):
        """The defining safety fact: feline lethal dose (~1 mg/kg) is only
        twice the therapeutic dose (0.5 mg/kg) — must never be lost."""
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("primaquine")
        cat = d["species_info"]["cat"]
        assert "0.5 mg/kg" in cat["dosage"] and "0.5 mg/kg" in cat["dosage_ja"]
        assert "1 mg/kg" in d["contraindications_ja"]

    def test_atovaquone_fatty_meal_and_combination_documented(self):
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("atovaquone")
        dog = d["species_info"]["dog"]
        assert "13.3" in dog["dosage"] and "アジスロマイシン" in dog["dosage_ja"]
        assert "脂肪" in dog["dosage_ja"]  # fatty-meal absorption requirement
        cat = d["species_info"]["cat"]
        assert "15 mg/kg" in cat["dosage"]  # Cytauxzoon (Cohn 2011)

    def test_buscopan_equine_hr_masking_documented(self):
        """Transient tachycardia masks HR as the colic severity indicator —
        the defining clinical caution for equine Buscopan use."""
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("butylscopolamine")
        horse = d["species_info"]["horse"]
        assert "0.3 mg/kg" in horse["dosage"]
        assert "心拍数" in horse["notes_ja"]
        assert "閉塞" in d["contraindications_ja"] or "イレウス" in d["contraindications_ja"]

    def test_batch47_and_variant_aliases_resolve_in_text_matcher(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("ハロペリドール0.1-0.2mg/kg PO q12h短期使用", "haloperidol"),
            ("アトバコン13.3 mg/kg PO q8h＋アジスロマイシン", "atovaquone"),
            ("プリマキン（1 mg/kg PO q24h×2日）でガメトサイト排除", "primaquine"),
            ("クロロキン（25 mg/kg PO q12h×3日間）が第一選択", "chloroquine"),
            ("ナルトレキソン（1-2 mg/kg PO q12-24h — オピオイド拮抗薬）", "naltrexone"),
            ("ブチルスコポラミン 0.3 mg/kg IV(痙攣性要素)", "butylscopolamine"),
            ("ブスコパン 0.3 mg/kg 緩徐IV", "butylscopolamine"),
            # variant-spelling aliases for existing entries (sweep #16)
            ("プラジクアンテル 5 mg/kg PO/SC/IM 単回が標準", "praziquantel"),
            ("シリマリン（ミルクシスル）50〜100 mg/kg/日 PO", "milk_thistle"),
            ("天然型α-トコフェロール10 IU/kg PO q24h", "vitamin_e"),
            ("アスコルビン酸30-50 mg/kg IV q12h（還元剤）", "vitamin_c_guinea_pig"),
            ("流動パラフィン 0.5 mL/kg 経口（潤滑）", "mineral_oil"),
            ("パラフィンオイル（0.5-1 mL/kg 経口）", "mineral_oil"),
            ("ロイプロリド400-800 μg/kg IM q14-28日", "leuprolide"),
            ("リュープロライド酢酸塩700-800μg/kg IM", "leuprolide"),
            ("パモ酸ピランテル 5-10 mg/kg PO、2-3週間後に再投与", "pyrantel_pamoate"),
            ("鉄デキストラン 10-20 mg/kg IM 単回、または硫酸鉄 4-6 mg/kg PO", "ferrous_sulfate_oral"),
            ("ドンペリドン1.1 mg/kg PO q24h（分娩30日前から開始）", "domperidone"),
            ("ドメペリドン 25-30 mg PO BID-TID", "domperidone"),
        ]
        for text, expected in cases:
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert expected in ids, f"{text!r} -> {ids} (expected {expected})"
        # precision guards — prose words must not resolve to the new entries
        for text in ["ハロー効果の評価", "スコポラミンではなく", "パラフィン包埋標本で確認"]:
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert not ids, f"guard {text!r} unexpectedly resolved {ids}"

    def test_domperidone_canonical_name_is_standard_katakana(self):
        """INN katakana is ドンペリドン (Nauzelin); the entry previously carried
        the mistransliteration ドメペリドン as its canonical name_ja."""
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("domperidone")
        assert d["name_ja"].startswith("ドンペリドン")


class TestCuratedDuplicateDrugCardMergeAug2026:
    """2026-08 audit: 53 duplicate drug cards (same drug split across entries
    whose names differ only by a brand-name/synonym parenthetical, e.g.
    Spironolactone vs Spironolactone (Aldactone), or a second calcitriol entry
    labelled 1,25-Dihydroxyvitamin D3) were consolidated via
    _DRUG_CURATED_MERGE. Canonical dosages are never overwritten; variants
    contribute only missing species. Genuinely distinct formulations
    (extended-release, implants, route-specific dosing) stay separate."""

    def test_merged_variants_no_longer_render_as_second_cards(self):
        from api.drug_dictionary import DRUGS

        ids = {d["id"] for d in DRUGS}
        for gone in [
            "spironolactone_oral",
            "vitamin_d3",
            "silymarin",
            "s_adenosylmethionine",
            "meloxicam_exotic",
            "benazepril_feline",
            "benazepril_ckd",
            "benazepril_heartworm",
            "toceranib_phosphate",
            "adequan_equine",
            "tylosin_oral",
            # brand-first / synonym-name duplicates caught in the second pass
            "palladia_oral",
            "cobalamin_injection",
            "dinoprost",
        ]:
            assert gone not in ids, f"{gone} still a separate card"

    def test_old_ids_resolve_to_canonical_via_alias_table(self):
        from api.drug_dictionary import _DRUG_ALIAS_TO_ID

        assert _DRUG_ALIAS_TO_ID.get("vitamin_d3") == "calcitriol"
        assert _DRUG_ALIAS_TO_ID.get("meloxicam_exotic") == "meloxicam"
        assert _DRUG_ALIAS_TO_ID.get("benazepril_feline") == "benazepril"
        assert _DRUG_ALIAS_TO_ID.get("silymarin") == "milk_thistle"

    def test_canonical_gained_missing_species_and_kept_own_dosage(self):
        from api.drug_dictionary import get_drug_by_id

        # calcitriol absorbed the reptile coverage of the duplicate entry
        calcitriol = get_drug_by_id("calcitriol")
        assert "reptile" in calcitriol["species_info"]
        # canonical's own dog dosage unchanged (2.5-3.5 ng/kg, not 1.5-3.5)
        assert calcitriol["species_info"]["dog"]["dosage"].startswith("2.5")
        # cholecalciferol (a DIFFERENT drug) remains its own entry
        assert get_drug_by_id("cholecalciferol") is not None

    def test_distinct_dose_formulations_stay_separate(self):
        """Variants whose doses genuinely differ (motion-sickness maropitant,
        metronomic chlorambucil, TCC piroxicam, ER diltiazem, implant
        melatonin, oral calcium gluconate) must NOT be merged."""
        from api.drug_dictionary import DRUGS

        ids = {d["id"] for d in DRUGS}
        for kept in [
            "maropitant_travel",
            "chlorambucil_low_dose",
            "piroxicam_bladder",
            "diltiazem_oral",
            "melatonin_implant",
            "calcium_gluconate_oral",
            "lidocaine_systemic",
            "heparin_laminitis",
            "prednisolone_lymphoma",
            "tramadol_lactation",
        ]:
            assert kept in ids, f"{kept} was merged but must stay separate"


class TestBatch48IsoxsuprineBismuthBiotin:
    """2026-08 audit (17th sweep, parallel session — shipped as batch 48): referenced-but-absent agents. The equine
    navicular entries dose isoxsuprine, the ferret/hamster Helicobacter
    triple-therapy entries dose bismuth subsalicylate, and the hoof-quality /
    biotin-deficiency content doses biotin — none had formulary entries."""

    def _by_id(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d["id"] == drug_id:
                return d
        raise AssertionError(f"{drug_id} missing from formulary")

    def test_batch47_present_with_complete_bilingual_dosing(self):
        for drug_id in ("isoxsuprine", "bismuth_subsalicylate", "biotin"):
            d = self._by_id(drug_id)
            assert d.get("name_ja") and d.get("mechanism_ja")
            for sp, info in d["species_info"].items():
                assert (info.get("dosage") or "").strip(), (drug_id, sp)
                assert (info.get("dosage_ja") or "").strip(), (drug_id, sp)

    def test_bismuth_subsalicylate_feline_salicylate_gate(self):
        d = self._by_id("bismuth_subsalicylate")
        cat = d["species_info"]["cat"]
        assert cat["safe"] is False
        assert "サリチル酸" in cat["dosage_ja"]
        ferret = d["species_info"]["ferret"]
        assert "17.5" in ferret["dosage"] and "q8h" in ferret["dosage"]

    def test_isoxsuprine_is_equine_adjunct_with_prohibited_substance_note(self):
        d = self._by_id("isoxsuprine")
        horse = d["species_info"]["horse"]
        assert "0.6" in horse["dosage"]
        assert "FEI" in horse["notes"] or "禁止" in horse["notes_ja"]
        assert d["species_info"]["dog"]["safe"] is False

    def test_biotin_hoof_dose_and_duration(self):
        d = self._by_id("biotin")
        horse = d["species_info"]["horse"]
        assert "15-25" in horse["dosage"]
        assert ("6-9" in horse["dosage_ja"]) or ("6-9" in horse["dosage"])

    def test_batch47_text_matcher_resolution(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = {
            "イソクスプリン 0.6 mg/kg PO q12h": "isoxsuprine",
            "ビスマス次サリチル酸 17.5 mg/kg PO q8h": "bismuth_subsalicylate",
            "ビスマス 17.5 mg/kg PO q12h": "bismuth_subsalicylate",
            "バイオチン（蹄質改善、15-25 mg/日）": "biotin",
            "ビオチン。亜鉛。": "biotin",
        }
        for text, expected in cases.items():
            ids = [d["id"] for d in find_drugs_in_text(text)]
            assert expected in ids, (text, ids)
        # precision guard: B12 must not chip biotin/thiamine
        ids = [d["id"] for d in find_drugs_in_text("ビタミンB12 250 μg SC 週1")]
        assert "biotin" not in ids and "vitamin_b12" in ids, ids


class TestBatch49FluorouracilAndIronAliases:
    """2026-08 16th referenced-but-absent sweep: the equine sarcoid/aural
    plaque/SCC protocols (11 refs) cite topical/intralesional 5-FU yet
    fluorouracil was absent — along with its single most important safety
    fact (lethal to cats by any route). 硫酸鉄 (26 refs) turned out to be an
    alias gap on the existing ferrous_sulfate_oral entry, whose canonical
    name_ja is 硫酸第一鉄."""

    def test_fluorouracil_present_with_feline_lethality_gate(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("fluorouracil")
        assert d is not None, "fluorouracil missing from formulary"
        horse = d["species_info"]["horse"]
        assert horse["safe"] and "5%" in horse["dosage"] and "50 mg/mL" in horse["dosage"]
        assert "サルコイド" in horse["dosage_ja"]
        cat = d["species_info"]["cat"]
        assert cat["safe"] is False
        assert "致死" in cat["dosage_ja"] or "致死" in cat["notes_ja"]
        # accidental topical-cream exposure is the defining small-animal hazard
        assert "誤摂取" in d["species_info"]["dog"]["dosage_ja"] or "誤摂取" in d["species_info"]["dog"]["notes_ja"]
        for text in ("5-FU局所", "局所5-FU軟膏・イミキモド5%", "フルオロウラシル外用"):
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert "fluorouracil" in ids, (text, ids)

    def test_ferrous_sulfate_aliases_resolve_and_horse_iv_ban_documented(self):
        from api.drug_dictionary import find_drugs_in_text, get_drug_by_id

        d = get_drug_by_id("ferrous_sulfate_oral")
        assert d is not None
        ids = [h["id"] for h in find_drugs_in_text("硫酸鉄 4-6 mg/kg PO q24h")]
        assert "ferrous_sulfate_oral" in ids, ids
        # injectable iron entry keeps its own resolution
        ids2 = [h["id"] for h in find_drugs_in_text("鉄デキストラン 10-20 mg/kg IM 単回")]
        assert "iron_dextran" in ids2 and "ferrous_sulfate_oral" not in ids2
        # horse row documents the fatal-IV-iron and foal cautions
        horse = d["species_info"]["horse"]
        assert "静注鉄" in horse["notes_ja"] and "新生子馬" in horse["notes_ja"]
        assert "ferret" in d["species_info"]

    def test_seishoku_saline_shorthand_resolves_with_negative_context_guard(self):
        from api.drug_dictionary import find_drugs_in_text

        for text in (
            "生食または0.05%クロルヘキシジンで洗浄",
            "滅菌生食でそ嚢洗浄",
            "温生食で腸管洗浄",
        ):
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert "normal_saline" in ids, (text, ids)
        # 産生食物 (gas-producing food) / 生食用 (raw food) must never chip saline
        for text in (
            "ガス産生食物の除去（キャベツ、豆類）",
            "生食用の魚は与えない",
        ):
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert "normal_saline" not in ids, (text, ids)
        # a mixed sentence with one real mention still resolves
        ids = [h["id"] for h in find_drugs_in_text("ガス産生食物の除外後、生食で洗浄")]
        assert "normal_saline" in ids

    def test_no_drug_has_string_typed_interactions(self):
        # ethambutol/dihydrostreptomycin shipped drug_interactions as plain
        # strings, which the frontend spread character-by-character into ~130
        # broken one-letter interaction badges. Guard the schema repo-wide.
        from api.drug_dictionary import DRUGS

        offenders = []
        for d in DRUGS:
            di = d.get("drug_interactions")
            if di is None:
                continue
            if not isinstance(di, list):
                offenders.append((d["id"], type(di).__name__))
                continue
            for it in di:
                if not isinstance(it, dict) or "drug" not in it:
                    offenders.append((d["id"], repr(it)[:40]))
                    break
        assert not offenders, offenders


class TestBatch51ReferencedButAbsentSweep17:
    """2026-09 17th referenced-but-absent sweep (dosage-context token audit):
    cannabidiol/CBD was the single most-referenced absent agent (260 mentions —
    behavioural/OA/refractory-epilepsy entries cite McGrath 2019 & Gamble 2018
    doses, yet only a sponsor supplement existed), L-tryptophan (49 behavioural
    refs alongside already-listed L-theanine/alpha-casozepine) and hCG (48
    refs — small-herbivore ovarian cysts, ferret persistent estrus, mare
    ovulation induction) were absent, and mineral_oil lacked the pure-kanji
    和名「鉱物油」(15 refs)."""

    def test_batch51_drugs_present_with_bilingual_dosing(self):
        from api.drug_dictionary import DRUGS

        by_id = {d["id"]: d for d in DRUGS}
        for did in ("cannabidiol", "l_tryptophan", "hcg"):
            d = by_id.get(did)
            assert d is not None, f"{did} missing from formulary"
            for sp, info in d["species_info"].items():
                assert (info.get("dosage") or "").strip(), f"{did}/{sp} missing dosage"
                assert (info.get("dosage_ja") or "").strip(), f"{did}/{sp} missing dosage_ja"

    def test_cannabidiol_safety_facts_and_species_gating(self):
        # Definitional safety facts: adjunct-only, ALT/ALP monitoring, CYP450
        # interaction with phenobarbital; birds/reptiles are explicitly gated
        # off (VetDict's own behavioural content excludes them from CBD use).
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("cannabidiol")
        dog = d["species_info"]["dog"]
        assert "2.5 mg/kg" in dog["dosage"] and "McGrath" in dog["dosage"]
        assert "ALT" in dog["notes_ja"] or "肝酵素" in dog["notes_ja"]
        assert d["species_info"]["bird"]["safe"] is False
        assert d["species_info"]["reptile"]["safe"] is False
        assert any(i["drug"] == "Phenobarbital" for i in d["drug_interactions"])

    def test_l_tryptophan_never_iv_and_serotonin_interactions(self):
        # IV tryptophan is haemolytic in horses (Grimmett & Sillence 2005) and
        # MAO-inhibitor combination risks serotonin syndrome.
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("l_tryptophan")
        assert "静注" in d["contraindications_ja"] or "IV" in d["contraindications"]
        horse = d["species_info"]["horse"]
        assert "溶血" in horse["notes_ja"]
        assert any(i["drug"] == "Selegiline" and i["severity"] == "major" for i in d["drug_interactions"])

    def test_hcg_covers_classic_exotic_and_equine_indications(self):
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("hcg")
        assert "100 IU/kg" in d["species_info"]["guinea_pig"]["dosage"]
        # ferret persistent estrus is the classic exotic indication
        fer = d["species_info"]["ferret"]
        assert "100 IU" in fer["dosage"] and "72" in fer["dosage_ja"]
        horse = d["species_info"]["horse"]
        assert "1,500-3,000 IU" in horse["dosage"] or "1500-3000" in horse["dosage"]
        # serous cysts respond poorly — OHE definitive (guards against
        # presenting hCG as curative for guinea-pig ovarian cysts)
        assert "漿液性" in d["species_info"]["guinea_pig"]["notes_ja"]

    def test_sweep17_aliases_resolve_in_text_matcher(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("CBD（カンナビジオール）2 mg/kg PO q12h", "cannabidiol"),
            ("CBDオイル（0.5-1.0 mg/kg PO q12h、安全性データ限定的）", "cannabidiol"),
            ("CBD oil (1-2 mg/kg PO q12h; limited safety data)", "cannabidiol"),
            ("L-トリプトファン 20 mg/kg PO q24h（セロトニン前駆体）", "l_tryptophan"),
            ("hCG 100 IU/kg IM 単回", "hcg"),
            ("鉱物油 0.5 mL PO q24h × 3日（潤滑）", "mineral_oil"),
        ]
        for text, want in cases:
            hits = [h["id"] for h in find_drugs_in_text(text)]
            assert want in hits, f"{want} not resolved from {text!r}: {hits}"
        # precision guards: GnRH mentions must not chip hCG (bare
        # ゴナドトロピン is a substring of ゴナドトロピン放出ホルモン),
        # and lowercase "hcg" must not match (case-sensitive keyword).
        hits = [h["id"] for h in find_drugs_in_text("GnRH（ゴナドトロピン放出ホルモン）アゴニストのデスロレリン")]
        assert "hcg" not in hits
        assert "hcg" not in [h["id"] for h in find_drugs_in_text("hcg 100 iu")]


class TestBatch53MagnesiumSulfate:
    """2026-09 19th referenced-but-absent sweep: systemic magnesium was absent
    from the formulary — only the fish-bath "Epsom Salt" entry existed, so
    none of the 41 systemic references (MgSO4 colic laxative / grass-tetany
    slow IV in the equine entries, RECOVER torsades bolus, oral MgO 10-20
    g/day headshaking maintenance, avian egg-binding ICe dose) resolved to
    any monograph (Plumb's 10th; Fletcher JVECC 2012 RECOVER; Reed & Bayly
    4th ed)."""

    def test_magnesium_sulfate_present_with_bilingual_dosing(self):
        from api.drug_dictionary import DRUGS

        by_id = {d["id"]: d for d in DRUGS}
        d = by_id.get("magnesium_sulfate")
        assert d is not None, "magnesium_sulfate missing from formulary"
        for sp in ("dog", "cat", "horse", "bird"):
            info = d["species_info"][sp]
            assert (info.get("dosage") or "").strip(), f"{sp} missing dosage"
            assert (info.get("dosage_ja") or "").strip(), f"{sp} missing dosage_ja"
        # RECOVER bolus and the equine laxative/tetany doses are the
        # referenced regimens the disease content cites.
        assert "30 mg/kg" in d["species_info"]["dog"]["dosage"]
        assert "0.5-1 g/kg" in d["species_info"]["horse"]["dosage"]
        assert "MgO" in d["species_info"]["horse"]["dosage"]

    def test_magnesium_sulfate_definitional_safety_facts(self):
        # Rapid IV push causes cardiac arrest, renal excretion mandates
        # dose reduction in renal failure, and calcium gluconate is the
        # named antidote; NMB potentiation is the major interaction.
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id("magnesium_sulfate")
        contra = d["contraindications_ja"]
        assert "急速静注" in contra
        assert "腎" in contra
        assert "グルコン酸カルシウム" in contra
        assert any("Neuromuscular" in i["drug"] and i["severity"] == "major" for i in d["drug_interactions"])

    def test_magnesium_text_resolution_and_epsom_separation(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("MgSO4 1-5 mg/kg ICe併用", "magnesium_sulfate"),
            ("硫酸マグネシウム 0.5-1 g/kg 経鼻投与", "magnesium_sulfate"),
            ("マグネシウム補充: MgO 10 g/日 PO", "magnesium_sulfate"),
            ("酸化マグネシウム30 g PO q24h維持", "magnesium_sulfate"),
        ]
        for text, want in cases:
            hits = [h["id"] for h in find_drugs_in_text(text)]
            assert want in hits, f"{want} not resolved from {text!r}: {hits}"
        # The fish-bath entry keeps its own keyword and the new aliases must
        # not swallow it.
        hits = [h["id"] for h in find_drugs_in_text("エプソムソルト浴 大さじ1/20L")]
        assert "epsom_salt" in hits


class TestBatch54ReferencedAgents:
    """2026-09 20th referenced-but-absent sweep: four agents the site's own
    curated disease content prescribes with explicit doses had no monograph —
    tiopronin (first-line cystine urolith dissolution, ACVIM Lulich 2016),
    diclazuril (FDA-approved EPM alternative, Protazil NADA 141-268),
    isoproterenol (third-degree AV block bridge CRI in dog/cat/horse), and
    diminazene aceturate (the Japan-approved canine babesiosis drug ガナゼック,
    dosed by the equine dourine entry). Two alias gaps were also fixed
    (フェニルエフリン spelling variant; space-separated カルシウム グルコネート)."""

    def test_batch54_agents_present_with_bilingual_dosing(self):
        from api.drug_dictionary import DRUGS

        by_id = {d["id"]: d for d in DRUGS}
        expect = {
            "tiopronin": ("dog",),
            "diclazuril": ("horse", "bird"),
            "isoproterenol": ("dog", "cat", "horse"),
            "diminazene": ("dog", "cat", "horse"),
        }
        for did, species in expect.items():
            d = by_id.get(did)
            assert d is not None, f"{did} missing from formulary"
            for sp in species:
                info = d["species_info"][sp]
                assert (info.get("dosage") or "").strip(), f"{did}/{sp} missing dosage"
                assert (info.get("dosage_ja") or "").strip(), f"{did}/{sp} missing dosage_ja"

    def test_batch54_definitional_safety_facts(self):
        from api.drug_dictionary import get_drug_by_id

        # Diminazene: narrow safety margin — the 3.5 mg/kg cap and the
        # no-repeat rule guard against the classic CNS haemorrhagic necrosis.
        dim = get_drug_by_id("diminazene")
        assert "3.5 mg/kg" in dim["species_info"]["dog"]["dosage"]
        assert "神経毒性" in dim["contraindications_ja"]
        # B. gibsoni relapse caveat keeps atovaquone+azithromycin first-line.
        assert "アトバコン" in dim["species_info"]["dog"]["dosage_ja"]
        # Isoproterenol: digitalis-sensitised myocardium is the major
        # interaction; pacing remains definitive therapy.
        iso = get_drug_by_id("isoproterenol")
        assert any(i["severity"] == "major" and "Digoxin" in i["drug"] for i in iso["drug_interactions"])
        assert "ペースメーカー" in iso["species_info"]["dog"]["dosage_ja"] + iso["species_info"]["dog"]["notes_ja"]
        # Tiopronin: never a substitute for dietary management.
        tio = get_drug_by_id("tiopronin")
        assert "食事療法" in tio["contraindications_ja"]
        assert "15-20 mg/kg" in tio["species_info"]["dog"]["dosage"]
        # Diclazuril: the FDA-approved EPM regimen the entries cite.
        dic = get_drug_by_id("diclazuril")
        assert "1 mg/kg" in dic["species_info"]["horse"]["dosage"]
        assert "28" in dic["species_info"]["horse"]["dosage"]

    def test_batch54_text_resolution_and_alias_fixes(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("チオプロニン（15-20 mg/kg PO q12h）が第一選択", "tiopronin"),
            ("2-MPG (tiopronin) 15-20 mg/kg PO q12h", "tiopronin"),
            ("ジクラズリル1 mg/kg PO q24h × 28日間（Protazil®）", "diclazuril"),
            ("イソプロテレノールCRI（0.04-0.08 μg/kg/min）", "isoproterenol"),
            ("ジミナゼン3.5 mg/kg IM×2回", "diminazene"),
            ("ガナゼック 3.5 mg/kg IM 単回", "diminazene"),
            # Spelling-variant alias: canonical name_ja is フェニレフリン.
            ("フェニルエフリン3 μg/kg/min CRI（脾臓収縮）", "phenylephrine"),
            # Space-separated word order used by the reptile NSHP entries.
            ("カルシウム グルコネート 100 mg/kg PO q24h × 2週", "calcium_gluconate"),
        ]
        for text, want in cases:
            hits = [h["id"] for h in find_drugs_in_text(text)]
            assert want in hits, f"{want} not resolved from {text!r}: {hits}"

    def test_batch54_interaction_checker_resolves_natural_names(self):
        from api.drug_dictionary import resolve_drug_reference

        assert resolve_drug_reference("チオプロニン") == "tiopronin"
        assert resolve_drug_reference("ガナゼック") == "diminazene"
        assert resolve_drug_reference("イソプロテレノール") == "isoproterenol"


def test_sweep20_spaced_calcium_gluconate_resolves():
    """2026-09 sweep #20: the reptile/chelonian NSHP protocols cite the
    space-separated word-order form (カルシウム グルコネート 100 mg/kg PO) which
    neither the canonical name nor the existing word-order aliases reduced to.
    Bare グルコネート must NOT be an alias — it is a substring of
    キニジングルコネート and would mis-chip quinidine contexts."""
    from api.drug_dictionary import find_drugs_in_text

    hits = find_drugs_in_text("Ca・VitD3補充（カルシウム グルコネート 100 mg/kg PO q24h × 2週）")
    ids = {h["id"] for h in hits}
    assert "calcium_gluconate" in ids, ids

    # precision guard: quinidine gluconate stays quinidine-only
    qhits = find_drugs_in_text("キニジングルコネート 0.5-2.2 mg/kg IV slow")
    qids = {h["id"] for h in qhits}
    assert "quinidine" in qids, qids
    assert "calcium_gluconate" not in qids, qids


class TestBatch55ReferencedAgents:
    """2026-09 21st referenced-but-absent sweep: three agents the site's own
    curated disease content prescribes had no monograph — bezafibrate (the
    only fibrate; dog Miniature Schnauzer hyperlipidaemia entry doses it
    5-10 mg/kg PO q24h, De Marco 2017 JVIM), medroxyprogesterone acetate
    (feline eosinophilic keratoconjunctivitis rescue / hamster endometrial
    hyperplasia 50 mg/kg SC; the avian entry explicitly recommends AGAINST it
    — that defining safety profile belongs in the formulary), and the Oncept
    canine melanoma DNA vaccine (USDA-licensed; the disease texts' "1 mL IM"
    was corrected to the 0.4 mL transdermal needle-free label administration).
    Also: ティルドロン酸 spelling variant now resolves to tiludronate, and the
    garbled アルファカソジン was corrected to アルファカソゼピン."""

    def test_batch55_agents_present_with_bilingual_dosing(self):
        from api.drug_dictionary import DRUGS

        by_id = {d["id"]: d for d in DRUGS}
        expect = {
            "bezafibrate": ("dog",),
            "medroxyprogesterone": ("cat", "hamster"),
            "oncept_melanoma_vaccine": ("dog",),
        }
        for did, species in expect.items():
            d = by_id.get(did)
            assert d is not None, f"{did} missing from formulary"
            for sp in species:
                info = d["species_info"][sp]
                assert (info.get("dosage") or "").strip(), f"{did}/{sp} missing dosage"
                assert (info.get("dosage_ja") or "").strip(), f"{did}/{sp} missing dosage_ja"

    def test_batch55_definitional_safety_facts(self):
        from api.drug_dictionary import get_drug_by_id

        # Bezafibrate: secondary-cause workup first; adjunct to (not a
        # substitute for) the low-fat diet.
        bez = get_drug_by_id("bezafibrate")
        assert "甲状腺機能低下" in bez["species_info"]["dog"]["notes_ja"]
        assert "低脂肪食" in bez["species_info"]["dog"]["notes_ja"]
        # MPA: bird use is refused outright (the site's own chronic-egg-laying
        # entry abandons it for GnRH agonists); diabetes induction is the
        # class-defining risk and insulin destabilisation is a major
        # interaction.
        mpa = get_drug_by_id("medroxyprogesterone")
        assert mpa["species_info"]["bird"]["safe"] is False
        assert "デスロレリン" in mpa["species_info"]["bird"]["dosage_ja"]
        assert "糖尿病" in mpa["side_effects_ja"]
        assert any(i["severity"] == "major" and "Insulin" in i["drug"] for i in mpa["drug_interactions"])
        # Oncept: label administration is 0.4 mL transdermal needle-free —
        # never 1 mL IM — and it is an adjunct after locoregional control.
        onc = get_drug_by_id("oncept_melanoma_vaccine")
        assert "0.4 mL" in onc["species_info"]["dog"]["dosage"]
        assert "ニードルフリー" in onc["species_info"]["dog"]["dosage_ja"]
        assert "局所制御" in onc["species_info"]["dog"]["dosage_ja"] + onc["species_info"]["dog"]["notes_ja"]

    def test_batch55_text_matcher_resolution(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("ベザフィブラート5-10 mg/kg PO q24h（フィブラート系）", "bezafibrate"),
            ("ゲムフィブロジル200 mg/dog PO q12h（代替フィブラート）", "bezafibrate"),
            ("酢酸メドロキシプロゲステロン（Depo — 子宮内膜抑制）: 50 mg/kg SC", "medroxyprogesterone"),
            ("メラノーマワクチン（Oncept — USDA承認）: 0.4 mL 経皮", "oncept_melanoma_vaccine"),
            ("ティルドロン酸（Tildren）: 1 mg/kg IV", "tiludronate"),
            ("アルファカソゼピン（Zylkene/ジルケーン）75 mg/cat PO q24h", "alpha_casozepine"),
        ]
        for phrase, want in cases:
            ids = {h["id"] for h in find_drugs_in_text(phrase)}
            assert want in ids, f"{phrase!r} -> {ids}"

    def test_mpa_progestin_class_word_is_not_an_alias(self):
        # 馬繁殖エントリの「プロゲスチン」クラス言及（実剤はアルトレノゲスト）が
        # MPAに誤チップしないこと — class words are never aliases.
        from api.drug_dictionary import find_drugs_in_text

        ids = {h["id"] for h in find_drugs_in_text("プロゲスチン補充（アルトレノゲスト 0.044 mg/kg PO q24h）")}
        assert "medroxyprogesterone" not in ids, ids
        assert "altrenogest" in ids, ids

    def test_no_garbled_oncept_dose_or_casozepine_in_json(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        data = json.loads((root / "diseases_all_species.json").read_text(encoding="utf-8"))
        for e in data:
            for f in ("treatment_ja", "treatment"):
                t = str(e.get(f) or "")
                assert "アルファカソジン" not in t, (e.get("species"), e.get("name"))
                if "Oncept" in t or "メラノーマワクチン" in t:
                    assert "1 mL IM" not in t, (e.get("species"), e.get("name"))


class TestBatch56PropyleneGlycolAndManukaAliases:
    """2026-09 22nd referenced-but-absent sweep: propylene glycol (the oral
    glucogenic that 14 pregnancy-toxemia/ketosis entries dose explicitly,
    plus the canine 50-75% topical keratolytic) had no monograph; cats are
    safe:False (Heinz-body hemolysis — Christopher JAVMA 1989, FDA-banned in
    cat foods). The same sweep found the existing medical-manuka-honey
    monograph (id=silver_honey) unreachable from its 70+ wound-care
    references because only the prefixed canonical names were indexed."""

    def test_propylene_glycol_present_with_bilingual_dosing(self):
        from api.drug_dictionary import DRUGS

        by_id = {d["id"]: d for d in DRUGS}
        d = by_id.get("propylene_glycol")
        assert d is not None, "propylene_glycol missing from formulary"
        for sp in ("rabbit", "guinea_pig", "hamster", "degu", "dog", "exotic_other"):
            info = d["species_info"][sp]
            assert info.get("safe") is True, sp
            assert (info.get("dosage") or "").strip(), f"{sp} missing dosage"
            assert (info.get("dosage_ja") or "").strip(), f"{sp} missing dosage_ja"

    def test_propylene_glycol_cat_heinz_body_gate(self):
        from api.drug_dictionary import get_drug_by_id

        pg = get_drug_by_id("propylene_glycol")
        assert pg["species_info"]["cat"]["safe"] is False
        assert "ハインツ" in pg["species_info"]["cat"]["notes_ja"]
        # glucogenic adjunct, never a dextrose substitute
        assert "ブドウ糖" in pg["species_info"]["rabbit"]["dosage_ja"]

    def test_batch56_text_matcher_resolution(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("プロピレングリコール 1 mL PO q12h", "propylene_glycol"),
            ("Propylene glycol 1-2 mL PO q12h (ketosis treatment)", "propylene_glycol"),
            ("マヌカハニーを患部に塗布し包帯で被覆", "silver_honey"),
            ("Apply manuka honey dressing q24h", "silver_honey"),
            ("medical grade honeyで創傷管理", "silver_honey"),
        ]
        for phrase, want in cases:
            ids = {h["id"] for h in find_drugs_in_text(phrase)}
            assert want in ids, f"{phrase!r} -> {ids}"
        # precision guard: unrelated honey-ish tokens must not chip
        assert not find_drugs_in_text("ハニーワームを給餌して栄養補給")

    def test_batch56_reverse_index_reaches_wound_and_toxemia_entries(self):
        from api.drug_dictionary import find_diseases_for_drug

        assert len(find_diseases_for_drug("silver_honey")) >= 20
        assert len(find_diseases_for_drug("propylene_glycol")) >= 5


class TestBatch57PrednisoneIsotretinoinAndRetinolAlias:
    """2026-09 audit (23rd sweep — first English-token sweep): prednisone was
    prescribed by name in 18 disease entries and warned about inside the
    formulary's own prednisolone entry while having no monograph; isotretinoin
    is dosed in canine sebaceous adenitis / epitheliotropic lymphoma /
    keratoacanthoma entries; 'Retinol' never reached vitamin_a_injectable."""

    def test_prednisone_present_with_species_conversion_gates(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "prednisone")
        # dog: usable, with both dose tiers
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        assert "0.5-1 mg/kg" in dog["dosage"] and "2 mg/kg" in dog["dosage"]
        assert dog["dosage_ja"]
        # cats and horses: conversion-failure gates (definitional facts)
        cat = d["species_info"]["cat"]
        assert cat["safe"] is False
        assert "プレドニゾロン" in cat["dosage_ja"]
        horse = d["species_info"]["horse"]
        assert horse["safe"] is False
        assert "Peroni" in horse["dosage"]
        # NSAID combination stays flagged major
        assert any(i.get("severity") == "major" and "NSAID" in i.get("drug", "") for i in d["drug_interactions"])

    def test_isotretinoin_present_with_teratogen_handling_warning(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "isotretinoin")
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        assert "1-2 mg/kg" in dog["dosage"]
        assert "シルマー" in dog["dosage_ja"]
        # the class-defining safety fact: pregnant owners must not handle
        assert "妊娠" in d["contraindications_ja"]
        assert "teratogen" in d["contraindications"].lower()
        # vitamin A combination flagged major (additive hypervitaminosis A)
        assert any(i.get("severity") == "major" and "Vitamin A" in i.get("drug", "") for i in d["drug_interactions"])

    def test_new_agents_resolve_in_text_matcher_without_shadowing(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = {
            "Prednisone 2 mg/kg PO q24h": "prednisone",
            "プレドニゾン 1 mg/kg PO": "prednisone",
            "Isotretinoin 1-2 mg/kg PO q24h": "isotretinoin",
            "イソトレチノイン 1 mg/kg": "isotretinoin",
            "Retinol 5000 IU/kg": "vitamin_a_injectable",
            "レチノール 5000 IU/kg IM": "vitamin_a_injectable",
        }
        for text, expected in cases.items():
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert expected in ids, (text, ids)
        # prednisolone references must keep resolving to prednisolone, and the
        # new prednisone entry must not appear for them (not a substring).
        ids = [h["id"] for h in find_drugs_in_text("プレドニゾロン 1 mg/kg PO q24h")]
        assert "prednisolone" in ids and "prednisone" not in ids, ids
        ids = [h["id"] for h in find_drugs_in_text("Prednisolone 1 mg/kg PO q24h")]
        assert "prednisolone" in ids and "prednisone" not in ids, ids


class TestBatch58TetanusAntitoxinFlucytosineAndEnAliases:
    """2026-09 audit (24th sweep): tetanus antitoxin was dosed by name in the
    formulary's own dog/horse Tetanus entries (self-referential gap, equine
    flagship); flucytosine is dosed in cat/bird cryptococcosis combination
    entries with a class-defining canine cutaneous-eruption contraindication;
    Cobalamin (EN) / Silibinin / Calcium glubionate never reached the index."""

    def test_tetanus_antitoxin_present_with_theilers_and_test_dose_facts(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "tetanus_antitoxin")
        horse = d["species_info"]["horse"]
        assert horse["safe"] is True
        # therapeutic + prophylactic ranges (Reed & Bayly / Plumb's)
        assert "10,000-50,000" in horse["dosage"] and "1,500-3,000" in horse["dosage"]
        # defining iatrogenic risk of the product: Theiler's disease
        assert "タイラー病" in horse["notes_ja"]
        assert "Theiler" in horse["notes"]
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        assert "100-500 IU/kg" in dog["dosage"]
        # equine-origin serum anaphylaxis → test dose first (documented in the
        # disease entry this monograph resolves)
        assert "試験量" in dog["dosage_ja"] or "試験" in dog["dosage_ja"]
        # passive immunisation only — toxoid given separately (definitional)
        assert "トキソイド" in d["contraindications_ja"]
        assert any("SEPARATE site" in i.get("effect", "") for i in d["drug_interactions"])

    def test_flucytosine_present_with_canine_ten_gate_and_combination_rule(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "flucytosine")
        cat = d["species_info"]["cat"]
        assert cat["safe"] is True
        assert "25-50 mg/kg" in cat["dosage"]
        assert cat["dosage_ja"]
        # class-defining species gate: dogs → severe cutaneous eruption / TEN
        dog = d["species_info"]["dog"]
        assert dog["safe"] is False
        assert "toxic epidermal necrolysis" in dog["dosage"].lower()
        assert "皮膚薬物反応" in dog["dosage_ja"]
        # monotherapy resistance rule is definitional — must appear in
        # contraindications
        assert "単剤" in d["contraindications_ja"]
        assert "monotherapy" in d["contraindications"].lower()
        bird = d["species_info"]["bird"]
        assert bird["safe"] is True and "30-50 mg/kg" in bird["dosage"]

    def test_batch58_agents_and_en_aliases_resolve_in_text_matcher(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = {
            "破傷風抗毒素（TAT）1,500-10,000 IU IV/IM": "tetanus_antitoxin",
            "Tetanus antitoxin 100-500 IU/kg IV/IM": "tetanus_antitoxin",
            "Flucytosine 30-50 mg/kg PO q6-8h": "flucytosine",
            "フルシトシン 125-250 mg/kg": "flucytosine",
            "Cobalamin 250-1500 ug SC q7d": "vitamin_b12",
            "Silibinin (milk thistle extract) 20-50 mg/kg": "milk_thistle",
            "Calcium glubionate 23 mg/mL oral suspension": "calcium_glubionate",
            "グルビオン酸カルシウム 23 mg/mL 経口懸濁液": "calcium_glubionate",
        }
        for text, expected in cases.items():
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert expected in ids, (text, ids)
        # precision guard: the brucellosis serology acronym 2ME-TAT must never
        # chip tetanus antitoxin (bare "TAT" is deliberately NOT indexed)
        ids = [h["id"] for h in find_drugs_in_text("血清学的モニタリング（RSAT/2ME-TAT）")]
        assert "tetanus_antitoxin" not in ids, ids

    def test_flucytosine_amphotericin_pair_reaches_interaction_checker(self):
        # the per-monograph drug_interactions field is display-only; the
        # combination checker reads the curated INTERACTIONS registry, so the
        # cryptococcosis combination pair must be registered there too.
        from api.drug_interactions import find_interactions

        pairs = find_interactions(["flucytosine", "amphotericin_b"])
        assert any({p["drug_a"], p["drug_b"]} == {"flucytosine", "amphotericin_b"} for p in pairs), pairs
        pairs2 = find_interactions(["flucytosine", "cytarabine"])
        assert any({p["drug_a"], p["drug_b"]} == {"flucytosine", "cytarabine"} for p in pairs2), pairs2


class TestBatch59VinorelbineMetyraponePasireotideAndPsgagAliases:
    """2026-09 audit round 25 (English drug-like-token sweep): three true
    monograph gaps (vinorelbine / metyrapone / pasireotide — each cited with
    doses by the formulary's own disease entries) plus the PSGAG alias gap
    (dozens of equine musculoskeletal texts cite ポリ硫酸グリコサミノグリカン(Adequan)
    which never reached the keyword index)."""

    def test_vinorelbine_present_with_lung_rationale_and_neutrophil_gate(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "vinorelbine")
        assert "lung" in d["mechanism"].lower()  # pulmonary concentration rationale
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        assert "15 mg/m²" in dog["dosage"] and "Poirier" in dog["dosage"]
        assert dog["dosage_ja"] and "好中球" in dog["dosage_ja"]
        cat = d["species_info"]["cat"]
        assert cat["safe"] is True and "限定的" in cat["dosage_ja"]

    def test_metyrapone_cat_only_with_trilostane_gate(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "metyrapone")
        cat = d["species_info"]["cat"]
        assert cat["safe"] is True and "65 mg/kg" in cat["dosage"]
        assert "副腎摘出" in cat["dosage_ja"]
        dog = d["species_info"]["dog"]
        assert dog["safe"] is False  # trilostane/mitotane standard in dogs
        assert "トリロスタン" in dog["dosage_ja"]
        # additive adrenal suppression with trilostane is definitional
        assert any("Trilostane" in i.get("drug", "") for i in d["drug_interactions"])

    def test_pasireotide_cat_only_with_insulin_hypoglycemia_rule(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "pasireotide")
        cat = d["species_info"]["cat"]
        assert cat["safe"] is True
        assert "0.03 mg/kg" in cat["dosage"] and "Scudder" in cat["dosage"]
        assert "Gostelow" in cat["dosage"]  # LAR evidence
        assert "低血糖" in cat["dosage_ja"]
        # sst5 receptor rationale (why octreotide fails in cats) is definitional
        assert "sst5" in d["mechanism"]
        dog = d["species_info"]["dog"]
        assert dog["safe"] is False
        assert any(i.get("severity") == "major" and "Insulin" in i.get("drug", "") for i in d["drug_interactions"])

    def test_batch59_agents_and_aliases_resolve_in_text_matcher(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = {
            "Vinorelbine 15-18 mg/m² IV weekly": "vinorelbine",
            "ビノレルビン 15 mg/m2 IV": "vinorelbine",
            "Metyrapone 65 mg/kg PO q12h": "metyrapone",
            "Pasireotide 0.03 mg/kg SC q12h": "pasireotide",
            # PSGAG alias gap — equine module word-order variant + Latin paren brand
            "ポリ硫酸グリコサミノグリカン(Adequan)で軟骨を保護": "polysulfated_glycosaminoglycan",
            "Adequan (PSGAG) 4.4 mg/kg (2 mg/lb) IM twice weekly": "polysulfated_glycosaminoglycan",
            # English chemical names that lived only in paren suffixes
            "Glargine (Lantus) 1-2 IU/cat SC q12h": "insulin_glargine",
            "Acetylcysteine 5-10 mg/kg PO q12h": "n_acetylcysteine",
            "Tryptophan supplementation 20 mg/kg PO": "l_tryptophan",
        }
        for text, expected in cases.items():
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert expected in ids, (text, ids)

    def test_adequan_label_dose_transcription_fixed_in_json(self):
        # Adequan Canine label is 2 mg/lb (4.4 mg/kg); the JSON previously
        # carried the half-dose mistranscription "Adequan 2 mg/kg".
        import json
        import os

        path = os.path.join(os.path.dirname(__file__), "..", "diseases_all_species.json")
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        assert "Adequan (PSGAG) 2 mg/kg" not in raw
        assert "Adequan 2 mg/kg" not in raw
        # the cat FIC GAG-repletion dose (12.5 mg SC) is a different, correct
        # study dose and must be preserved
        json.loads(raw)  # file must remain valid JSON
        assert "12.5 mg SC" in raw

    def test_variant_aliases_reach_interaction_checker_resolver(self):
        # _KATAKANA_VARIANT_ALIASES previously fed only the text-matcher
        # keyword index; the interaction checker's resolve_drug_reference read
        # per-entry search_aliases only, so "PSGAG"/"UDCA"/"マヌカハニー" were
        # unknown there despite resolving in treatment texts.
        from api.drug_dictionary import resolve_drug_reference

        assert resolve_drug_reference("PSGAG") == "polysulfated_glycosaminoglycan"
        assert resolve_drug_reference("ポリ硫酸グリコサミノグリカン") == "polysulfated_glycosaminoglycan"
        assert resolve_drug_reference("UDCA") == "ursodiol"
        assert resolve_drug_reference("マヌカハニー") == "silver_honey"


class TestBatch60Methazolamide:
    """2026-09 audit (25th sweep, parallel session — renumbered batch 60 on merge): methazolamide was dosed by name in the
    formulary's own canine glaucoma flagship ("methazolamide 2-4 mg/kg PO
    q12h"), hedgehog glaucoma, and small-mammal glaucoma guidance — with the
    canine text even comparing it favourably against acetazolamide — yet only
    acetazolamide had a monograph (self-referential gap)."""

    def test_methazolamide_present_with_cai_class_safety_facts(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "methazolamide")
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        assert "2-4 mg/kg" in dog["dosage"]
        assert dog["dosage_ja"] and "2-4 mg/kg" in dog["dosage_ja"]
        # class-defining fact: systemic + topical CAI gives no additive IOP
        # benefit — the combination rule must be stated (Gelatt's 6th ed)
        assert "ドルゾラミド" in dog["notes_ja"]
        assert "no additional iop" in dog["notes"].lower()
        # cats: lower dose, hypokalemia-prone, topical CAI preferred
        cat = d["species_info"]["cat"]
        assert cat["safe"] is True and "1-2 mg/kg" in cat["dosage"]
        assert "ドルゾラミド" in cat["dosage_ja"]
        # hedgehog dose matches the formulary's own hedgehog glaucoma entry
        hh = d["species_info"]["hedgehog"]
        assert hh["safe"] is True and "2-4 mg/kg" in hh["dosage"]
        # hepatic contraindication (ammonia excretion) is definitional for CAIs
        assert "肝" in d["contraindications_ja"]
        assert "hepatic" in d["contraindications"].lower()
        # salicylate interaction must be major
        assert any(
            "salicylate" in (i.get("drug", "") + i.get("effect", "")).lower() and i.get("severity") == "major"
            for i in d["drug_interactions"]
        )

    def test_methazolamide_resolves_in_text_matcher_and_reverse_lookup(self):
        from api.drug_dictionary import find_diseases_for_drug, find_drugs_in_text

        for text in (
            "メタゾラミド（内服）2〜4 mg/kg 12時間毎",
            "Systemic: methazolamide 2-4 mg/kg PO q8-12h",
            "具体的な薬剤目安: methazolamide 2-4 mg/kg PO",
        ):
            ids = [h["id"] for h in find_drugs_in_text(text)]
            assert "methazolamide" in ids, (text, ids)
        # the drug->disease reverse card must not be a dead end
        assert len(find_diseases_for_drug("methazolamide")) >= 3


class TestBatch61IndomethacinAndSweep26Aliases:
    """2026-09 audit (26th sweep): indomethacin — referenced with doses by the
    canine nephrogenic-DI and foal-PDA entries but absent; plus the
    α-prefixed interferon word-order variant and the English 'Albuterol'
    spelling, both unresolvable by the text matcher."""

    def _drug(self, drug_id):
        from api.drug_dictionary import DRUGS

        return next(d for d in DRUGS if d["id"] == drug_id)

    def test_indomethacin_present_with_guardrails(self):
        d = self._drug("indomethacin")
        dog = d["species_info"]["dog"]
        # documented niche use, but NOT offered as a routine/analgesic drug
        assert dog["safe"] is False
        assert "1-2 mg/kg" in dog["dosage"]
        assert "消化管保護" in dog["dosage_ja"]
        cat = d["species_info"]["cat"]
        assert cat["safe"] is False
        horse = d["species_info"]["horse"]
        assert "0.2 mg/kg" in horse["dosage"] and "PDA" in horse["dosage"]
        # bilingual completeness
        for sp in ("dog", "horse"):
            info = d["species_info"][sp]
            assert info["dosage"] and info["dosage_ja"]
        # class-defining interactions present
        drugs = {i["drug"] for i in d["drug_interactions"]}
        assert "Corticosteroids" in drugs and "Other NSAIDs" in drugs

    def test_indomethacin_resolves_from_disease_texts(self):
        from api.drug_dictionary import find_drugs_in_text

        assert any(
            d["id"] == "indomethacin"
            for d in find_drugs_in_text(
                "Indomethacin 1-2 mg/kg PO q12h (reduces prostaglandin-mediated renal blood flow)"
            )
        )
        assert any(
            d["id"] == "indomethacin" for d in find_drugs_in_text("持続性PDA→インドメタシン0.2 mg/kg IV q12h×3回")
        )

    def test_alpha_interferon_word_order_and_albuterol_aliases(self):
        from api.drug_dictionary import find_drugs_in_text

        ids = {d["id"] for d in find_drugs_in_text("PBFD/ポリオーマ→組換えαインターフェロン 1-10万IU/kg SC q24h")}
        assert "interferon_alpha" in ids
        # the ω references must not be stolen by the new aliases
        ids_omega = {d["id"] for d in find_drugs_in_text("インターフェロンω 2.5 MU/kg SC")}
        assert "interferon_omega" in ids_omega and "interferon_alpha" not in ids_omega
        assert any(d["id"] == "salbutamol" for d in find_drugs_in_text("Albuterol inhaler 90 μg per actuation"))

    def test_indomethacin_reaches_pairwise_interaction_checker(self):
        # the per-monograph drug_interactions field is display-only; the
        # pairwise checker consults the curated INTERACTIONS registry —
        # the steroid pairing (the single most dangerous combination for the
        # most ulcerogenic canine NSAID) must be detectable there.
        from api.drug_interactions import find_interactions

        hits = find_interactions(["indomethacin", "prednisolone"])
        assert hits, "indomethacin × prednisolone must be flagged by the registry"


class TestBatch62PrucaloprideNiclosamideBrinzolamide:
    """2026-09 audit (27th sweep): three referenced-but-absent monographs —
    prucalopride (feline megacolon entries prescribe 0.5-2 mg/cat PO q24h as
    the cisapride alternative), niclosamide (hamster R. nana / avian cestode /
    amphibian trematode doses), brinzolamide (avian glaucoma protocol lists
    the topical CAI while only dorzolamide was catalogued)."""

    def _get(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d.get("id") == drug_id:
                return d
        raise AssertionError(f"{drug_id} missing from DRUGS")

    def test_batch62_present_with_bilingual_dosing(self):
        for drug_id in ("prucalopride", "niclosamide", "brinzolamide"):
            d = self._get(drug_id)
            assert d.get("name_ja") and d.get("mechanism_ja")
            for sp, si in (d.get("species_info") or {}).items():
                if si.get("safe"):
                    assert (si.get("dosage") or "").strip(), (drug_id, sp)
                    assert (si.get("dosage_ja") or "").strip(), (drug_id, sp)

    def test_prucalopride_documents_class_defining_facts(self):
        d = self._get("prucalopride")
        # no-hERG selectivity is WHY it replaced cisapride; obstruction is the
        # prokinetic-class contraindication
        assert "hERG" in (d.get("mechanism") or "")
        assert "obstruction" in (d.get("contraindications") or "").lower()
        assert "閉塞" in (d.get("contraindications_ja") or "")
        cat = d["species_info"]["cat"]
        assert "0.5-2" in cat["dosage"]

    def test_niclosamide_is_luminal_only(self):
        d = self._get("niclosamide")
        mech = (d.get("mechanism") or "") + (d.get("mechanism_ja") or "")
        assert "not absorbed" in d.get("mechanism", "") and "吸収" in d.get("mechanism_ja", ""), mech
        assert "Echinococcus" in (d.get("contraindications") or "")
        assert "エキノコックス" in (d.get("contraindications_ja") or "")

    def test_brinzolamide_blocks_systemic_cai_combination(self):
        d = self._get("brinzolamide")
        ix = d.get("drug_interactions") or []
        assert any((i.get("severity") or "") == "major" and "CAI" in (i.get("drug") or "") for i in ix), ix

    def test_batch62_resolves_in_text_matcher_and_reference_resolver(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        cases = {
            "プルカロプリド0.5-2 mg/cat PO q24h（シサプリド代替）": "prucalopride",
            "ニクロサミド 100 mg/kg PO 単回、7日後反復": "niclosamide",
            "ブリンゾラミド1%: 1滴 q8-12h": "brinzolamide",
        }
        for text, want in cases.items():
            ids = {d["id"] for d in find_drugs_in_text(text)}
            assert want in ids, (text, ids)
        # interaction-checker natural language resolution (brand/kana forms)
        assert resolve_drug_reference("レゾロール") == "prucalopride"
        assert resolve_drug_reference("エイゾプト") == "brinzolamide"
        assert resolve_drug_reference("ぷるかろぷりど") == "prucalopride"

    def test_batch62_reverse_disease_lookup_connects(self):
        from api.drug_dictionary import find_diseases_for_drug

        assert find_diseases_for_drug("prucalopride"), "megacolon entries must back-reference"
        assert find_diseases_for_drug("niclosamide"), "cestode entries must back-reference"


class TestDrugUpsertSchemaConformance:
    """The low-memory production path repairs drug-count staleness via
    api.database.upsert_drug — a single drug whose fields don't bind to
    SQLite (e.g. a list-typed contraindications) silently aborts that repair
    (the exception is swallowed at debug level) and the served drug count
    stays stale. Found in the 2026-09 audit when batch 62 briefly shipped
    list contraindications: every catalogued drug must upsert cleanly, and
    upsert_drug itself must serialise list-typed text fields as JSON instead
    of raising."""

    def test_every_drug_upserts_into_a_fresh_schema(self, tmp_path):
        from api.database import get_connection, init_db, upsert_drug
        from api.drug_dictionary import DRUGS

        db = str(tmp_path / "upsert_check.db")
        init_db(db)
        with get_connection(db) as conn:
            for drug in DRUGS:
                upsert_drug(conn, drug)  # must not raise for any entry
            conn.commit()
            count = conn.execute("SELECT COUNT(*) FROM drugs").fetchone()[0]
        assert count == len({d["id"] for d in DRUGS})

    def test_upsert_drug_serialises_list_typed_text_fields(self, tmp_path):
        from api.database import get_connection, init_db, upsert_drug

        db = str(tmp_path / "upsert_list.db")
        init_db(db)
        rogue = {
            "id": "zz_test_list_fields",
            "name": "List Field Probe",
            "name_ja": "リスト型フィールド検査",
            "category": "other",
            "contraindications": ["a", "b"],
            "contraindications_ja": ["あ", "い"],
            "side_effects": ["x"],
            "species_info": {"dog": {"safe": True, "dosage": "1 mg/kg", "dosage_ja": "1 mg/kg"}},
        }
        with get_connection(db) as conn:
            upsert_drug(conn, rogue)  # hardened path: JSON-dumps, no raise
            conn.commit()
            row = conn.execute("SELECT contraindications FROM drugs WHERE id='zz_test_list_fields'").fetchone()
        assert row is not None and "a" in row[0]


class TestFelineGabapentinDetail:
    """2026-09 developer request: the feline gabapentin row was two thin lines
    while gabapentin is a feline flagship drug with three distinct
    evidence-based use patterns (fixed-dose pre-visit anxiolysis, chronic
    OA/neuropathic pain titration, CKD dose reduction). The enriched
    monograph must keep the study-anchored numbers and safety pearls."""

    def _gaba(self):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d.get("id") == "gabapentin":
                return d
        raise AssertionError("gabapentin missing")

    def test_cat_row_carries_three_use_patterns_with_citations(self):
        cat = self._gaba()["species_info"]["cat"]
        # fixed-dose pre-visit protocol (van Haaften 2017; ISFM/AAFP 2022)
        assert "50-100 mg/頭" in cat["dosage_ja"] and "van Haaften" in cat["dosage_ja"]
        assert "ISFM/AAFP" in cat["dosage_ja"]
        # chronic OA titration (Guedes 2018: 10 mg/kg q12h)
        assert "Guedes" in cat["dosage_ja"] and "10 mg/kg" in cat["dosage_ja"]
        # CKD ~50% reduction (renal excretion; Quimby PK)
        assert "50%" in cat["dosage_ja"] and "Quimby" in cat["dosage_ja"]
        # EN mirror carries the same three patterns
        assert "van Haaften" in cat["dosage"] and "Guedes" in cat["dosage"] and "Quimby" in cat["dosage"]

    def test_cat_notes_carry_safety_pearls(self):
        cat = self._gaba()["species_info"]["cat"]
        assert "キシリトール" in cat["notes_ja"], "xylitol oral-solution warning required"
        assert "血圧" in cat["notes_ja"], "BP-interpretation caveat required"
        assert "漸減" in cat["notes_ja"], "chronic-use taper guidance required"
        assert "xylitol" in cat["notes"].lower()

    def test_dog_row_gains_situational_anxiety_and_xylitol_warning(self):
        dog = self._gaba()["species_info"]["dog"]
        assert "状況性不安" in dog["dosage_ja"] and "トラゾドン" in dog["dosage_ja"]
        assert "キシリトール" in dog["notes_ja"] and "xylitol" in dog["notes"].lower()

    def test_exotic_patch_rows_survive_enrichment(self):
        # batch 3/5 patches supply the exotic rows — the rewrite of dog/cat
        # must not disturb them.
        si = self._gaba()["species_info"]
        for sp in ("guinea_pig", "hamster", "hedgehog", "chinchilla"):
            assert si.get(sp, {}).get("dosage"), sp


class TestHighFrequencyDrugDetailBatch2:
    """第46弾: gabapentin-style enrichment of six more high-frequency drugs
    (mirtazapine, trazodone, buprenorphine, methimazole, amlodipine,
    pimobendan). Each monograph must keep its study-anchored protocols and
    class-defining safety pearls, bilingually."""

    def _drug(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d.get("id") == drug_id:
                return d
        raise AssertionError(f"{drug_id} missing")

    def test_mirtazapine_cat_ckd_interval_and_mirataz_label(self):
        cat = self._drug("mirtazapine")["species_info"]["cat"]
        # CKD cats dose q48h (Quimby PK/crossover), healthy cats q24h
        assert "48時間毎" in cat["dosage_ja"] and "Quimby 2013" in cat["dosage_ja"]
        assert "q48h" in cat["dosage"] and "Quimby" in cat["dosage"]
        # Mirataz label: 2 mg = 1.5-inch ribbon (the old entry said 2 inch)
        assert "1.5インチ" in cat["dosage_ja"] and "Poole 2019" in cat["dosage_ja"]
        assert "1.5-inch" in cat["dosage"]
        assert "2インチ" not in cat["dosage_ja"], "old 2-inch mislabel must stay dead"
        # serotonin-syndrome antidote pearl
        assert "シプロヘプタジン" in cat["notes_ja"] and "cyproheptadine" in cat["notes"].lower()

    def test_trazodone_dog_and_cat_protocols(self):
        si = self._drug("trazodone")["species_info"]
        dog, cat = si["dog"], si["cat"]
        # situational 5-7 mg/kg 1.5-2h pre-trigger + post-op confinement (Gruen 2014)
        assert "5-7 mg/kg" in dog["dosage_ja"] and "Gruen 2014" in dog["dosage_ja"]
        assert "Gruen 2014" in dog["dosage"]
        # cat single 50 mg pre-transport RCT (Stevens 2016)
        assert "50 mg/頭" in cat["dosage_ja"] and "Stevens 2016" in cat["dosage_ja"]
        assert "Stevens 2016" in cat["dosage"]
        # serotonin-syndrome counselling stays
        assert "セロトニン症候群" in dog["notes_ja"]
        # ferret/rabbit patch rows survive the rewrite
        for sp in ("ferret", "rabbit"):
            assert si.get(sp, {}).get("dosage_ja"), sp

    def test_buprenorphine_cat_otm_simbadol_and_dog_otm_caveat(self):
        si = self._drug("buprenorphine")["species_info"]
        cat, dog = si["cat"], si["dog"]
        # OTM route rationale + Simbadol 0.24 mg/kg SC q24h with 6x-concentration guard
        assert "口腔粘膜" in cat["dosage_ja"] and "Simbadol" in cat["dosage_ja"]
        assert "0.24 mg/kg" in cat["dosage_ja"] and "6倍濃度" in cat["dosage_ja"]
        assert "0.24 mg/kg" in cat["dosage"] and "Robertson 2005" in cat["dosage"]
        # feline opioid hyperthermia pearl
        assert "高体温" in cat["notes_ja"]
        # dogs: OTM absorption is poor (Ko 2011) — parenteral preferred
        assert "Ko 2011" in dog["dosage_ja"] and "Ko 2011" in dog["dosage"]
        # ceiling-effect escalation guidance
        assert "メサドン" in dog["notes_ja"] or "メサドン" in cat["notes_ja"]
        # exotic rows survive
        for sp in ("guinea_pig", "chinchilla", "hedgehog", "ferret"):
            assert si.get(sp, {}).get("dosage_ja"), sp

    def test_methimazole_cat_monitoring_transdermal_and_renal_masking(self):
        cat = self._drug("methimazole")["species_info"]["cat"]
        # low-start + 2-3 week recheck cadence (AAFP 2016)
        assert "AAFP 2016" in cat["dosage_ja"] and "2-3週" in cat["dosage_ja"]
        assert "AAFP 2016" in cat["dosage"]
        # transdermal PLO alternative (Sartor 2004)
        assert "経皮PLO" in cat["dosage_ja"] and "Sartor 2004" in cat["dosage_ja"]
        # stop-vs-reduce rule for serious adverse effects, renal masking,
        # iatrogenic-hypothyroidism survival pearl (Williams 2010)
        assert "中止" in cat["notes_ja"] and "Williams 2010" in cat["notes_ja"]
        assert "腎マスキング" in cat["notes_ja"]
        assert "Williams 2010" in cat["notes"]

    def test_amlodipine_cat_titration_targets_and_dog_raas(self):
        si = self._drug("amlodipine")["species_info"]
        cat, dog = si["cat"], si["dog"]
        # ACVIM 2018 first-line, 0.625 start, SBP <160 target, white-coat caveat
        assert "0.625 mg/頭" in cat["dosage_ja"] and "Acierno 2018" in cat["dosage_ja"]
        assert "<160" in cat["dosage_ja"] and "白衣効果" in cat["dosage_ja"]
        assert "0.625 mg/cat" in cat["dosage"] and "<160" in cat["dosage"]
        # retinal-detachment emergency pearl
        assert "失明" in cat["notes_ja"]
        # dogs: monotherapy activates RAAS — combine with ACEi/telmisartan
        assert "RAAS" in dog["dosage_ja"] and "RAAS" in dog["dosage"]

    def test_pimobendan_dog_epic_criteria_and_cat_lvoto_gate(self):
        si = self._drug("pimobendan")["species_info"]
        dog, cat = si["dog"], si["cat"]
        # EPIC B2 start criteria (LA/Ao ≥1.6, LVIDDN ≥1.7, VHS >10.5) + B1 exclusion
        assert "Boswood 2016" in dog["dosage_ja"] and "LA/Ao" in dog["dosage_ja"]
        assert "LVIDDN" in dog["dosage_ja"] and "B1" in dog["dosage_ja"]
        assert "Boswood 2016" in dog["dosage"] and "PROTECT" in dog["dosage"]
        # fasted administration retained
        assert "1時間前" in dog["dosage_ja"]
        # cat: LVOTO echocardiographic gate before off-label use
        assert "LVOTO" in cat["dosage_ja"] and "Reina-Doreste 2014" in cat["dosage_ja"]
        assert "LVOTO" in cat["dosage"]
        assert "HOCM" in cat["notes_ja"] or "閉塞性HCM" in cat["notes_ja"]

    def test_all_enriched_rows_stay_fully_bilingual(self):
        for drug_id in (
            "mirtazapine",
            "trazodone",
            "buprenorphine",
            "methimazole",
            "amlodipine",
            "pimobendan",
        ):
            si = self._drug(drug_id)["species_info"]
            for sp in ("dog", "cat"):
                row = si.get(sp)
                if row and row.get("safe"):
                    for field in ("dosage", "dosage_ja", "notes", "notes_ja"):
                        assert row.get(field), f"{drug_id}/{sp}/{field} empty"


class TestHighFrequencyDrugDetailBatch3:
    """第47弾: gabapentin-style enrichment of six more high-frequency drugs
    (phenobarbital, levetiracetam, trilostane, cyclosporine, oclacitinib,
    zonisamide). Serum-monitoring protocols, ACTH-stim mechanics and
    class-defining safety pearls must survive, bilingually."""

    def _drug(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d.get("id") == drug_id:
                return d
        raise AssertionError(f"{drug_id} missing")

    def test_phenobarbital_serum_monitoring_protocol(self):
        si = self._drug("phenobarbital")["species_info"]
        dog, cat = si["dog"], si["cat"]
        # 2-week recheck, 15-35 target, proportional adjustment, ALP-induction pearl
        assert "15-35" in dog["dosage_ja"] and "2週間後" in dog["dosage_ja"]
        assert "Levitski" in dog["dosage_ja"] and "比例計算" in dog["dosage_ja"]
        assert "15-35" in dog["dosage"] and "ALP" in dog["dosage"]
        assert "ALP" in dog["dosage_ja"] and "胆汁酸" in dog["dosage_ja"]
        # taper rule + CYP induction pearl in notes
        assert "漸減" in dog["notes_ja"] and "CYP450" in dog["notes_ja"]
        # cat: first-line status + 15-30 target (Finnerty 2014)
        assert "第一選択" in cat["dosage_ja"] and "15-30" in cat["dosage_ja"]
        assert "Finnerty" in cat["dosage"]

    def test_levetiracetam_pb_clearance_and_pulse_protocol(self):
        si = self._drug("levetiracetam")["species_info"]
        dog, cat = si["dog"], si["cat"]
        # PB co-administration doubles clearance -> raise dose, not abandon
        assert "Moore 2011" in dog["dosage_ja"] and "半減" in dog["dosage_ja"]
        assert "Moore 2011" in dog["dosage"]
        # cluster pulse: 60 mg/kg load then 20 mg/kg q8h (Packer 2015)
        assert "60 mg/kg" in dog["dosage_ja"] and "Packer 2015" in dog["dosage_ja"]
        # monitoring pearl: routine levels unnecessary (wide index)
        assert "血中濃度測定は通常不要" in dog["notes_ja"]
        assert "Volk 2008" in dog["notes_ja"], "honeymoon-effect pearl required"
        # cat CKD reduction
        assert "CKD" in cat["dosage_ja"] and "Bailey 2008" in cat["dosage_ja"]

    def test_trilostane_acth_stim_mechanics_and_stop_rule(self):
        si = self._drug("trilostane")["species_info"]
        dog, cat = si["dog"], si["cat"]
        # 4-6h post-pill timing, 1.45-5.4 target, 10-14 day recheck, with food
        assert "投薬後4-6時間" in dog["dosage_ja"] and "1.45-5.4" in dog["dosage_ja"]
        assert "10-14日後" in dog["dosage_ja"] and "食事と共に" in dog["dosage_ja"]
        assert "POST-PILL" in dog["dosage"] and "1.45-5.4" in dog["dosage"]
        # pre-pill cortisol alternative (Macfarlane 2016)
        assert "Macfarlane 2016" in dog["dosage_ja"]
        # stop rule + owner skip-dose counselling
        assert "中止" in dog["notes_ja"] and "スキップ" in dog["notes_ja"]
        # cat q12h with citation (was q24h)
        assert "12時間毎" in cat["dosage_ja"] and "Mellett Keith" in cat["dosage_ja"]

    def test_cyclosporine_slow_onset_taper_and_feline_toxoplasma(self):
        d = self._drug("cyclosporine")
        dog, cat = d["species_info"]["dog"], d["species_info"]["cat"]
        # slow onset + bridge + taper schedule
        assert "4-8週" in dog["dosage_ja"] and "オクラシチニブ" in dog["dosage_ja"]
        assert "週2回" in dog["dosage_ja"] and "Steffan 2006" in dog["dosage_ja"]
        assert "4-8 weeks" in dog["dosage"] and "Steffan 2006" in dog["dosage"]
        # ketoconazole dose-sparing documented as deliberate interaction
        assert "ケトコナゾール" in dog["dosage_ja"] and "節約" in dog["dosage_ja"]
        # atopy needs no blood levels
        assert "血中濃度測定は不要" in dog["notes_ja"]
        # feline toxoplasma pearls
        assert "トキソプラズマ" in cat["notes_ja"] and "生肉" in cat["notes_ja"]
        assert "Lappin" in cat["notes"] and "toxoplasmosis" in cat["notes"].lower()
        # contraindication no longer flatly bans the therapeutic keto combo
        assert "意図的" in d["contraindications_ja"]

    def test_oclacitinib_stepdown_rule_and_feline_metabolism(self):
        si = self._drug("oclacitinib")["species_info"]
        dog, cat = si["dog"], si["cat"]
        # 14-day cap then q24h; >=12 months; allergy-testing non-interference
        assert "最長14日間" in dog["dosage_ja"] and "24時間毎" in dog["dosage_ja"]
        assert "12ヶ月齢以上" in dog["dosage_ja"]
        assert "干渉しない" in dog["dosage_ja"] and "Olivry" in dog["dosage_ja"]
        assert "MAXIMUM of 14 days" in dog["dosage"] and "Cosgrove 2013" in dog["dosage"]
        # symptomatic-control pearl
        assert "再燃" in dog["notes_ja"]
        # cats need continued q12h (Lopes 2019); steroids/ciclosporin stay first-line
        assert "12時間毎の継続" in cat["dosage_ja"] and "Lopes 2019" in cat["dosage_ja"]
        assert "第一選択" in cat["dosage_ja"]

    def test_zonisamide_pb_double_dose_and_feline_once_daily(self):
        si = self._drug("zonisamide")["species_info"]
        dog, cat = si["dog"], si["cat"]
        # PB co-med doubles clearance -> 10 mg/kg start; 10-40 target; Consave
        assert "10 mg/kg q12h で開始" in dog["dosage_ja"] and "Orito 2008" in dog["dosage_ja"]
        assert "10-40" in dog["dosage_ja"] and "コンセーブ" in dog["dosage_ja"]
        assert "10-40" in dog["dosage"] and "Orito 2008" in dog["dosage"]
        # sulfa + KCS/Schirmer pearl
        assert "サルファ" in dog["notes_ja"] and "シルマー" in dog["notes_ja"]
        # cat once-daily via 33h half-life
        assert "24時間毎" in cat["dosage_ja"] and "Hasegawa 2008" in cat["dosage_ja"]
        assert "q24h" in cat["dosage"]

    def test_batch3_rows_bilingual_and_patch_rows_survive(self):
        expectations = {
            "phenobarbital": ("horse", "rabbit", "chinchilla"),
            "levetiracetam": ("bird", "rabbit", "ferret"),
            "trilostane": ("ferret", "horse"),
            "cyclosporine": ("horse", "rabbit", "ferret"),
            "oclacitinib": ("ferret", "rabbit"),
            "zonisamide": ("horse",),
        }
        for drug_id, extras in expectations.items():
            si = self._drug(drug_id)["species_info"]
            for sp in ("dog", "cat"):
                row = si.get(sp)
                if row and row.get("safe"):
                    for field in ("dosage", "dosage_ja", "notes", "notes_ja"):
                        assert row.get(field), f"{drug_id}/{sp}/{field} empty"
            for sp in extras:
                assert si.get(sp, {}).get("dosage_ja"), f"{drug_id}/{sp} patch row lost"


class TestBatch63PhysostigmineTilmicosinAtorvastatin:
    """2026-09 audit (28th sweep): three referenced-but-absent monographs —
    physostigmine (the formulary's own toxicology protocols dose it for
    anticholinergic toxicity and refractory ivermectin coma — the
    self-referential antidote gap), tilmicosin (goat/pig mycoplasma entries
    dose it; injection is fatal in swine/horses and IV is fatal in ALL
    species), atorvastatin (avian aortic rupture/thromboembolism entries dose
    the statin for psittacine atherosclerosis)."""

    def _get(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d.get("id") == drug_id:
                return d
        raise AssertionError(f"{drug_id} missing from DRUGS")

    def test_batch63_present_with_bilingual_dosing(self):
        for drug_id in ("physostigmine", "tilmicosin", "atorvastatin"):
            d = self._get(drug_id)
            assert d.get("name_ja") and d.get("mechanism_ja")
            assert isinstance(d.get("drug_interactions"), list)
            for sp, si in (d.get("species_info") or {}).items():
                if si.get("safe"):
                    assert (si.get("dosage") or "").strip(), (drug_id, sp)
                    assert (si.get("dosage_ja") or "").strip(), (drug_id, sp)

    def test_physostigmine_defining_safety_facts(self):
        d = self._get("physostigmine")
        # BBB penetration (vs quaternary neostigmine) is the raison d'être
        assert "血液脳関門" in d["mechanism_ja"]
        assert "blood-brain barrier" in d["mechanism"]
        # OP/carbamate cases are the hard contraindication
        assert "有機リン" in d["contraindications_ja"]
        assert "carbamate" in d["contraindications"].lower()
        # atropine rescue must be documented as an interaction row
        drugs = " ".join(r.get("drug", "") for r in d["drug_interactions"])
        assert "Atropine" in drugs and "Organophosphates" in drugs

    def test_tilmicosin_species_fatality_gates(self):
        d = self._get("tilmicosin")
        assert d["species_info"]["horse"]["safe"] is False
        assert d["species_info"]["dog"]["safe"] is False
        assert d["species_info"]["cat"]["safe"] is False
        # IV-fatal-in-all-species and swine-injection-fatal gates
        assert "静脈内投与" in d["contraindications_ja"]
        assert "fatal" in d["contraindications"].lower()
        goat = d["species_info"]["exotic_other"]
        assert "単回" in goat["dosage_ja"] and "静注は絶対不可" in goat["dosage_ja"]
        assert "SINGLE" in goat["dosage"]
        # human self-injection warning must survive edits
        assert "誤自己注射" in goat["notes_ja"] or "誤自己注射" in d["contraindications_ja"]
        # epinephrine worsens swine lethality — not a rescue
        drugs = " ".join(r.get("drug", "") for r in d["drug_interactions"])
        assert "Epinephrine" in drugs

    def test_tilmicosin_dangerous_slow_injection_text_removed(self):
        # The caprine entry used to read 「注射は心毒性→緩徐投与」 which
        # implied a repeatable slow injection; IV is fatal in every species.
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        raw = (root / "diseases_all_species.json").read_text(encoding="utf-8")
        assert "注射は心毒性→緩徐投与" not in raw
        assert "injection→cardiotoxicity risk, administer slowly" not in raw
        assert "静注は全種で致死的" in raw
        assert "IV administration is fatal in ALL species" in raw

    def test_atorvastatin_avian_honest_framing_and_azole_interaction(self):
        d = self._get("atorvastatin")
        bird = d["species_info"]["bird"]
        # honest evidence framing: PK caveat + diet-first message
        assert "Beaufrère" in bird["dosage"] and "Beaufrère" in bird["dosage_ja"]
        assert "エビデンスは限定的" in bird["dosage_ja"]
        # the azole (itraconazole) CYP3A4 interaction is the daily-relevant one
        rows = d["drug_interactions"]
        azole = [r for r in rows if "traconazole" in r.get("drug", "")]
        assert azole and azole[0]["severity"] == "major"

    def test_batch63_resolves_in_text_matcher_and_checker(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        cases = {
            "physostigmine": "フィゾスチグミン 0.06 mg/kg IV — 議論あり",
            "tilmicosin": "チルミコシン 10 mg/kg SC 単回",
            "atorvastatin": "Atorvastatin 0.3-1 mg/kg PO q24h (extrapolated)",
        }
        for drug_id, phrase in cases.items():
            ids = [h["id"] for h in find_drugs_in_text(phrase)]
            assert drug_id in ids, (drug_id, ids)
        assert resolve_drug_reference("ミコチル") == "tilmicosin"
        assert resolve_drug_reference("リピトール") == "atorvastatin"
        assert resolve_drug_reference("エゼリン") == "physostigmine"


class TestBatch64EdrophoniumRiboflavin:
    """2026-09 audit (30th sweep): two referenced-but-absent monographs and one
    alias gap — edrophonium (five of the site's own myasthenia gravis entries
    dose the Tensilon test: 0.1-0.2 mg/kg IV, cat 0.25-0.5 mg total),
    riboflavin/B2 (dedicated Riboflavin Deficiency disease entries in bird AND
    parakeet dose it 0.5-1 mg/kg PO q24h / 3-10 mg/kg feed, and the equine
    riboflavin-responsive MADD entry references supplementation), and the
    hydroxyurea kanji-compound spelling ヒドロキシ尿素 used by five exotic
    polycythemia protocols that never reached the keyword index."""

    def _get(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d.get("id") == drug_id:
                return d
        raise AssertionError(f"{drug_id} missing from DRUGS")

    def test_batch64_present_with_bilingual_dosing(self):
        for drug_id in ("edrophonium", "riboflavin_b2"):
            d = self._get(drug_id)
            assert d.get("name_ja") and d.get("mechanism_ja")
            assert isinstance(d.get("drug_interactions"), list)
            for sp, si in (d.get("species_info") or {}).items():
                if si.get("safe"):
                    assert (si.get("dosage") or "").strip(), (drug_id, sp)
                    assert (si.get("dosage_ja") or "").strip(), (drug_id, sp)

    def test_edrophonium_defining_safety_facts(self):
        d = self._get("edrophonium")
        # Diagnostic-only: the 1-2 min duration and the pyridostigmine handoff
        assert "1-2分" in d["mechanism_ja"] or "1-2 min" in d["mechanism"]
        assert "ピリドスチグミン" in d["contraindications_ja"]
        assert "pyridostigmine" in d["contraindications"].lower()
        # Atropine drawn up before every test (cholinergic-crisis rescue)
        dog = d["species_info"]["dog"]
        assert "アトロピン" in dog["notes_ja"]
        # Cats get a fixed low TOTAL dose (0.25-0.5 mg/cat), not mg/kg
        cat = d["species_info"]["cat"]
        assert "0.25-0.5" in cat["dosage_ja"] and "総量" in cat["dosage_ja"]
        # A negative test does not exclude MG (false negatives documented)
        assert "偽陰性" in dog["dosage_ja"]
        # OP/carbamate exclusion carried over from the AChE-inhibitor class
        assert "有機リン" in d["contraindications_ja"]

    def test_riboflavin_curled_toe_and_no_fabricated_horse_dose(self):
        d = self._get("riboflavin_b2")
        bird = d["species_info"]["bird"]
        assert "巻き趾" in bird["dosage_ja"] and "0.5-1 mg/kg" in bird["dosage_ja"]
        assert "3-10 mg" in bird["dosage_ja"]  # feed-level correction
        assert "curled-toe" in bird["dosage"].lower()
        # Horse MADD row must state that no validated equine dose exists
        horse = d["species_info"]["horse"]
        assert "確立されていない" in horse["dosage_ja"]
        assert "no validated equine dose" in horse["dosage"].lower()
        # The lookalike-disease caveat (vit E/Se deficiency, AE) is the only
        # real failure mode and must survive edits
        assert "ビタミンE" in d["contraindications_ja"]

    def test_sweep30_aliases_resolve_in_text_matcher(self):
        from api.drug_dictionary import find_drugs_in_text

        cases = [
            ("ヒドロキシ尿素 30 mg/kg PO q24h で骨髄抑制、CBCモニタ", "hydroxyurea"),
            ("エドロフォニウム試験 0.1-0.2 mg/kg IV（短時間作用型AChE阻害薬）", "edrophonium"),
            ("テンシロン試験で一過性の症状改善", "edrophonium"),
            ("リボフラビン（B2: 3-10 mg/kg 飼料）で趾曲がり症を治療", "riboflavin_b2"),
            ("リボフラビン0.5-1 mg/kg q24h。B群ビタミン補給", "riboflavin_b2"),
        ]
        for text, want in cases:
            ids = [d["id"] for d in find_drugs_in_text(text)]
            assert want in ids, (text, ids)
        # Precision guard: the B2 alias must not steal vitamin B12 mentions
        ids = [d["id"] for d in find_drugs_in_text("ビタミンB12（コバラミン）250 μg SC 週1")]
        assert "riboflavin_b2" not in ids and "vitamin_b12" in ids, ids

    def test_batch64_resolves_in_interaction_checker(self):
        from api.drug_dictionary import resolve_drug_reference

        assert resolve_drug_reference("テンシロン") == "edrophonium"
        assert resolve_drug_reference("エドロフォニウム") == "edrophonium"
        assert resolve_drug_reference("リボフラビン") == "riboflavin_b2"
        assert resolve_drug_reference("ヒドロキシ尿素") == "hydroxyurea"


class TestBatch65HypochloriteAndPheromones:
    """2026-09 第52弾: referenced-but-absent 3剤（次亜塩素酸=1,200+参照で最多の
    未解決・フェリウェイ=FIC MEMOが名指し・アダプティル=犬行動疾患群が名指し）。"""

    def _drug(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d["id"] == drug_id:
                return d
        raise AssertionError(f"{drug_id} not found")

    def test_batch65_agents_present_with_bilingual_dosing(self):
        for drug_id, sp in (
            ("sodium_hypochlorite", "dog"),
            ("feliway_f3", "cat"),
            ("adaptil_dap", "dog"),
        ):
            d = self._drug(drug_id)
            row = d["species_info"][sp]
            assert row.get("dosage") and row.get("dosage_ja"), drug_id
            assert d.get("mechanism_ja") and d.get("contraindications_ja"), drug_id

    def test_hypochlorite_class_defining_safety_facts(self):
        d = self._drug("sodium_hypochlorite")
        # 1:32 dilution + 10-min contact is the parvo standard (Greene 4th ed)
        assert "1:32" in d["species_info"]["dog"]["dosage_ja"]
        assert "10分" in d["species_info"]["dog"]["dosage_ja"]
        # Never-mix-with-ammonia (chlorine gas) is a major interaction
        ints = {i["drug"]: i for i in d["drug_interactions"]}
        ammonia = next(v for k, v in ints.items() if "mmonia" in k)
        assert ammonia["severity"] == "major"
        # Pathogens it does NOT kill are documented (Tyzzer spores, crypto oocysts)
        assert "ティザー" in d["contraindications_ja"]
        assert "クリプトスポリジウム" in d["contraindications_ja"] or "オーシスト" in d["contraindications_ja"]
        # Fish: equipment only, never into stocked water
        assert d["species_info"]["fish"]["safe"] is False
        # Caustic ingestion: emesis is contraindicated
        assert "催吐禁忌" in d["contraindications_ja"]

    def test_pheromones_are_adjuncts_with_honest_evidence(self):
        fel = self._drug("feliway_f3")
        dap = self._drug("adaptil_dap")
        # Honest evidence framing (Frank 2010 systematic review) on both
        assert "Frank" in " ".join(fel.get("references", []))
        assert "Frank" in " ".join(dap.get("references", []))
        # Never sole therapy: MEMO adjunct positioning for FIC
        assert "MEMO" in fel["species_info"]["cat"]["dosage_ja"]
        assert "単独治療" in fel["species_info"]["cat"]["notes_ja"]
        # Species-specific signal documented (no cross-species use implied)
        assert "犬" in fel["contraindications_ja"]
        assert "猫" in dap["species_info"]["dog"]["notes_ja"]

    def test_batch65_resolves_in_text_matcher_and_checker(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        cases = {
            "ケージ消毒（次亜塩素酸1:32）で環境対策": "sodium_hypochlorite",
            "フェリウェイ（合成フェイシャルフェロモン）を設置": "feliway_f3",
            "Adaptil（DAP犬用フェロモン）カラー": "adaptil_dap",
            "アダプティルのディフューザー": "adaptil_dap",
        }
        for text, expect in cases.items():
            ids = [h if isinstance(h, str) else h.get("id") for h in find_drugs_in_text(text)]
            assert expect in ids, (text, ids)
        for q, expect in (
            ("フェリウェイ", "feliway_f3"),
            ("ふぇりうぇい", "feliway_f3"),
            ("アダプティル", "adaptil_dap"),
            ("次亜塩素酸", "sodium_hypochlorite"),
        ):
            assert resolve_drug_reference(q) == expect, q


class TestBatch66OncologyAndZenreliaFix:
    """2026-09 第53弾: 実在しない薬品エントリ「Epofolaner (Zenrelia)」の是正
    （Zenrelia の実体はイルノシチニブ＝JAK阻害薬であり外部寄生虫薬ではない）と、
    エビデンスベースの新規腫瘍薬2剤（ラバクフォサジン/チギラノールチグラート）。"""

    def _drug(self, drug_id):
        from api.drug_dictionary import DRUGS

        for d in DRUGS:
            if d["id"] == drug_id:
                return d
        raise AssertionError(f"{drug_id} not found")

    def test_fabricated_epofolaner_replaced_by_real_ilunocitinib(self):
        from api.drug_dictionary import _DRUG_ALIAS_TO_ID, DRUGS

        # 実在しない「epofolaner」は薬品として存在してはならない
        assert not any(d["id"] == "epofolaner" for d in DRUGS)
        # 旧 id は正しいモノグラフに解決（ブックマーク・URL維持）
        assert _DRUG_ALIAS_TO_ID.get("epofolaner") == "ilunocitinib"
        d = self._drug("ilunocitinib")
        # JAK阻害薬（皮膚科）であり、外部寄生虫薬カテゴリの誤帰属が再発していない
        assert d["category"] != "antiparasitic"
        assert "JAK" in d["mechanism"]
        assert "イソオキサゾリン" not in (d.get("mechanism_ja") or "")
        # 用量とワクチン枠組み警告（ラベル定義的安全事実）
        dog = d["species_info"]["dog"]
        assert "0.6-0.8 mg/kg" in dog["dose"]
        assert "ワクチン" in dog["notes_ja"] and "枠組み警告" in dog["notes_ja"]
        ints = {i["drug"]: i for i in d["drug_interactions"]}
        vac = next(v for k, v in ints.items() if "accine" in k)
        assert vac["severity"] == "major"

    def test_rabacfosadine_present_with_label_defining_safety(self):
        d = self._drug("rabacfosadine")
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        # ラベル用量: 1 mg/kg 30分点滴 q21日 ×5
        assert "1 mg/kg" in dog["dosage"] and "30" in dog["dosage"]
        assert "30分" in dog["dosage_ja"]
        # ウエスティ禁忌（致死的肺線維症の品種素因）は contraindications と notes の両方
        assert "ウエスト・ハイランド" in d["contraindications_ja"]
        assert "肺線維症" in dog["notes_ja"]
        # 猫は使用しない（犬専用ラベル）
        assert d["species_info"]["cat"]["safe"] is False

    def test_tigilanol_tiglate_present_with_mandatory_concomitants(self):
        d = self._drug("tigilanol_tiglate")
        dog = d["species_info"]["dog"]
        # ラベル用量: 0.5 mL/cm³、上限 0.25 mL/kg・総量5 mL、腫瘍 ≤10 cm³
        assert "0.5 mL" in dog["dosage"] and "0.25 mL/kg" in dog["dosage"]
        assert "10 cm³" in dog["dosage_ja"] and "5 mL" in dog["dosage_ja"]
        # 必須併用プロトコル（ステロイド＋H1＋H2）が notes と contraindications に明記
        assert "必須" in dog["notes_ja"] and "ファモチジン" in dog["notes_ja"]
        assert "H1" in d["contraindications"] and "H2" in d["contraindications"]
        # 予定された創形成（作用機序）の飼い主カウンセリング
        assert "脱落" in dog["notes_ja"]
        assert d["species_info"]["cat"]["safe"] is False

    def test_new_agents_resolve_in_text_matcher_and_checker(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        for phrase, drug_id in (
            ("ラバクフォサジン（タノベア — Tanovea、1 mg/kg 30分点滴 q3週）", "rabacfosadine"),
            ("チギラノールチグラート（ステルフォンタ）腫瘍内注射", "tigilanol_tiglate"),
            ("イルノシチニブ（ゼンレリア）0.6-0.8 mg/kg PO q24h", "ilunocitinib"),
            ("Stelfonta single intratumoral injection", "tigilanol_tiglate"),
        ):
            ids = [d["id"] for d in find_drugs_in_text(phrase)]
            assert drug_id in ids, (phrase, ids)
        for token, drug_id in (
            ("タノベア", "rabacfosadine"),
            ("ステルフォンタ", "tigilanol_tiglate"),
            ("ゼンレリア", "ilunocitinib"),
        ):
            hit = resolve_drug_reference(token)
            got = hit.get("id") if isinstance(hit, dict) else hit
            assert got == drug_id, (token, hit)

    def test_disease_content_references_new_agents(self):
        # 鑑別診断・チャット候補カードの関連薬品チップ（同一テキストマッチャー）
        # が疾患→薬品の動線を張ることを、配信テキスト側から検証
        import json

        from api.drug_dictionary import find_drugs_in_text

        with open("diseases_all_species.json", encoding="utf-8") as fh:
            data = json.load(fh)
        by_name = {}
        for d in data:
            if d.get("species") == "Dog":
                by_name.setdefault(d.get("name"), d)
        mct = by_name["Mast Cell Tumor"]
        atopy = by_name["Canine Atopic Dermatitis"]
        assert "チギラノール" in mct["treatment_ja"]
        assert "tigilanol_tiglate" in [x["id"] for x in find_drugs_in_text(mct["treatment_ja"])]
        assert "イルノシチニブ" in atopy["treatment_ja"]
        assert "ilunocitinib" in [x["id"] for x in find_drugs_in_text(atopy["treatment_ja"])]
        # リンパ腫レスキューの garbled「（L-SARN）」は正しいタノベア注記に是正済み
        joined = json.dumps(data, ensure_ascii=False)
        assert "L-SARN" not in joined
        assert "ラバクフォサジン（タノベア" in joined


class TestBatch67Sirolimus:
    """2026-09 第54弾: シロリムス徐放錠（Felycin-CA1）— 猫の心疾患に対する
    史上初のFDA承認薬（2025年条件付き承認、無症候性HCMの心室肥大管理）。"""

    def _drug(self):
        from api.drug_dictionary import DRUGS

        return next(d for d in DRUGS if d["id"] == "sirolimus")

    def test_present_with_label_defining_facts(self):
        d = self._drug()
        cat = d["species_info"]["cat"]
        assert cat["safe"] is True
        # ラベル定義的事実: 0.3 mg/kg 週1回・丸ごと嚥下・2.5 kg未満不可
        assert "0.3 mg/kg" in cat["dosage_ja"]
        assert "週1回" in cat["dosage_ja"]
        assert "分割" in cat["dosage_ja"] or "丸ごと" in cat["dosage_ja"]
        assert "2.5 kg未満" in cat["dosage_ja"]
        assert "once WEEKLY" in cat["dosage"] or "once weekly" in cat["dosage"].lower()
        # 糖尿病・肝疾患禁忌
        assert "糖尿病" in d["contraindications_ja"]
        assert "肝疾患" in d["contraindications_ja"]
        # 条件付き承認の正直なエビデンス枠組み（RAPACAT）
        assert "RAPACAT" in d["mechanism_ja"]
        assert "条件付き承認" in d["mechanism_ja"]

    def test_dog_gated_no_validated_dose(self):
        d = self._drug()
        assert d["species_info"]["dog"]["safe"] is False

    def test_bilingual_completeness(self):
        d = self._drug()
        for sp, info in d["species_info"].items():
            for f in ("dosage", "dosage_ja", "notes", "notes_ja"):
                assert info.get(f), (sp, f)
        assert d["side_effects_ja"] and d["contraindications_ja"]
        assert isinstance(d["drug_interactions"], list)

    def test_matcher_checker_and_disease_linkage(self):
        import json

        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference
        from api.drug_interactions import find_interactions

        # テキストマッチャー（治療チップ経路）
        assert "sirolimus" in [x["id"] for x in find_drugs_in_text("シロリムス徐放錠（Felycin-CA1）0.3 mg/kg PO 週1回")]
        assert "sirolimus" in [x["id"] for x in find_drugs_in_text("ラパマイシン 0.3 mg/kg")]
        # 相互作用チェッカーの自然言語解決 + レジストリ到達
        for q in ("シロリムス", "フェリシン", "felycin", "rapamycin"):
            assert resolve_drug_reference(q) == "sirolimus", q
        pairs = find_interactions(["sirolimus", "diltiazem"])
        assert any(
            {p["drug_a"], p["drug_b"]} == {"sirolimus", "diltiazem"} and p["severity"] == "major" for p in pairs
        ), pairs
        # 疾患側の動線: 猫HCMエントリの治療文がシロリムスに解決する
        with open("diseases_all_species.json") as f:
            data = json.load(f)
        found = []

        def walk(o, sp=None):
            if isinstance(o, dict):
                sp2 = o.get("species", sp)
                if sp2 == "Cat" and o.get("name") == "Hypertrophic Cardiomyopathy (HCM)":
                    found.append(o)
                for v in o.values():
                    walk(v, sp2)
            elif isinstance(o, list):
                for x in o:
                    walk(x, sp)

        walk(data)
        assert found
        hcm = found[0]
        assert "シロリムス" in hcm["treatment_ja"]
        assert "sirolimus" in [x["id"] for x in find_drugs_in_text(hcm["treatment_ja"])]


class TestBatch68Molidustat:
    """2026-09 第55弾: モリデュスタット（Varenzin-CA1）— 猫CKD関連の非再生性
    貧血に対する史上初のFDA承認薬（2023年条件付き承認、獣医療初のHIF-PH阻害薬）。"""

    def _drug(self):
        from api.drug_dictionary import DRUGS

        return next(d for d in DRUGS if d["id"] == "molidustat")

    def test_present_with_label_defining_facts(self):
        d = self._drug()
        cat = d["species_info"]["cat"]
        assert cat["safe"] is True
        # ラベル定義的事実: 5 mg/kg q24h・最長28日・7日休薬・週1回PCV中止ルール
        assert "5 mg/kg" in cat["dosage_ja"]
        assert "28日" in cat["dosage_ja"]
        assert "7日" in cat["dosage_ja"]
        assert "PCV" in cat["dosage_ja"]
        assert "28 days" in cat["dosage"]
        assert "PCV" in cat["dosage"]
        # 鉄充足の前提（ESA系共通の失敗様式）
        assert "鉄" in cat["dosage_ja"] or "鉄" in cat["notes_ja"]
        # 条件付き承認の正直なエビデンス枠組み
        assert "条件付き承認" in d["mechanism_ja"]
        # HIF-PH クラスの定義（内因性EPO刺激 = 抗rhEPO抗体回避の根拠）
        assert "HIF" in d["mechanism_ja"]
        assert "エリスロポエチン" in d["mechanism_ja"]

    def test_dog_gated_no_validated_dose(self):
        d = self._drug()
        assert d["species_info"]["dog"]["safe"] is False

    def test_esa_stacking_registered_in_interaction_checker(self):
        # per-monograph 表示だけでなく併用チェッカーのレジストリにも登録
        from api.drug_interactions import find_interactions

        pairs = find_interactions(["molidustat", "darbepoetin"])
        assert any(
            {p["drug_a"], p["drug_b"]} == {"molidustat", "darbepoetin"} and p["severity"] == "major" for p in pairs
        )
        pairs2 = find_interactions(["molidustat", "erythropoietin"])
        assert any({p["drug_a"], p["drug_b"]} == {"molidustat", "erythropoietin"} for p in pairs2)

    def test_matcher_and_resolver_reach_molidustat(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        for phrase in [
            "モリデュスタット（バレンジン-CA1）5 mg/kg PO q24h",
            "molidustat (Varenzin-CA1) 5 mg/kg PO",
        ]:
            assert "molidustat" in [x["id"] for x in find_drugs_in_text(phrase)]
        for q in ["モリデュスタット", "バレンジン", "varenzin", "もりでゅすたっと"]:
            assert resolve_drug_reference(q) == "molidustat"

    def test_cat_ckd_entries_reference_molidustat(self):
        # 疾患→薬品チップの動線: 猫CKDの治療文（モジュール+JSON）が本剤を
        # 名指しし、テキストマッチャーで解決すること
        import json

        from api.drug_dictionary import find_drugs_in_text

        with open("diseases_all_species.json", encoding="utf-8") as f:
            data = json.load(f)
        json_hit = next(d for d in data if d.get("species") == "Cat" and d.get("name") == "Chronic Kidney Disease")
        assert "モリデュスタット" in json_hit["treatment_ja"]
        assert "molidustat" in json_hit["treatment"].lower()
        assert "molidustat" in [x["id"] for x in find_drugs_in_text(json_hit["treatment_ja"])]

        import importlib

        cat_mod = importlib.import_module("api.species.cat_diseases")
        mod_hit = next(
            d
            for d in cat_mod.DISEASES
            if "慢性腎臓病" in (d.get("name_ja") or "") and "モリデュスタット" in (d.get("treatment_ja") or "")
        )
        assert "molidustat" in [x["id"] for x in find_drugs_in_text(mod_hit["treatment_ja"])]

    def test_reverse_lookup_connects_ckd(self):
        from api.drug_dictionary import _build_drug_to_diseases_index

        idx = _build_drug_to_diseases_index()
        names = " / ".join(x.get("name", "") for x in idx.get("molidustat", []))
        assert "Chronic Kidney Disease" in names

    def test_japan_market_availability_documented(self):
        """2026-10 第56弾: バレンジン®が日本でも動物用医薬品（指定・要指示）として
        承認・発売 — モノグラフと猫CKD治療文の両方が国内入手可能性を反映すること
        （従来は米国Varenzin-CA1のみの参照だった）。"""
        d = self._drug()
        assert "バレンジン" in d["name_ja"]
        cat = d["species_info"]["cat"]
        jp_text = cat["dosage_ja"] + cat["notes_ja"] + d["mechanism_ja"]
        # 国内製剤の定義的事実: 25 mg/mL 経口懸濁液・要指示・国内承認
        assert "25 mg/mL" in jp_text
        assert "要指示" in jp_text
        assert "日本" in jp_text and "承認" in jp_text

        # 疾患→薬品の動線: 猫CKD治療文（JSON+モジュール）が国内承認を反映
        import json

        with open("diseases_all_species.json", encoding="utf-8") as f:
            data = json.load(f)
        ckd = next(x for x in data if x.get("species") == "Cat" and x.get("name") == "Chronic Kidney Disease")
        assert "バレンジン" in ckd["treatment_ja"] and "日本" in ckd["treatment_ja"]
        assert "approved in japan" in ckd["treatment"].lower()

        import importlib

        cat_mod = importlib.import_module("api.species.cat_diseases")
        mod_hit = next(
            x
            for x in cat_mod.DISEASES
            if "慢性腎臓病" in (x.get("name_ja") or "") and "バレンジン" in (x.get("treatment_ja") or "")
        )
        assert "日本でも" in mod_hit["treatment_ja"]

        # マッチャー/リゾルバ: 国内表記（®付き・ナトリウム塩名）でも解決
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        assert "molidustat" in [
            x["id"] for x in find_drugs_in_text("バレンジン®25 mg/mL猫用経口懸濁液 5 mg/kg PO q24h")
        ]
        assert resolve_drug_reference("モリデュスタットナトリウム") == "molidustat"
        assert resolve_drug_reference("モリデュスタット") == "molidustat"


class TestBatch69EpsiprantelDapsone:
    """2026-10 第62弾: referenced-but-absent 2剤（エプシプランテル・ダプソン）
    + エプシプランテル猫用量誤記（犬量5.5の(dogs/cats)併記）の是正。"""

    def _get(self, did):
        from api.drug_dictionary import get_drug_by_id

        d = get_drug_by_id(did)
        assert d is not None, did
        return d

    def test_epsiprantel_present_with_label_doses(self):
        d = self._get("epsiprantel")
        dog = d["species_info"]["dog"]
        cat = d["species_info"]["cat"]
        assert dog["safe"] and cat["safe"]
        assert "5.5 mg/kg" in dog["dosage"]
        # ラベルの猫用量は犬の半量 — 誤って犬量を流用しない
        assert "2.75 mg/kg" in cat["dosage"]
        assert "2.75" in cat["dosage_ja"]
        for sp in ("dog", "cat"):
            info = d["species_info"][sp]
            assert info["dosage"] and info["dosage_ja"] and info["notes_ja"]
        # 定義的事実: 腸管腔内限局・エキノコックスには適応外（プラジカンテル優先）
        assert "エキノコックス" in d["contraindications_ja"]
        assert "7週齢" in d["contraindications_ja"]

    def test_dapsone_present_with_monitoring_and_cat_gate(self):
        d = self._get("dapsone")
        dog = d["species_info"]["dog"]
        assert dog["safe"]
        assert "1 mg/kg" in dog["dosage"]
        # モニタリング必須（CBC・メトヘモグロビン）の定義的安全事実
        assert "CBC" in dog["notes_ja"]
        assert "メトヘモグロビン" in dog["notes_ja"] or "メトヘモグロビン" in d["contraindications_ja"]
        # 猫は溶血・神経毒性で safe:False（Plumb's）
        cat = d["species_info"]["cat"]
        assert cat["safe"] is False
        assert "溶血" in cat["notes_ja"]

    def test_new_drugs_resolve_in_matcher_and_resolver(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        assert {
            h["id"] for h in find_drugs_in_text("Epsiprantel single dose (dogs 5.5 mg/kg PO; cats 2.75 mg/kg PO)")
        } >= {"epsiprantel"}
        assert {h["id"] for h in find_drugs_in_text("ダプソン 1 mg/kg PO q8h — CBC監視")} >= {"dapsone"}
        assert resolve_drug_reference("セステックス") == "epsiprantel"
        assert resolve_drug_reference("だぷそん") == "dapsone"

    def test_disease_json_epsiprantel_cat_dose_corrected(self):
        # 「Epsiprantel 5.5 mg/kg PO single dose (dogs/cats)」という
        # 猫への犬量併記が残っていないこと（ラベル: 猫2.75 mg/kg）
        with open("diseases_all_species.json", encoding="utf-8") as f:
            raw = f.read()
        assert "Epsiprantel 5.5 mg/kg PO single dose (dogs/cats)" not in raw
        assert "Epsiprantel 5.5 mg/kg PO。" not in raw
        # 修正後の正しい表記が配信されている
        assert "cats 2.75 mg/kg" in raw


class TestBatch70FluralanerInjectable:
    """2026-10 第63弾: フルララネル徐放性注射剤（ブラベクト クオンタム、FDA 2025）."""

    def _drug(self):
        from api.drug_dictionary import DRUGS

        return next(d for d in DRUGS if d["id"] == "fluralaner_injectable")

    def test_label_dose_and_gates(self):
        d = self._drug()
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        assert "15 mg/kg" in dog["dosage"] and "15 mg/kg" in dog["dosage_ja"]
        assert "12" in dog["dosage"] and "6 months" in dog["dosage"]
        # 経口用量の流用防止を明記
        assert "25-56" in dog["dosage"] and "流用しない" in dog["dosage_ja"]
        assert d["species_info"]["cat"]["safe"] is False
        assert "除去できない" in dog["notes_ja"]

    def test_oral_entry_unchanged_and_distinct(self):
        from api.drug_dictionary import DRUGS

        oral = next(x for x in DRUGS if x["id"] == "fluralaner")
        assert "25-56" in oral["species_info"]["dog"]["dosage"]

    def test_matcher_and_resolver(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        ids = [x["id"] if isinstance(x, dict) else x for x in find_drugs_in_text("Bravecto Quantum injectable")]
        assert "fluralaner_injectable" in ids
        assert resolve_drug_reference("ぶらべくとくおんたむ") == "fluralaner_injectable"

    def test_dog_flea_allergy_links_to_injectable(self):
        import json
        from pathlib import Path

        data = json.loads(
            (Path(__file__).resolve().parents[1] / "diseases_all_species.json").read_text(encoding="utf-8")
        )
        fad = next(d for d in data if d.get("species") == "Dog" and d.get("name") == "Flea Allergy Dermatitis")
        assert "ブラベクト クオンタム" in fad["treatment_ja"]
        assert "Bravecto Quantum" in fad["treatment"]


class TestBatch71Gilvetmab:
    """2026-10: Batch 71: ギルベトマブ — 犬で初のUSDA条件付きライセンス・チェックポイント
    阻害薬（抗PD-1犬化mAb、Merck）。MCT I-III・メラノーマ II-III。
    10 mg/kg IV ≥30分 q2w 最大10回。免疫抑制薬併用はラベル除外。"""

    def _get(self, drug_id):
        from api.drug_dictionary import DRUGS

        return next(d for d in DRUGS if d["id"] == drug_id)

    def test_gilvetmab_present_with_label_dosing_and_honest_evidence(self):
        d = self._get("gilvetmab")
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        # ラベル定義的用法: 10 mg/kg・30分以上・q2w・最大10回
        assert "10 mg/kg" in dog["dosage"] and "30" in dog["dosage"]
        assert "最大10回" in dog["dosage_ja"] and "30分以上" in dog["dosage_ja"]
        # 条件付きライセンスの正直なエビデンス枠組み（JVIM 2026の実数値）
        notes = dog["notes"] + dog["notes_ja"]
        assert "20%" in notes and "46%" in notes
        assert "偽性進行" in dog["notes_ja"]
        # リンパ腫は非適応（単剤有効性不十分）
        assert "リンパ腫" in dog["notes_ja"]
        # 完全バイリンガル
        for k in ("dosage", "dosage_ja", "notes", "notes_ja"):
            assert dog[k].strip()

    def test_gilvetmab_immunosuppressant_gate(self):
        d = self._get("gilvetmab")
        # 猫は犬化抗体のため safe:False
        assert d["species_info"]["cat"]["safe"] is False
        # グルココルチコイド併用除外が禁忌とレジストリの両方に
        assert "グルココルチコイド" in d["contraindications_ja"]
        from api.drug_interactions import find_interactions

        pairs = {
            (ix["drug_a"], ix["drug_b"]): ix["severity"]
            for ix in find_interactions(["gilvetmab", "prednisolone", "cyclosporine", "dexamethasone"])
        }
        assert pairs.get(("gilvetmab", "prednisolone")) == "major"
        assert pairs.get(("gilvetmab", "cyclosporine")) == "major"
        assert pairs.get(("gilvetmab", "dexamethasone")) == "major"

    def test_gilvetmab_interaction_coverage_spans_all_immunosuppressant_ids(self):
        """Codexレビュー P1 対応の回帰防止: チェッカーはID完全一致のため、辞書に
        実在する全身性グルココルチコイド・免疫抑制薬の全IDがレジストリに登録されて
        いること（prednisone 等が無警告になる安全ギャップの再発防止）。"""
        from api.drug_dictionary import DRUGS
        from api.drug_interactions import (
            GILVETMAB_GLUCOCORTICOID_IDS,
            GILVETMAB_IMMUNOSUPPRESSANT_IDS,
            find_interactions,
        )

        index = {d["id"] for d in DRUGS}
        covered = GILVETMAB_GLUCOCORTICOID_IDS + GILVETMAB_IMMUNOSUPPRESSANT_IDS
        # カバレッジリストの全IDが辞書に実在（リネーム/統合で孤児化したらCIで検出）
        missing = [i for i in covered if i not in index]
        assert not missing, f"coverage list has orphan ids: {missing}"
        # Codexが名指しした代表IDを含め、全ペアが major で検出される
        for drug_id in covered:
            pairs = {(ix["drug_a"], ix["drug_b"]): ix["severity"] for ix in find_interactions(["gilvetmab", drug_id])}
            assert pairs.get(("gilvetmab", drug_id)) == "major", drug_id
        for named in ("prednisone", "methylprednisolone", "triamcinolone", "azathioprine", "mycophenolate"):
            assert named in covered, named
        # 意図的除外（点眼剤・純粋なミネラルコルチコイド=生理的補充）は無警告のまま
        for excluded in ("cyclosporine_ophthalmic", "tacrolimus_ophthalmic", "desoxycorticosterone", "fludrocortisone"):
            assert not find_interactions(["gilvetmab", excluded]), excluded
        # Codexレビュー第2波 P1: 綴り違いの重複エントリ（英式 ciclosporin）も個別IDで配信
        # されるため登録が必要 — find_interactions がペアを返すこと
        pairs2 = {
            (ix["drug_a"], ix["drug_b"]): ix["severity"] for ix in find_interactions(["gilvetmab", "ciclosporin_oral"])
        }
        assert pairs2.get(("gilvetmab", "ciclosporin_oral")) == "major"

    def test_gilvetmab_coverage_tracks_dictionary_immunosuppressant_categories(self):
        """CIガード（Codexレビュー第2波 P1 の再発防止）: 辞書に「コルチコステロイド/
        免疫抑制薬」カテゴリの新エントリ（綴り違いの重複含む）が追加されたら、
        カバレッジリストへの登録 or 文書化済み除外のどちらかを必ず選ばせる。"""
        from api.drug_dictionary import DRUGS
        from api.drug_interactions import (
            GILVETMAB_GLUCOCORTICOID_IDS,
            GILVETMAB_IMMUNOSUPPRESSANT_IDS,
        )

        covered = set(GILVETMAB_GLUCOCORTICOID_IDS) | set(GILVETMAB_IMMUNOSUPPRESSANT_IDS)
        # 文書化済み除外（drug_interactions.py のコメントと同期）:
        # 点眼剤=全身免疫抑制なし、interferon_omega=免疫賦活（カテゴリ誤り気味）、
        # human_ivig=単回Fc遮断レスキュー、dapsone=抗好中球性サルホン、
        # fuzapladib=急性膵炎の短期LFA-1阻害 — いずれもT細胞抑制を主機序としない
        documented_exclusions = {
            "cyclosporine_ophthalmic",
            "tacrolimus_ophthalmic",
            "interferon_omega",
            "human_ivig",
            "dapsone",
            "fuzapladib",
        }
        unaccounted = []
        for d in DRUGS:
            cat = (d.get("category") or "").lower()
            if "corticosteroid" not in cat and "immunosuppress" not in cat:
                continue
            if d["id"] == "gilvetmab":
                continue
            if "ophthalmic" in d["id"] and d["id"] in documented_exclusions:
                continue
            if d["id"] not in covered and d["id"] not in documented_exclusions:
                unaccounted.append(d["id"])
        assert not unaccounted, (
            f"corticosteroid/immunosuppressant entries not covered by the gilvetmab "
            f"interaction registry nor documented as excluded: {unaccounted}"
        )

    def test_gilvetmab_combination_therapy_labelled_unstudied(self):
        """Codexレビュー P2 対応の回帰防止: Merck FAQ は他療法との併用を未研究と
        明記 — notes が併用を推奨と読める framing（Combination options）に戻らないこと。"""
        d = self._get("gilvetmab")
        dog = d["species_info"]["dog"]
        assert "Combination options" not in dog["notes"]
        assert "has NOT been studied" in dog["notes"]
        assert "併用は未研究" in dog["notes_ja"]
        import json

        with open("diseases_all_species.json", encoding="utf-8") as f:
            data = json.load(f)
        oral = next(r for r in data if r.get("species") == "Dog" and r.get("name") == "Oral Melanoma")
        assert "併用は未研究" in oral["treatment_ja"]
        assert "has not been studied" in oral["treatment"]

    def test_gilvetmab_resolves_and_connects_to_oncology_entries(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        assert {h["id"] for h in find_drugs_in_text("ギルベトマブ 10 mg/kg IV q2w 最大10回")} >= {"gilvetmab"}
        assert {h["id"] for h in find_drugs_in_text("Gilvetmab 10 mg/kg IV over 30 min q2w")} >= {"gilvetmab"}
        assert resolve_drug_reference("ギルベトマブ") == "gilvetmab"
        assert resolve_drug_reference("ぎるべとまぶ") == "gilvetmab"
        # 犬メラノーマ/口腔メラノーマ/MCT の治療テキストが本剤を参照（動線）
        import json

        with open("diseases_all_species.json", encoding="utf-8") as f:
            data = json.load(f)
        hits = {
            d["name"]
            for d in data
            if d.get("species") == "Dog"
            and d.get("name") in ("Mast Cell Tumor", "Melanoma", "Oral Melanoma")
            and "ギルベトマブ" in (d.get("treatment_ja") or "")
            and "Gilvetmab" in (d.get("treatment") or "")
        }
        assert hits == {"Mast Cell Tumor", "Melanoma", "Oral Melanoma"}, hits

    def test_gilvetmab_diphenhydramine_premedication_documented(self):
        """Merck FAQ: 各点滴の15-30分前にジフェンヒドラミン 2 mg/kg IM の前投薬＋
        点滴後1時間以上のモニタリングが必須 — モノグラフと疾患治療文の両方に明記
        （Codexレビュー P1 対応の回帰防止）。"""
        d = self._get("gilvetmab")
        dog = d["species_info"]["dog"]
        # モノグラフ（日英の用量欄）に前投薬と投与後モニタリング
        assert "ジフェンヒドラミン" in dog["dosage_ja"] and "2 mg/kg" in dog["dosage_ja"]
        assert "15-30分前" in dog["dosage_ja"] and "1時間" in dog["dosage_ja"]
        assert "diphenhydramine 2 mg/kg IM" in dog["dosage"]
        assert "15-30 min" in dog["dosage"] and "1 hour" in dog["dosage"]
        # 疾患治療文（3エントリ×日英）にも前投薬が同伴
        import json

        with open("diseases_all_species.json", encoding="utf-8") as f:
            data = json.load(f)
        for rec in data:
            if rec.get("species") != "Dog":
                continue
            if rec.get("name") not in ("Mast Cell Tumor", "Melanoma", "Oral Melanoma"):
                continue
            t_ja = rec.get("treatment_ja") or ""
            t_en = rec.get("treatment") or ""
            if "ギルベトマブ" in t_ja:
                assert "ジフェンヒドラミン 2 mg/kg IM" in t_ja, rec["name"]
            if "Gilvetmab" in t_en:
                assert "diphenhydramine 2 mg/kg IM" in t_en, rec["name"]

    def test_gilvetmab_adverse_event_rates_qualified_as_melanoma_subgroup(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "gilvetmab")
        for line in d["side_effects"]:
            if "%" in line and "5.9%" not in line:
                assert "melanoma" in line, line
        for line in d["side_effects_ja"]:
            if "%" in line and "5.9%" not in line:
                assert "メラノーマ" in line, line

    def test_gilvetmab_oral_premedication_schedule_specified(self):

        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "gilvetmab")
        dog = d["species_info"]["dog"]
        assert "2 mg/kg PO within 4 hours" in dog["dosage"]
        assert "4時間以内に 2 mg/kg 経口" in dog["dosage_ja"]
        with open("diseases_all_species.json", encoding="utf-8") as f:
            text = f.read()
        assert "beforehand by the oncologist" not in text
        assert text.count("2 mg/kg PO within 4 hours") >= 3

    def test_gilvetmab_unstudied_oncology_combinations_warn(self):
        from api.drug_interactions import find_interactions

        for other in ("vinblastine", "carboplatin", "toceranib", "oncept_melanoma_vaccine", "tigilanol_tiglate"):
            hits = find_interactions(["gilvetmab", other])
            assert hits and hits[0]["severity"] == "moderate", other
            assert "Unstudied" in hits[0]["effect_en"], other

    def test_gilvetmab_immune_mediated_events_labelled_theoretical(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "gilvetmab")
        en = next(x for x in d["side_effects"] if "Immune-mediated" in x)
        ja = next(x for x in d["side_effects_ja"] if "免疫介在性" in x)
        assert "not observed" in en and "theoretical" in en
        assert "観察されていない" in ja and "理論的" in ja

    def test_gilvetmab_warns_for_every_antineoplastic_in_dictionary(self):
        """抗腫瘍薬カテゴリの全エントリがギルベトマブ併用で警告される（ID完全一致の取りこぼし防止）。"""
        from api.drug_dictionary import DRUGS
        from api.drug_interactions import find_interactions

        exempt = {"gilvetmab", "dexrazoxane"}  # 自身・心保護/漏出解毒薬
        for d in DRUGS:
            if d.get("category") in ("antineoplastic", "antineoplastics") and d["id"] not in exempt:
                assert find_interactions(["gilvetmab", d["id"]]), d["id"]


class TestBatch72CredelioQuattro:
    def test_monograph_label_doses_and_gates(self):
        from api.drug_dictionary import DRUGS

        d = next(x for x in DRUGS if x["id"] == "credelio_quattro")
        dog = d["species_info"]["dog"]
        assert dog["safe"] is True
        for frag in ("20 mg/kg", "0.02 mg/kg", "5 mg/kg", "8 weeks", "1.5 kg"):
            assert frag in dog["dosage"], frag
        assert "20 mg/kg" in dog["dosage_ja"] and "8週齢" in dog["dosage_ja"]
        assert d["species_info"]["cat"]["safe"] is False
        assert "seizure" in d["contraindications"].lower()
        assert "NADA 141-581" in " ".join(d["references"])

    def test_resolution_does_not_steal_single_agent_credelio(self):
        from api.drug_dictionary import find_drugs_in_text, resolve_drug_reference

        assert [x["id"] for x in find_drugs_in_text("クレデリオ（ロチラネル）月1回")] == ["lotilaner"]
        assert [x["id"] for x in find_drugs_in_text("Credelio (lotilaner) monthly")] == ["lotilaner"]
        assert "credelio_quattro" in [x["id"] for x in find_drugs_in_text("クレデリオクワトロを月1回")]
        assert resolve_drug_reference("くれでりおくわとろ") == "credelio_quattro"

    def test_dog_tapeworm_entry_links_combination(self):
        import json
        from pathlib import Path

        from api.drug_dictionary import find_drugs_in_text

        data = json.loads(Path("diseases_all_species.json").read_text(encoding="utf-8"))
        e = next(
            x
            for x in data
            if x.get("name") == "Tapeworm Infection (Dipylidium/Echinococcus)" and x.get("species") in ("Dog", "dog")
        )
        assert "同定された寄生虫に応じた適切な駆虫薬" not in e["treatment_ja"]
        assert "credelio_quattro" in [x["id"] for x in find_drugs_in_text(e["treatment_ja"])]
        assert "praziquantel" in [x["id"] for x in find_drugs_in_text(e["treatment_ja"])]


class TestBatch92EcgPmsgSerotropin:
    """eCG／PMSG（セロトロピン） — 犬の精巣下降不全が効能に入る唯一の国内製剤。

    収載前は、停留精巣エントリが「ホルモン療法は推奨されない」と書くだけで、
    それでも投与を選ぶ臨床家が用量にたどり着けなかった（referenced-but-absent）。
    """

    def test_entry_present_with_bilingual_label_dosing(self):
        from api.drug_dictionary import DRUGS

        drug = next((d for d in DRUGS if d["id"] == "ecg_pmsg"), None)
        assert drug is not None, "eCG／PMSG が薬品辞書に収載されていない"
        assert drug["category"] == "reproductive_hormones"

        for species in ("dog", "horse"):
            info = drug["species_info"][species]
            assert info["safe"] is True
            for field in ("dosage", "dosage_ja", "notes", "notes_ja"):
                assert info.get(field), f"{species}.{field} が空"

        dog = drug["species_info"]["dog"]
        # 添付文書の用量と溶解後濃度
        assert "50-200" in dog["dosage"] and "50-200単位" in dog["dosage_ja"]
        assert "200 IU/mL" in dog["dosage"] or "200単位/mL" in dog["dosage_ja"]
        assert "0.25 mL" in dog["dosage"] or "0.25mL" in dog["dosage_ja"]

    def test_dog_notes_carry_the_definitional_safety_facts(self):
        from api.drug_dictionary import DRUGS

        drug = next(d for d in DRUGS if d["id"] == "ecg_pmsg")
        notes_ja = drug["species_info"]["dog"]["notes_ja"]
        notes_en = drug["species_info"]["dog"]["notes"]

        # 第一選択は外科であること
        assert "両側精巣摘出" in notes_ja
        assert "NOT the recommended" in notes_en
        # 鼠径型限定・適期・挙睾除外
        assert "鼠径型" in notes_ja and "腹腔内型は反応しない" in notes_ja
        assert "8-16週齢" in notes_ja
        assert "挙睾" in notes_ja and "retractile" in notes_en
        # 増量してはならない薬理学的根拠
        assert "増量してはならない" in notes_ja
        assert "遺伝形質" in notes_ja

    def test_mechanism_states_insl3_is_not_acutely_lh_regulated(self):
        """増量が無意味である理由（INSL3 は LH の急性調節を受けない）が機序に書かれていること。"""
        from api.drug_dictionary import DRUGS

        drug = next(d for d in DRUGS if d["id"] == "ecg_pmsg")
        assert "INSL3" in drug["mechanism"] and "INSL3" in drug["mechanism_ja"]
        assert "RXFP2" in drug["mechanism_ja"]
        assert "急性の調節を受けず" in drug["mechanism_ja"]

    def test_cat_is_gated_off_with_no_label_indication(self):
        from api.drug_dictionary import DRUGS

        drug = next(d for d in DRUGS if d["id"] == "ecg_pmsg")
        cat = drug["species_info"]["cat"]
        assert cat["safe"] is False
        assert "確立されていない" in cat["dosage_ja"]
        assert "hCG" in cat["dosage_ja"]

    def test_search_resolves_brand_and_generic_names(self):
        from api.drug_dictionary import search_drugs

        for query in ("セロトロピン", "血清性性腺刺激ホルモン", "PMSG", "せろとろぴん"):
            hits = search_drugs(query)
            assert any(d["id"] == "ecg_pmsg" for d in hits), f"{query} で引けない"

    def test_no_electrocardiogram_false_positive_chips(self):
        """bare「ECG」は心電図。治療文の ECG 言及に薬品チップが付いてはならない。"""
        from api.drug_dictionary import find_drugs_in_text

        for text in (
            "Monitor ECG continuously during infusion; ECG changes indicate hyperkalemia.",
            "心電図（ECG）モニタリングを継続する。ECG異常があれば高カリウム血症を疑う。",
            "Perform an echocardiogram and ECG before anaesthesia.",
        ):
            hits = find_drugs_in_text(text)
            assert not any(d["id"] == "ecg_pmsg" for d in hits), f"ECG誤チップ: {text}"

    def test_text_matcher_resolves_serotropin_from_treatment_text(self):
        from api.drug_dictionary import find_drugs_in_text

        for text in (
            "精巣下降不全にはセロトロピン 50-200単位を皮下投与する。",
            "血清性性腺刺激ホルモン（PMSG）500単位を筋注。",
        ):
            hits = find_drugs_in_text(text)
            assert any(d["id"] == "ecg_pmsg" for d in hits), f"解決できない: {text}"

    def test_canine_cryptorchidism_entry_carries_the_numbers_but_keeps_the_stance(self):
        """停留精巣エントリ: 用量は示すが「非推奨・外科が第一選択」は後退させない。"""
        import json

        with open("diseases_all_species.json", encoding="utf-8") as fh:
            data = json.load(fh)
        entry = next(e for e in data if e.get("name") == "Cryptorchidism" and e.get("species") == "Dog")

        ja = entry["treatment_ja"]
        en = entry["treatment"]

        # スタンスは維持
        assert "両精巣摘出（去勢）を推奨" in ja
        assert "推奨されない" in ja
        assert "NOT recommended" in en
        # 具体値が入っている
        assert "セロトロピン" in ja and "50-200単位" in ja
        assert "44 IU/kg" in ja and "44 IU/kg" in en
        # 適応の限定
        assert "鼠径型に限る" in ja and "8-16週齢" in ja
        # 客観的な有効率（ヒト外挿であることを明示）
        assert "ヒト小児" in ja and "約20%" in ja
        assert "no canine randomised trial" in en
