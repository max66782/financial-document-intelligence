
import json
import re


def parse_llm_json(response: str) -> dict:
    """
    Parse JSON returned by an LLM.

    Supports:
    - Plain JSON
    - JSON wrapped in Markdown code fences

    Raises:
        ValueError: If valid JSON cannot be extracted.
    """

    cleaned_response = response.strip()

    # Remove Markdown code fences if present.
    cleaned_response = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned_response,
        flags=re.IGNORECASE,
    )

    cleaned_response = re.sub(
        r"\s*```$",
        "",
        cleaned_response,
    )

    try:
        parsed_data = json.loads(cleaned_response)

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"LLM returned invalid JSON: {exc}"
        ) from exc

    if not isinstance(parsed_data, dict):
        raise ValueError(
            "LLM response must be a JSON object."
        )

    return parsed_data
