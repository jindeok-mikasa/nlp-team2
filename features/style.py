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

# 프롬프트 기록: prompts/style.md (v5)
STYLE_GUIDES = {
    "초급자": (
        "금융을 처음 접하는 성인 눈높이.\n"
        "- 모든 문장을 '~해요/~이에요/~예요'로 끝나는 친절한 존댓말로 쓴다.\n"
        "- 기사체 한자어(단행, 시사, 경신, 전환 등)는 쉬운 말로 풀어 쓴다. 금융 용어 자체는 그대로 쓰고, 필요하면 짧게 풀어 준다.\n"
        "- 한 문장은 80자 안팎."
    ),
    "초초급자": (
        "초등학생 눈높이.\n"
        "- 모든 문장을 '~해요/~이에요/~예요'로 끝나는 다정한 존댓말로 쓴다. 반말('~했어', '~야')과 '~답니다'는 쓰지 않는다.\n"
        "- 어려운 단어는 초등학생이 아는 쉬운 단어로 바꿔 쓴다.\n"
        "- 문장은 짧게(한 문장 60자 안팎, 한 문장에 한 가지 내용). 대신 summary_lines 한 항목에 짧은 문장 2~3개를 써도 된다.\n"
        "- 어려운 내용도 빼지 말고 쉬운 말로 풀어서 모두 담는다 ('경제 상황을 지켜본다'처럼 뭉뚱그리지 말 것).\n"
        "- 용어 explanation: 원래 뜻을 초등학생이 아는 쉬운 단어로 정확하게 다시 쓴다. 여기에는 비유를 쓰지 않는다 (뜻이 틀어지기 쉬움).\n"
        "- 용어 example: 용돈, 저금통, 장보기, 학교 같은 초등학생의 생활 속 예로 다시 쓴다. 비유는 여기에만."
    ),
    "고양이": (
        "팀 고양이 캐릭터 '돈냥이'가 친구에게 알려 주는 말투. 내용은 초급자 눈높이로 쉽게.\n"
        "- 모든 문장 끝을 고양이 어미로 끝낸다: '~했다냥', '~이다냥', '~거다냥', '~할까냥?' 같은 식.\n"
        "- 존댓말 뒤에 냥만 붙이지 않는다 ('~해요냥', '~예요냥' 금지). 기사체 문장 끝에 냥만 붙이지도 않는다.\n"
        "- 기사체 한자어는 쉬운 말로 풀어 쓴다. 이모지, 자기소개·인사 문장('돈냥이가 알려줄게')은 넣지 않는다."
    ),
}

# 말투마다 끝맺음이 어떻게 달라지는지 보여 주는 예시 (테스트 기사에 없는 문장)
STYLE_EXAMPLE = {
    "원문": "정부는 내년 청년 월세 지원 예산을 1,200억원으로 20% 늘리고 지원 횟수도 연 2회로 늘리기로 했다.",
    "초급자": "정부가 내년에 청년 월세를 도와주는 예산을 1,200억원으로 20% 늘리고, 도와주는 횟수도 1년에 2번으로 늘리기로 했어요.",
    "초초급자": "나라에서 내년에 청년들의 방값을 더 많이 도와줘요. 돈을 1,200억원으로 20% 늘리고, 1년에 2번 도와줘요.",
    "고양이": "정부가 내년에 청년 월세 도와주는 돈을 1,200억원으로 20% 늘리고, 1년에 2번 도와준다냥.",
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
        temperature=0.3,
        system="너는 내용은 그대로 두고 말투만 바꾸는 편집자야. 정보는 하나도 바꾸거나 빼지 않는다.",
        prompt=(
            f"[말투: {style}]\n{STYLE_GUIDES[style]}\n\n"
            "[바꿀 것]\n"
            "- summary_lines의 모든 문장, terms의 모든 explanation과 example을 위 말투로 다시 쓴다.\n"
            "- 입력 문장을 그대로 베끼지 말 것. term 이름만 그대로 둔다.\n\n"
            "[지킬 것]\n"
            "- 숫자, 금리, 날짜, 기관·인물 이름, 핵심 개념은 바꾸거나 빼지 마.\n"
            "- 원본 각 항목의 정보(무엇이, 얼마나, 왜, 어떻게 바뀌었는지·바뀔 전망)는 하나도 빼지 말고, 원본에 없는 말은 덧붙이지 마.\n"
            "- 숫자는 입력에 적힌 아라비아 숫자 그대로 쓴다. 횟수·개수도 마찬가지: '3회'는 '3번'(O), '세 번'(X). '연 1회'는 '1년에 1번'(O), '한 번'(X).\n"
            "- summary_lines는 입력과 같은 개수(3개). 한 항목 안에서 문장을 나누는 건 괜찮다.\n"
            "- terms는 입력과 같은 개수·순서, term 이름은 글자 하나도 바꾸지 마.\n"
            "- 입력과 같은 JSON 형식으로만 답해.\n\n"
            f"[말투 예시] (형식만 참고)\n원문: {STYLE_EXAMPLE['원문']}\n{style}: {STYLE_EXAMPLE[style]}\n\n"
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
