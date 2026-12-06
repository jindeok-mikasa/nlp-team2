"""Gemini API 호출은 모두 이 파일을 통해서만 합니다.

각 기능 파일에서는 이렇게 쓰면 됩니다.

    from core import llm

    text = llm.generate_text("프롬프트", system="역할 설명")
    data = llm.generate_json("JSON으로 답해줘 ...", system="역할 설명")

API 키가 없으면 llm.is_available()이 False가 되고,
각 기능은 연습용 가짜 데이터를 돌려주도록 되어 있습니다.
"""

import json

import streamlit as st

from core.config import DEFAULT_GEMINI_MODEL, EMBEDDING_MODEL
from core.secrets import get_secret, has_secret


class LLMError(Exception):
    """Gemini 호출이 실패했을 때 화면에 보여줄 오류"""


class LLMQuotaError(LLMError):
    """한도 초과(429). 나면 조장에게 알리기 → 조장이 결제(유료 등급)로 전환 (D-20)
    LLMError의 한 종류라서 `except LLMError`로도 잡힙니다.
    화면에서 따로 안내하고 싶으면 `except LLMQuotaError`를 먼저 쓰세요."""


def is_available() -> bool:
    return has_secret("GEMINI_API_KEY")


def model_name() -> str:
    # secrets.toml에 GEMINI_MODEL = "" 처럼 비어 있어도 기본값을 쓰도록 `or`를 사용
    return get_secret("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL


def _is_quota_error(e: Exception) -> bool:
    return getattr(e, "code", None) == 429 or "RESOURCE_EXHAUSTED" in str(e)


@st.cache_resource
def _client():
    from google import genai  # pip install google-genai

    return genai.Client(api_key=get_secret("GEMINI_API_KEY"))


def _call(prompt: str, system: str | None, temperature: float, as_json: bool) -> str:
    from google.genai import types

    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        response_mime_type="application/json" if as_json else "text/plain",
    )
    try:
        response = _client().models.generate_content(
            model=model_name(),
            contents=prompt,
            config=config,
        )
    except Exception as e:  # 네트워크 오류, 한도 초과(429), 잘못된 모델 이름 등
        if _is_quota_error(e):
            raise LLMQuotaError(f"Gemini 사용량 한도를 넘었어요. 조장에게 알려 주세요: {e}") from e
        raise LLMError(f"Gemini 호출 실패: {e}") from e

    if not response.text:
        raise LLMError("Gemini가 빈 답변을 돌려줬어요.")
    return response.text


def generate_text(prompt: str, system: str | None = None, temperature: float = 0.3) -> str:
    """일반 텍스트 답변"""
    return _call(prompt, system, temperature, as_json=False).strip()


def _parse_json(raw: str, keys: list[str] | None):
    """답변 문자열 → JSON. 형식이 틀리면 LLMError"""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise LLMError(f"JSON 형식이 아닌 답변이 왔어요: {raw[:200]}") from e
    if keys:
        if not isinstance(data, dict):
            raise LLMError(f"JSON 객체({{...}})가 아닌 답변이 왔어요: {raw[:200]}")
        missing = [k for k in keys if k not in data]
        if missing:
            raise LLMError(f"답변에 {missing} 항목이 없어요: {raw[:200]}")
    return data


def generate_json(
    prompt: str,
    system: str | None = None,
    temperature: float = 0.2,
    keys: list[str] | None = None,
    retries: int = 1,
):
    """JSON 답변 (dict 또는 list로 돌려줌). 프롬프트에 원하는 JSON 모양을 꼭 적어 주세요.

    keys: 답변이 꼭 가져야 하는 최상위 키 목록. 예) keys=["lines"]
          주면 답변이 dict인지, 그 키들이 있는지 검사하고 아니면 LLMError를 냅니다.
          (검사하지 않으면 data["lines"]에서 KeyError가 나서 화면이 멈춥니다)
    retries: 답변 형식이 깨졌을 때(JSON이 아님, 필수 키 없음) 다시 요청하는 횟수. 기본 1번.
             Gemini가 가끔(약 30번에 1번) 형식이 깨진 답을 보내서 넣음 (prompts/style.md).
             한도 초과·네트워크 오류는 다시 요청하지 않고 바로 LLMError.
    """
    for attempt in range(retries + 1):
        raw = _call(prompt, system, temperature, as_json=True)
        try:
            return _parse_json(raw, keys)
        except LLMError:
            if attempt == retries:
                raise


# ---- 임베딩 (검증용) ----------------------------------------------------------
# 문장을 숫자 벡터로 바꿔서 "뜻이 얼마나 비슷한지" 계산할 때 씁니다.
# 직접 부르기보다 core/evaluate.py의 similarity()를 쓰세요.

@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def _embed_cached(texts: tuple[str, ...]) -> list[list[float]]:
    from google.genai import types

    try:
        response = _client().models.embed_content(
            model=EMBEDDING_MODEL,
            contents=list(texts),
            config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
        )
    except Exception as e:
        if _is_quota_error(e):
            raise LLMQuotaError(f"Gemini 사용량 한도를 넘었어요. 조장에게 알려 주세요: {e}") from e
        raise LLMError(f"임베딩 호출 실패: {e}") from e
    return [list(e.values) for e in response.embeddings]


def embed(texts: list[str]) -> list[list[float]]:
    """문장 목록 → 벡터 목록 (같은 문장은 캐시에서 바로). API 키가 없으면 LLMError"""
    if not is_available():
        raise LLMError("API 키가 없어 임베딩을 계산할 수 없어요.")
    if not texts:
        return []
    return _embed_cached(tuple(texts))
