from __future__ import annotations

import json
import logging
import shutil
import subprocess
from dataclasses import dataclass

import requests
from tenacity import retry, stop_after_attempt, wait_exponential


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class OllamaStatus:
    installed: bool
    server_available: bool
    available_models: set[str]


class OllamaClient:
    def __init__(self, base_url: str, model_preferences: list[str]) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_preferences = model_preferences

    def status(self) -> OllamaStatus:
        installed = shutil.which("ollama") is not None
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            response.raise_for_status()
            models = {
                item["name"]
                for item in response.json().get("models", [])
                if "name" in item
            }
            return OllamaStatus(installed=installed, server_available=True, available_models=models)
        except requests.RequestException:
            return OllamaStatus(installed=installed, server_available=False, available_models=set())

    def ensure_ready(self) -> str:
        status = self.status()
        if not status.installed:
            raise RuntimeError(
                "Ollama is not installed. Install it from https://ollama.com/download, "
                "start Ollama, then run: ollama pull qwen3:8b"
            )
        if not status.server_available:
            raise RuntimeError("Ollama is installed but not reachable. Start Ollama and retry.")
        for model in self.model_preferences:
            if model in status.available_models:
                return model
        first_model = self.model_preferences[0]
        LOGGER.info("Pulling preferred Ollama model %s", first_model)
        subprocess.run(["ollama", "pull", first_model], check=True)
        return first_model

    def choose_model(self) -> str:
        status = self.status()
        for model in self.model_preferences:
            if model in status.available_models:
                return model
        return self.ensure_ready()

    @retry(wait=wait_exponential(multiplier=1, min=2, max=20), stop=stop_after_attempt(3))
    def generate(self, prompt: str, system: str = "", temperature: float = 0.2) -> str:
        last_error: Exception | None = None
        status = self.status()
        available = status.available_models
        for model in self.model_preferences:
            if available and model not in available:
                continue
            try:
                response = requests.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "system": system,
                        "stream": False,
                        "options": {"temperature": temperature},
                    },
                    timeout=240,
                )
                response.raise_for_status()
                return str(response.json()["response"]).strip()
            except Exception as exc:
                LOGGER.warning("Ollama model %s failed, trying fallback: %s", model, exc)
                last_error = exc
        raise RuntimeError(f"All Ollama fallback models failed: {last_error}")

    def generate_json(self, prompt: str, system: str = "") -> dict[str, object]:
        raw = self.generate(prompt=prompt, system=system, temperature=0.1)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            start = raw.find("{")
            end = raw.rfind("}")
            if start >= 0 and end > start:
                return json.loads(raw[start : end + 1])
            raise
