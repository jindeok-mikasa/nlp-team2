"""결과 검증 도우미 (조장) — 프롬프트 개선 기록에 '숫자'를 붙이기 위한 공통 함수 (D-23)

앱 화면에는 쓰지 않고, 각자 프롬프트를 v1 → v2 → v3로 고치면서
결과가 좋아졌는지 확인할 때 씁니다. 결과는 prompts/*.md에 표로 기록하세요.

    from core import evaluate

    evaluate.similarity("원본 요약", "고양이 말투 요약")        # 0.973 (뜻이 비슷할수록 1에 가까움)
    evaluate.missing_numbers("연 2.50%로 동결", "연 3.50%로 동결")  # ['2.50'] (빠지거나 바뀐 숫자)
    evaluate.check_preserved("원본", "변환본")                  # 위 두 가지를 한 번에

⚠️ 임베딩 유사도는 "뜻"은 잘 잡지만 숫자가 바뀐 건 거의 못 잡습니다.
   (예: 2.50% → 3.50%로 틀려도 0.967) → 숫자는 missing_numbers()로 따로 확인하세요.

유사도 기준(참고, 2026-12-01 gemini-embedding-001로 측정):
    문장: 같은 내용 말투만 바꿈 ≈ 0.97 / 숫자 빠진 요약 ≈ 0.92 / 무관한 문장 ≈ 0.74
    용어: 금융 용어끼리는 원래 높게 나옴(0.83~0.91). 기준금리~정책금리처럼 거의 같은 뜻 ≈ 0.945
          → 중복 용어로 볼 기준은 0.94 이상 정도
숫자 검사 한계: "2조3천억"처럼 한글이 섞인 숫자는 "2", "3"으로 나뉘어 비교됩니다.
"""

import math
import re

from core import llm

# 숫자 (쉼표·소수점 포함). 예: 2.50, 1,400, 6.4, 2026
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def similarity(a: str, b: str) -> float:
    """두 글의 뜻이 얼마나 비슷한지 0~1 (임베딩 코사인 유사도). API 키 필요"""
    va, vb = llm.embed([a, b])
    return round(cosine(va, vb), 3)


def similarity_matrix(texts: list[str]) -> list[list[float]]:
    """여러 글끼리 서로의 유사도 표. 예: 용어 목록에서 비슷한 용어(중복) 찾기, 퀴즈 오답 보기 고르기"""
    vecs = llm.embed(texts)
    return [[round(cosine(a, b), 3) for b in vecs] for a in vecs]


def extract_numbers(text: str) -> list[str]:
    """글 속 숫자 목록. 쉼표는 지우고 비교 (1,400 → 1400)"""
    return [n.replace(",", "") for n in _NUMBER.findall(text)]


def missing_numbers(original: str, converted: str) -> list[str]:
    """원본에 있던 숫자 중 변환본에 없는 것 (빠졌거나 바뀐 숫자). 빈 목록이면 숫자가 모두 그대로"""
    kept = set(extract_numbers(converted))
    return [n for n in dict.fromkeys(extract_numbers(original)) if n not in kept]


def check_preserved(original: str, converted: str) -> dict:
    """말투 변환·요약 검증을 한 번에: 뜻 유사도 + 빠진 숫자

    반환: {"similarity": 0.97, "missing_numbers": [], "ok": True}
    ok 기준: 숫자가 하나도 안 빠지고 유사도 0.9 이상 (기준은 각자 기록하며 조정 가능)
    """
    sim = similarity(original, converted)
    missing = missing_numbers(original, converted)
    return {"similarity": sim, "missing_numbers": missing, "ok": not missing and sim >= 0.9}
