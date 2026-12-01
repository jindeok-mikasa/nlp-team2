"""
① 기사 요약 — 담당: 1번

할 일
1. fetch_article(url): URL에서 기사 본문 추출 (trafilatura 추천)
   - 추출 실패 시 ArticleFetchError를 발생시키면, 화면에서 "본문 직접 붙여넣기"로 안내합니다.
2. clean_text(text): 광고 문구, 기자 이메일, 저작권 문구 등 전처리
3. summarize(article): 3줄 요약 (Summary 형식, lines는 정확히 3개)

지켜야 할 것
- 반환 형식은 core/schemas.py의 Article, Summary를 그대로 지키기
- 숫자·금리·날짜를 빠뜨리지 않는지 검증 (prompts/ 폴더에 버전별 기록)
"""

from core import llm
from core.schemas import Article, Summary


class ArticleFetchError(Exception):
    """URL에서 본문을 가져오지 못했을 때"""


def fetch_article(url: str) -> Article:
    # TODO(1번): trafilatura로 본문 추출
    # 예시:
    #   import trafilatura
    #   html = trafilatura.fetch_url(url)
    #   text = trafilatura.extract(html) if html else None
    #   if not text: raise ArticleFetchError("본문을 찾지 못했어요")
    if not llm.is_available():
        return _dummy_article(url)
    raise ArticleFetchError("아직 구현 전이에요. 본문을 직접 붙여넣어 주세요.")


def article_from_text(text: str) -> Article:
    """사용자가 본문을 직접 붙여넣었을 때"""
    return {"url": "", "title": "", "text": clean_text(text)}


def clean_text(text: str) -> str:
    # TODO(1번): 전처리 규칙 추가
    return text.strip()


def summarize(article: Article) -> Summary:
    if not llm.is_available():
        return _dummy_summary()

    # TODO(1번): 프롬프트 개선 (v1 → v2 → v3, prompts/summary.md에 기록)
    data = llm.generate_json(
        keys=["lines"],
        system="너는 경제 뉴스를 정확하게 요약하는 기자야.",
        prompt=(
            "다음 기사를 핵심만 3문장으로 요약해.\n"
            '반드시 {"lines": ["문장1", "문장2", "문장3"]} 형식의 JSON으로만 답해.\n\n'
            f"[기사]\n{article['text']}"
        ),
    )
    return {"lines": list(data["lines"])[:3]}


# ---- 연습용 가짜 데이터 (API 키가 없을 때) ----------------------------------

def _dummy_article(url: str) -> Article:
    return {
        "url": url,
        "title": "[연습용] 한국은행, 기준금리 연 2.50%로 동결",
        "text": "한국은행 금융통화위원회는 기준금리를 연 2.50%로 동결했다. "
                "물가 상승률이 둔화했지만 가계부채 증가세가 이어져 인하를 미뤘다.",
    }


def _dummy_summary() -> Summary:
    return {"lines": [
        "[연습용] 한국은행이 기준금리를 연 2.50%로 동결했어요.",
        "[연습용] 물가 상승은 둔화했지만 가계부채가 계속 늘고 있어요.",
        "[연습용] 그래서 금리 인하를 다음으로 미뤘어요.",
    ]}
