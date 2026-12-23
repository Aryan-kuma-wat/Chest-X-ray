"""The patient's name must never be sent to Gemini."""

import json
import sys
import types


def test_name_is_not_in_the_prompt(monkeypatch):
    prompts = []

    class FakeModel:
        def __init__(self, name):
            pass

        def generate_content(self, prompt):
            prompts.append(prompt)
            return types.SimpleNamespace(text=json.dumps({"findings_text": "ok"}))

    genai = types.ModuleType("google.generativeai")
    genai.configure = lambda api_key: None
    genai.GenerativeModel = FakeModel
    google = types.ModuleType("google")
    google.generativeai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.generativeai", genai)
    monkeypatch.delitem(sys.modules, "llm", raising=False)
    import llm

    llm._call_gemini(["finding"], {"name": "Test Person", "age": "45", "gender": "F", "symptoms": "cough"})
    assert "Test Person" not in prompts[0]
    assert "45" in prompts[0]
    assert "cough" in prompts[0]
