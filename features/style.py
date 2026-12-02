"""
③ 맞춤형 말투 변환 — 담당: 3번 (UI 통합도 3번)

할 일
- convert_style(summary, terms, style): 원본 요약과 용어 설명을 선택한 말투로 바꾼다.
- 말투별 프롬프트 설계 (STYLE_GUIDES 채우기)
- 정보 보존 검증: 변환 후에도 숫자·금리·날짜·핵심 개념이 그대로인지 확인

지켜야 할 것
- 반환 형식은 core/schemas.py의 StyledResult
- 용어 이름(term)과 요약 문장 개수(3개)는 바꾸지 않는다
- 원본(①②)을 다시 만들지 않는다. 말투만 바꾼다.
"""

import json

from core import llm
from core.config import DEFAULT_STYLE
from core.schemas import StyledResult, Summary, Term

# TODO(3번): 말투별 지시문을 구체적으로 다듬기 (prompts/style.md에 버전 기록)
STYLE_GUIDES = {
    "초급자": "금융을 처음 접하는 성인에게 설명하듯 친절한 존댓말. 전문 용어는 풀어서 쓴다.",
    "초초급자": "초등학생도 이해할 수 있게 아주 쉬운 단어와 생활 속 비유를 쓴다.",
    "고양이": "귀여운 고양이 캐릭터 말투. 문장 끝에 '~냥'을 붙인다. 내용은 정확하게 유지한다.",
}


def convert_style(summary: Summary, terms: list[Term], style: str = DEFAULT_STYLE) -> StyledResult:
    if not llm.is_available():
        return _dummy_styled(summary, terms, style)

    source = {
        "summary_lines": summary["lines"],
        "terms": [
            {"term": t["term"], "explanation": t["easy_explanation"], "example": t["example"]}
            for t in terms
        ],
    }
    data = llm.generate_json(
        keys=["summary_lines", "terms"],
        system="너는 내용은 그대로 두고 말투만 바꾸는 편집자야.",
        prompt=(
            f"[말투 지시]\n{STYLE_GUIDES[style]}\n\n"
            "[규칙]\n"
            "- 숫자, 금리, 날짜, 고유명사, 핵심 개념은 절대 바꾸거나 빼지 마.\n"
            "- summary_lines는 3문장 그대로, terms의 term 이름은 그대로 둬.\n"
            "- 입력과 같은 JSON 형식으로만 답해.\n\n"
            f"[입력]\n{json.dumps(source, ensure_ascii=False)}"
        ),
    )
    return {
        "style": style,
        "summary_lines": _align_lines(data.get("summary_lines"), summary["lines"]),
        "terms": _align_terms(data.get("terms"), terms),
    }


# ---- Gemini 답을 원본 모양에 맞추기 ---------------------------------------------
# Gemini가 용어 이름을 바꾸거나, 용어를 빼먹거나, 순서를 바꾸거나, 문장 수를 다르게 줘도
# 화면이 멈추거나 [단어장에 저장]이 실패하지 않도록 원본 순서·이름·개수에 맞춘다.

def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _align_lines(styled, original: list[str]) -> list[str]:
    """요약 문장 수를 원본과 같게. 모자라거나 비어 있으면 그 자리는 원본 문장으로 채움"""
    if isinstance(styled, str):
        styled = [styled]
    styled = [_text(s) for s in styled] if isinstance(styled, list) else []
    return [styled[i] if i < len(styled) and styled[i] else line for i, line in enumerate(original)]


def _name_key(name) -> str:
    return "".join(_text(name).split())  # "가계 부채"와 "가계부채"를 같은 용어로


def _align_terms(styled, original: list[Term]) -> list[dict]:
    """용어 목록을 원본과 같은 순서·이름·개수로.
    1) 이름이 같은(띄어쓰기 무시) 답을 먼저 짝짓고 2) 남은 원본에는 아직 안 쓴 답을 같은 순번부터 짝지음.
    한 번 쓴 답은 다시 쓰지 않음. 짝이 없거나 설명이 비면 원본 쉬운 설명·예시를 그대로 보여줌"""
    items = [t for t in styled if isinstance(t, dict)] if isinstance(styled, list) else []
    used: set[int] = set()
    matched: dict[int, dict] = {}
    for i, orig in enumerate(original):  # 1) 이름으로 짝짓기
        for j, item in enumerate(items):
            if j not in used and _name_key(item.get("term")) == _name_key(orig["term"]):
                matched[i] = item
                used.add(j)
                break
    original_names = {_name_key(o["term"]) for o in original}
    for i in range(len(original)):  # 2) 남은 원본은 "다른 원본 용어의 답이 아닌" 답과 같은 순번부터 짝짓기
        if i in matched:
            continue
        for j in [i] + [k for k in range(len(items)) if k != i]:
            # 이름이 비었거나 말투 변환이 바꾼 이름인 답만 씀 → 다른 용어의 설명을 가져오지 않음
            if j < len(items) and j not in used and _name_key(items[j].get("term")) not in original_names:
                matched[i] = items[j]
                used.add(j)
                break
    result = []
    for i, orig in enumerate(original):
        match = matched.get(i, {})
        result.append({
            "term": orig["term"],  # 용어 이름은 항상 원본 그대로
            "explanation": _text(match.get("explanation")) or orig["easy_explanation"],
            "example": _text(match.get("example")) or orig["example"],
        })
    return result


def _dummy_styled(summary: Summary, terms: list[Term], style: str) -> StyledResult:
    tail = "냥" if style == "고양이" else ""
    return {
        "style": style,
        "summary_lines": [f"({style}) {line}{tail}" for line in summary["lines"]],
        "terms": [
            {"term": t["term"], "explanation": f"({style}) {t['easy_explanation']}{tail}",
             "example": t["example"]}
            for t in terms
        ],
    }
