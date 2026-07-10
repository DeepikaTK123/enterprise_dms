from abc import ABC, abstractmethod
import json
import re


class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError


class MockLLMProvider(LLMProvider):
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        text = user_prompt[:2000]
        if "classify" in system_prompt.lower():
            return json.dumps({"classification": "general", "confidence": 0.85})
        if "tags" in system_prompt.lower():
            words = re.findall(r"\w{4,}", text.lower())[:5]
            return json.dumps({"tags": list(dict.fromkeys(words))[:5]})
        if "entities" in system_prompt.lower():
            return json.dumps({"entities": [{"type": "topic", "value": "document"}]})
        if "summarize" in system_prompt.lower():
            return json.dumps({"summary": text[:300] + ("..." if len(text) > 300 else "")})
        if "answer" in system_prompt.lower() or "context" in system_prompt.lower():
            return json.dumps({"answer": "Based on the document, this is a mock AI response."})
        return text[:500]


class OpenAILLMProvider(LLMProvider):
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        import httpx

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.2,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]


def parse_json_response(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw)
