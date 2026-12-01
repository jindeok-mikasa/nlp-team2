"""
기능 사이에 주고받는 데이터 형식 (팀 공통 약속)

⚠️ 이 파일의 형식은 조장과 상의 없이 바꾸지 마세요.
   형식이 바뀌면 다른 사람 기능이 깨집니다.

바이브코딩 팁: AI에게 코드를 부탁할 때 이 파일을 같이 붙여넣고
"이 형식을 그대로 지켜서 만들어 줘"라고 요청하세요.

흐름:
    ① summary.py  →  Article, Summary
    ② terms.py    →  list[Term]
    ③ style.py    →  StyledResult   (① ②의 원본을 말투만 바꿈)
    ② vocab.py    →  VocabItem      (Supabase 단어장)
                  →  HistoryItem    (최근 읽은 뉴스)
    ④ quiz.py     →  list[QuizItem]
"""

from typing import Literal, TypedDict


# ① 기사 요약 담당 ------------------------------------------------------------

class Article(TypedDict):
    """URL에서 뽑아낸 기사 본문"""
    url: str        # 기사 주소 (직접 붙여넣은 경우 "")
    title: str      # 기사 제목 (모르면 "")
    text: str       # 전처리가 끝난 본문


class Summary(TypedDict):
    """3줄 요약 (원본, 말투 변환 전)"""
    lines: list[str]   # 정확히 3개의 문장


# ② 금융 용어 담당 ------------------------------------------------------------

class Term(TypedDict):
    """기사에서 뽑은 금융 용어 1개 (원본, 말투 변환 전)"""
    term: str               # 용어. 예: "기준금리"
    definition: str         # 정확한 정의
    easy_explanation: str   # 쉬운 설명 (기본 초급자 수준)
    example: str            # 이해를 돕는 예시
    context: str            # 기사 속에서 이 용어가 나온 문장


class AnalysisResult(TypedDict):
    """① + ② 결과 묶음. 말투를 바꿔도 이건 다시 만들지 않는다."""
    article: Article
    summary: Summary
    terms: list[Term]


# ③ 말투 변환 담당 ------------------------------------------------------------

Style = Literal["초급자", "초초급자", "고양이"]


class StyledTerm(TypedDict):
    term: str           # 용어 이름은 바꾸지 않는다
    explanation: str    # 말투가 적용된 설명
    example: str        # 말투가 적용된 예시


class StyledResult(TypedDict):
    """화면에 실제로 보여주는 결과"""
    style: Style
    summary_lines: list[str]   # 말투가 적용된 3줄 요약
    terms: list[StyledTerm]


# ② 단어장 (Supabase) ---------------------------------------------------------

class VocabItem(TypedDict):
    """Supabase vocab 테이블의 한 줄 (sql/vocab.sql 참고)"""
    user_email: str
    term: str
    definition: str
    easy_explanation: str
    example: str
    article_url: str     # 붙여넣은 본문이면 ""
    article_title: str   # 단어장 화면 "출처: 기사 제목 ↗"에 사용 (모르면 "")


class HistoryItem(TypedDict):
    """최근 읽은 뉴스 1개 (Supabase read_history 테이블, sql/read_history.sql 참고)"""
    user_email: str      # 로그인 전에는 "" (화면을 켜 둔 동안 session_state에만 보관)
    article_url: str     # 붙여넣은 본문은 "pasted:<해시>" → features/vocab.py의 history_key()
    title: str           # 붙여넣은 본문은 본문 앞 30자 + "…"
    read_at: str         # ISO 시간 문자열


# ④ 퀴즈 담당 -----------------------------------------------------------------

class QuizItem(TypedDict):
    type: Literal["객관식", "OX"]
    question: str
    options: list[str]   # 객관식: 보기 4개 / OX: ["O", "X"]
    answer: str          # options 중 하나와 정확히 같은 문자열
    explanation: str     # 해설
    term: str            # 어떤 용어에 대한 문제인지
