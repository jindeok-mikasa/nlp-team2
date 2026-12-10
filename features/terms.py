"""
② 금융 용어 정리 — 담당: 2번

할 일
- extract_terms(article): 기사에서 어려운 금융 용어를 최대 MAX_TERMS개 뽑고
  정의, 쉬운 설명(초급자 수준), 예시, 기사 속 문장을 함께 만든다.

지켜야 할 것
- 반환 형식은 core/schemas.py의 Term 목록
- 여기서 만든 설명이 '정확한 원본'. 말투 변환(③)은 이걸 바탕으로 말투만 바꿉니다.
- 정의가 틀리지 않았는지 검증 (prompts/ 폴더에 버전별 기록)
"""

import re

from core import evaluate, llm
from core.config import MAX_TERMS
from core.schemas import Article, Term


# 프롬프트 기록: prompts/terms.md (v5)
SYSTEM = "너는 금융 뉴스를 처음 읽는 사람에게 용어를 정확하고 쉽게 설명하는 선생님이야."

PROMPT = """다음 기사에서 금융 초보자가 어려워할 금융·경제 용어를 최대 {n}개 골라.

[어려운 용어 기준]
- 포함: 금융·경제 전문용어 (예: 기준금리, 국고채, 듀레이션, 스프레드, 유동성, 환율 변동성)
- 제외: 일상어(시장, 경제, 정부, 발표), 숫자·날짜, 기관·위원회·회사·인명(한국은행, 연방공개시장위원회, 금융위원회, 삼성전자)
- 기사에 적힌 표기 그대로 쓸 것 (띄어쓰기 포함). 기사에 없는 단어는 만들지 말 것
- 용어는 뜻이 완성된 형태로 (예: "중립"이 아니라 기사에 쓰인 "중립금리")
- 핵심 용어 뒤에 흑자·잔액·인하·증가 같은 말을 붙이지 말 것 (예: "경상수지 흑자" → "경상수지", "가계대출 잔액" → "가계대출")
- 같은 대상을 가리키거나 한쪽이 다른 쪽의 한 종류인 용어(예: 국채와 국고채, 통화정책과 제약적 통화정책)는 하나만 고를 것
- 같은 계열 용어(예: 주택담보대출·신용대출·기타대출처럼 대출 종류 여러 개)는 1~2개만 고르고, 남은 자리는 다른 개념에 줄 것

[순서]
- 초보자가 처음 들어 봤을 가능성이 높고, 모르면 기사 핵심을 놓치는 용어부터 (예: 대출 규제 기사라면 "스트레스 DSR" 같은 규제 이름이 "가계대출"보다 앞)
- 이미 널리 아는 쉬운 용어(예: 가계대출, 인플레이션)는 뒤로

[각 용어마다]
- definition: 정확한 정의 1~2문장 (교과서 수준, 확실하지 않은 내용은 쓰지 말 것)
- easy_explanation: 금융을 처음 접하는 성인도 이해할 쉬운 설명 1~2문장
- example: 기사 내용을 다시 쓰지 말고, 기사와 상관없는 일상생활 비유 1문장 (용돈, 장보기, 대출, 적금 같은 상황)
  비유는 정의와 어긋나면 안 됨 (비유만 읽어도 뜻을 잘못 이해하지 않게)
- 숫자·금리·날짜를 새로 지어내지 말 것

[좋은 예시] (형식과 말투만 참고. 이 문장을 그대로 쓰지 말고, 기사에 이 용어가 나와도 새로 써)
{{"term": "복리", "definition": "원금뿐 아니라 이미 붙은 이자에도 다시 이자를 계산하는 방식이다.",
  "easy_explanation": "이자에 또 이자가 붙어서 시간이 갈수록 돈이 눈덩이처럼 불어나는 방식이에요.",
  "example": "적금을 오래 넣어 둘수록 처음보다 이자가 점점 더 많이 붙는 것과 같아요."}}

형식(JSON만): {{"terms": [{{"term": "", "definition": "", "easy_explanation": "", "example": ""}}]}}

[기사]
{text}"""


def extract_terms(article: Article) -> list[Term]:
    if not llm.is_available():
        return _dummy_terms()

    text = article["text"]
    data = llm.generate_json(
        keys=["terms"],
        system=SYSTEM,
        temperature=0.2,
        # 몇 개는 아래 검사에서 빠질 수 있어서 넉넉히 요청
        prompt=PROMPT.format(n=MAX_TERMS + 2, text=text),
    )

    candidates: list[Term] = []
    seen: set[str] = set()
    for raw in data.get("terms", []):
        t = _as_term(raw)
        name = t["term"].strip()
        key = _norm(name)
        # 환각 방지 ①: 기사 본문에 실제로 나오는 용어만 (LLM이 지어낸 용어 제거)
        # 환각 방지 ②: 같은 용어 중복 제거
        if not name or key in seen or key not in _norm(text):
            continue
        if not t["definition"] or not t["easy_explanation"]:
            continue
        seen.add(key)
        t["term"] = name
        # 환각 방지 ③: 기사 속 문장은 LLM에게 쓰게 하지 않고 코드가 원문에서 찾아서 넣음
        t["context"] = find_sentence(text, name)
        candidates.append(t)

    # 환각 방지 ④ (v4): 다른 용어 안에 통째로 들어간 용어(통화정책 ⊂ 제약적 통화정책)는 짧은 쪽만
    candidates = drop_contained(candidates)
    # 환각 방지 ⑤ (v3): 뜻이 거의 같은 용어(국채/국고채)는 먼저 뽑힌 하나만
    return merge_similar(candidates)[:MAX_TERMS]


def drop_contained(terms: list[Term]) -> list[Term]:
    """한 용어가 다른 용어 안에 통째로 들어 있으면 긴 쪽(수식어가 붙은 표현)을 뺀다.
    예: 기준금리 / 기준금리 인하 사이클 → 기준금리, 통화정책 / 제약적 통화정책 → 통화정책"""
    keys = [_norm(t["term"]) for t in terms]
    return [t for i, t in enumerate(terms)
            if not any(j != i and keys[j] != keys[i] and keys[j] in keys[i] for j in range(len(terms)))]


# 임베딩 유사도 기준 (prompts/terms.md v3 실험: 국채-국고채 0.98, 국채-국가채무 0.926, 나머지 0.87 이하)
SIMILAR_THRESHOLD = 0.95


def merge_similar(terms: list[Term]) -> list[Term]:
    """용어 이름의 임베딩 유사도가 SIMILAR_THRESHOLD 이상이면 뒤에 나온 용어를 뺀다 (D-23).
    임베딩 호출이 실패하면 그대로 돌려줌 (화면이 멈추지 않게)."""
    if len(terms) < 2:
        return terms
    try:
        m = evaluate.similarity_matrix([t["term"] for t in terms])
    except Exception:
        return terms
    kept: list[int] = []
    for i in range(len(terms)):
        if all(m[i][j] < SIMILAR_THRESHOLD for j in kept):
            kept.append(i)
    return [terms[i] for i in kept]


def _norm(s: str) -> str:
    """띄어쓰기 차이(기준 금리 / 기준금리)를 무시하고 비교"""
    return re.sub(r"\s+", "", s)


def find_sentence(text: str, term: str) -> str:
    """기사 원문에서 용어가 처음 나오는 문장을 그대로 돌려줌"""
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    key = _norm(term)
    for s in sentences:
        if key in _norm(s):
            return s.strip()
    return ""


def _as_term(t: dict) -> Term:
    return {
        "term": t.get("term", ""),
        "definition": t.get("definition", ""),
        "easy_explanation": t.get("easy_explanation", ""),
        "example": t.get("example", ""),
        "context": t.get("context", ""),
    }


def _dummy_terms() -> list[Term]:
    return [
        {
            "term": "기준금리",
            "definition": "[연습용] 중앙은행이 정하는 정책 금리로, 시중 금리의 기준이 된다.",
            "easy_explanation": "[연습용] 모든 이자의 '출발점'이 되는 금리예요.",
            "example": "[연습용] 기준금리가 오르면 대출 이자도 대체로 올라요.",
            "context": "한국은행 금융통화위원회는 기준금리를 연 2.50%로 동결했다.",
        },
        {
            "term": "가계부채",
            "definition": "[연습용] 가계가 금융기관 등에서 빌린 돈의 총합.",
            "easy_explanation": "[연습용] 우리나라 집집마다 진 빚을 모두 더한 거예요.",
            "example": "[연습용] 주택담보대출, 신용대출이 모두 포함돼요.",
            "context": "가계부채 증가세가 이어져 인하를 미뤘다.",
        },
    ]
