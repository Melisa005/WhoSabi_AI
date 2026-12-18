"""
Mini tests for the assistant service. Run:   pytest -q
(Needs: pip install pytest httpx)
These run in mock mode with the sample data, so they work offline.
"""
import os
# Tests always run in mock mode with the sample file, even if your .env has real keys.
# (An empty value stops the .env file from filling it in.)
os.environ["GEMINI_API_KEY"] = ""
os.environ["PROVIDERS_URL"] = ""
os.environ["SERVICE_API_KEY"] = "test-key"

from fastapi.testclient import TestClient
import main
import whosabi_assistant as _assistant
_assistant.USE_LLM = False          # belt and braces: no real AI in tests

client = TestClient(main.app)
KEY = {"X-API-Key": "test-key"}


def ask(message, filters=None):
    body = {"message": message}
    if filters:
        body["filters"] = filters
    return client.post("/assistant/chat", json=body, headers=KEY)


def test_health_needs_no_key():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_wrong_or_missing_key_is_rejected():
    assert client.post("/assistant/chat", json={"message": "hi"}).status_code == 401
    assert client.post("/assistant/chat", json={"message": "hi"}, headers={"X-API-Key": "nope"}).status_code == 401


def test_empty_message_is_rejected():
    assert ask("").status_code == 422


def test_memory_is_carried_by_filters():
    first = ask("my tap is leaking").json()
    assert first["type"] == "question" and first["filters"]["service"] == "Plumber"
    second = ask("Lekki", first["filters"]).json()          # backend sends the filters back
    assert second["type"] == "results"
    assert second["providers"][0]["name"] == "Emeka Nwosu"


def test_no_results_gives_suggestions():
    r = ask("carpenter in Abuja under 5k").json()
    assert r["type"] == "no_results" and r["providers"] == [] and r["suggestions"]


def test_unknown_availability_and_rating_stay_null():
    garki = ask("plumber in Garki").json()["providers"][0]
    assert garki["availability"] is None
    newbie = ask("content creator in Surulere").json()["providers"][0]
    assert newbie["rating"] is None


def test_refuses_restricted_actions():
    for text in ["release the escrow funds to me", "approve my verification", "resolve my dispute"]:
        assert ask(text).json()["type"] == "refusal"


def test_human_support_route():
    assert ask("I was scammed, I want a human").json()["type"] == "support"


def test_redaction_removes_phone_numbers():
    import whosabi_assistant as a
    cleaned = a.redact("call me on 0803 123 4567 or mail ada@example.com about 150,000")
    assert "0803" not in cleaned and "ada@example.com" not in cleaned and "150,000" in cleaned


def test_career_pros_are_coming_soon():
    r = ask("I need a lawyer").json()
    assert r["type"] == "faq" and "coming soon" in r["message"].lower()
    assert r["providers"] == []


def test_design_chips_work_end_to_end():
    r = ask("I need someone to redesign my living room in Orchid, Lagos").json()
    names = [p["name"] for p in r["providers"]]
    assert r["type"] == "results" and names == ["Signature Spaces by Pepe", "Ibukun Israel"]
    assert r["filters"]["location"] == "Lekki" and r["providers"][0]["photo_url"] is None
    r = ask("Find an electrician in VGC").json()
    assert r["type"] == "results" and r["providers"][0]["name"] == "Tayo Bankole"
    r = ask("How does payment protection work?").json()
    assert r["type"] == "faq" and "TEST simulation" in r["message"]


def test_filter_by_budget_chip_asks_for_a_budget():
    r = ask("Filter by budget").json()
    assert r["type"] == "question" and "spend" in r["message"]


def test_show_more_pages_through_results_then_says_that_is_all():
    import whosabi_assistant as a
    a.PAGE_SIZE = 2
    try:
        r1 = ask("electrician in Lagos").json()
        assert r1["type"] == "results" and len(r1["providers"]) == 2 and r1["has_more"] is True
        r2 = ask("Show more in Lagos", r1["filters"]).json()
        assert r2["type"] == "results" and len(r2["providers"]) == 1 and r2["has_more"] is False
        assert r2["filters"]["offset"] == 2
        assert {p["name"] for p in r1["providers"]}.isdisjoint({p["name"] for p in r2["providers"]})
        r3 = ask("Show more", r2["filters"]).json()
        assert r3["type"] == "no_more" and r3["providers"] == []
        r4 = ask("under 7k", r2["filters"]).json()          # changing the search starts again at page 1
        assert r4["filters"]["offset"] == 0
    finally:
        a.PAGE_SIZE = 3


def test_compare_is_built_from_the_data():
    r1 = ask("I need an interior designer in Lekki").json()
    r2 = ask("Compare both pros", r1["filters"]).json()
    assert r2["type"] == "compare" and len(r2["providers"]) == 2
    assert [row["label"] for row in r2["comparison"]][:2] == ["Starting price", "Rating"]
    assert "Signature Spaces by Pepe has the highest rating" in r2["message"]
    assert "lowest starting price" in r2["message"]
    assert ask("Compare them").json()["type"] == "question"     # nothing to compare yet


def test_availability_questions_get_an_honest_note():
    r = ask("any plumber available today in Lekki").json()
    assert r["type"] == "results" and "can't see live availability" in r["message"]


def test_ai_check_reports_mock_and_real_results():
    import requests
    import whosabi_assistant as a
    assert client.post("/ai-check").status_code == 401                       # needs the key
    r = client.post("/ai-check", headers=KEY).json()
    assert r["ok"] is False and "No GEMINI_API_KEY" in r["detail"]           # mock mode says so

    class Fake:
        def __init__(self, code, text="OK"): self.status_code, self._t = code, text
        def raise_for_status(self):
            if self.status_code >= 400:
                err = requests.HTTPError(str(self.status_code)); err.response = self; raise err
        def json(self): return {"candidates": [{"content": {"parts": [{"text": self._t}]}}]}

    real_post, old_llm, old_key = requests.post, a.USE_LLM, a.API_KEY
    try:
        a.USE_LLM, a.API_KEY = True, "fake"
        requests.post = lambda *x, **k: Fake(200)
        assert client.post("/ai-check", headers=KEY).json()["ok"] is True
        requests.post = lambda *x, **k: Fake(404)
        r = client.post("/ai-check", headers=KEY).json()
        assert r["ok"] is False and r["http_status"] == 404 and "Model not found" in r["detail"]
    finally:
        requests.post, a.USE_LLM, a.API_KEY = real_post, old_llm, old_key


def test_a_specific_place_beats_the_ai_saying_just_the_city():
    """With the AI on, "Orchid, Lagos" must still end up as Lekki (the AI only knows the city)."""
    import whosabi_assistant as a
    old_llm, old_fn = a.USE_LLM, a.extract_with_llm
    try:
        a.USE_LLM = True
        a.extract_with_llm = lambda message: {"service": "Interior Designer", "location": "Lagos",
                                              "max_budget": None, "min_rating": None, "verified_only": False}
        found = a.extract_request("I need someone to redesign my living room in Orchid, Lagos")
        assert found["location"] == "Lekki"
    finally:
        a.USE_LLM, a.extract_with_llm = old_llm, old_fn
