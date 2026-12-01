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
        "summary_lines": list(data["summary_lines"])[:3],
        "terms": [
            {"term": t["term"], "explanation": t["explanation"], "example": t["example"]}
            for t in data["terms"]
        ],
    }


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
