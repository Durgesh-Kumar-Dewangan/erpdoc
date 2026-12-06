"""Optional BYOK explanation layer. Advisory only: never changes diagnosis, never executes anything. Keys are used per request and never stored or logged."""
import json, urllib.error, urllib.request

PROVIDERS = {  # fixed allow-list (prevents SSRF via user-supplied URLs); all OpenAI-compatible
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "mistral": "https://api.mistral.ai/v1",
    "cerebras": "https://api.cerebras.ai/v1",
}
class AIError(Exception): pass

def build_prompt(inv, title):
    ev = "\n".join(("[confirmed] " if e["ok"] else "[not observed] ") + e["text"] for e in inv["evidence"])
    sys = "You explain ERP incidents to operators. Use ONLY the evidence provided. Do not invent facts, do not claim anything is fixed, and say when evidence is insufficient. Max 120 words."
    return [{"role": "system", "content": sys}, {"role": "user", "content": f"Incident: {title}\nRoot-cause category: {inv['category']}\nConfidence: {inv['confidence']}%\nEvidence:\n{ev}\nBusiness impact: {inv['impact']}"}]

def explain(provider, key, model, inv, title, opener=urllib.request.urlopen):
    base = PROVIDERS.get(provider)
    if not base: raise AIError("Unsupported provider")
    if not key or not model: raise AIError("API key and model are required (Settings)")
    body = json.dumps({"model": model, "messages": build_prompt(inv, title), "max_tokens": 300, "temperature": 0.2}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with opener(req, timeout=30) as r: return json.load(r)["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e: raise AIError(f"Provider returned HTTP {e.code}")
    except Exception: raise AIError("AI request failed")
