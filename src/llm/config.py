
import os

OLLAMA_MODEL = "qwen2.5:3b"

OLLAMA_HOST = os.getenv(
    "OLLAMA_HOST",
    "http://localhost:11434",
)

OLLAMA_TIMEOUT = 120

LLM_TEMPERATURE = 0
