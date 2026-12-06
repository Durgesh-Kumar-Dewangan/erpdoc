import sys, os, io, json, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ai

INV = {"category": "Expired credential", "confidence": 100, "impact": "x", "evidence": [{"ok": True, "text": "HTTP 401"}]}
def test_rejects_unknown_provider_and_missing_key():
    with pytest.raises(ai.AIError): ai.explain("evil", "k", "m", INV, "t")
    with pytest.raises(ai.AIError): ai.explain("groq", "", "m", INV, "t")
def test_prompt_uses_only_evidence_and_returns_text():
    seen = {}
    def fake(req, timeout): seen["url"] = req.full_url; seen["body"] = req.data.decode(); return io.BytesIO(json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode())
    assert ai.explain("groq", "k", "m", INV, "t", opener=fake) == "ok" and "HTTP 401" in seen["body"] and seen["url"].startswith("https://api.groq.com")
