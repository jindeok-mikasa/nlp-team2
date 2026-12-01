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

from core import llm
from core.config import MAX_TERMS
from core.schemas import Article, Term


def extract_terms(article: Article) -> list[Term]:
    if not llm.is_available():
        return _dummy_terms()

    # TODO(2번): 프롬프트 개선 (어떤 단어를 '어려운 용어'로 볼지 기준 정하기)
    data = llm.generate_json(
        keys=["terms"],
        system="너는 금융 용어를 정확하고 쉽게 설명하는 선생님이야.",
        prompt=(
            f"다음 기사에서 금융 초보자가 어려워할 금융 용어를 최대 {MAX_TERMS}개 골라.\n"
            "각 용어마다 정확한 정의, 초보자용 쉬운 설명, 생활 속 예시, 기사에서 그 용어가 나온 문장을 써.\n"
            '형식: {"terms": [{"term": "", "definition": "", "easy_explanation": "", '
            '"example": "", "context": ""}]}\n\n'
            f"[기사]\n{article['text']}"
        ),
    )
    return [_as_term(t) for t in data["terms"]][:MAX_TERMS]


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
