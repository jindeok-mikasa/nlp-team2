"""
돈독 — 어려운 금융 뉴스, 내 눈높이로 읽기

실행:  streamlit run app.py

화면 담당: 3번 — 메뉴 이동, 뉴스 읽기 화면, 왼쪽 바 배치
각 기능의 화면 조각은 그 기능 파일의 함수로 만들고, 여기서는 불러서 배치만 합니다. (D-18)
  - 로그인 영역·안내 창·단어장 화면: features/vocab.py (2번)
  - 퀴즈 화면: features/quiz.py (4번)
session_state 키 이름은 core/state.py의 상수를 씁니다.
흐름: 기사 URL + 말투 선택 → ① 요약 + ② 용어 → ③ 말투 변환
      → [단어장에 저장] 누를 때 로그인 → 단어장 / 퀴즈
"""

import streamlit as st

from core import llm, state
from core.config import APP_NAME, APP_TAGLINE, DEFAULT_STYLE, STYLES
from core.schemas import AnalysisResult, Article, StyledResult
from features import quiz, style, summary, terms, vocab

st.set_page_config(page_title=APP_NAME, page_icon="📰", layout="centered")


# ---- 분석 (캐시) -------------------------------------------------------------
# 같은 URL/본문은 API를 다시 부르지 않습니다.
# 로그인하고 돌아와서 같은 URL을 넣으면 바로 결과가 나옵니다.

def _analyze(article: Article) -> AnalysisResult:
    return {
        "article": article,
        "summary": summary.summarize(article),
        "terms": terms.extract_terms(article),
    }


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def analyze_url(url: str) -> AnalysisResult:
    return _analyze(summary.fetch_article(url))


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def analyze_text(text: str) -> AnalysisResult:
    return _analyze(summary.article_from_text(text))


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def styled_result(analysis: AnalysisResult, style_name: str) -> StyledResult:
    # 말투를 바꿀 때는 이것만 다시 실행됩니다 (요약·용어 추출은 다시 안 함)
    return style.convert_style(analysis["summary"], analysis["terms"], style_name)


def run_analysis(kind: str, value: str):
    with st.spinner("기사를 읽고 있어요..."):
        try:
            result = analyze_url(value) if kind == "url" else analyze_text(value)
        except summary.ArticleFetchError as e:
            st.error(f"기사 본문을 가져오지 못했어요. 아래 '본문 직접 붙여넣기'를 이용해 주세요. ({e})")
            return
        except llm.LLMError as e:
            st.error(f"AI 응답에 문제가 생겼어요. 잠시 후 다시 시도해 주세요. ({e})")
            return
    st.session_state[state.ANALYSIS] = result
    # TODO(3번): 최근 읽은 뉴스에 추가 → vocab.record_read(vocab.current_user_email(), result["article"])


# ---- 사이드바 ----------------------------------------------------------------

def sidebar() -> str:
    with st.sidebar:
        st.title(f"📰 {APP_NAME}")
        st.caption(APP_TAGLINE)
        page = st.radio("메뉴", ["📰 뉴스 읽기", "📒 내 단어장", "📝 퀴즈"], label_visibility="collapsed")

        # TODO(3번): 최근 읽은 뉴스 목록 → vocab.load_history(vocab.current_user_email())

        st.divider()
        vocab.render_login_box()  # 2번

        if not llm.is_available():
            st.info("API 키가 없어 연습용 가짜 데이터로 동작 중이에요.")
    return page


# ---- 페이지: 뉴스 읽기 --------------------------------------------------------

def page_news():
    st.header("어떤 기사가 어려웠나요?")

    with st.form("url_form"):
        url = st.text_input("기사 URL", placeholder="경제 기사 주소를 붙여넣고 Enter", label_visibility="collapsed")
        submitted = st.form_submit_button("읽기", type="primary")

    style_name = st.selectbox(
        "말투",
        list(STYLES),
        index=list(STYLES).index(DEFAULT_STYLE),
        format_func=lambda s: f"{s} · {STYLES[s]}",
        key=state.STYLE,
    )

    with st.expander("URL이 안 될 때: 기사 본문 직접 붙여넣기"):
        pasted = st.text_area("기사 본문", height=150, label_visibility="collapsed")
        if st.button("붙여넣은 본문으로 읽기") and pasted.strip():
            run_analysis("text", pasted)

    # 로그인 후 돌아왔을 때 주소에 남은 URL로 복원 시도 (2번이 동작 여부 테스트)
    restore_url = st.query_params.get("url")
    if submitted and url.strip():
        st.query_params["url"] = url.strip()
        run_analysis("url", url.strip())
    elif restore_url and state.ANALYSIS not in st.session_state:
        run_analysis("url", restore_url)

    analysis = st.session_state.get(state.ANALYSIS)
    if analysis:
        show_result(analysis, style_name)


def show_result(analysis: AnalysisResult, style_name: str):
    try:
        with st.spinner(f"'{style_name}' 말투로 바꾸는 중..."):
            result = styled_result(analysis, style_name)
    except llm.LLMError as e:
        st.error(f"말투 변환에 실패했어요. ({e})")
        return

    article = analysis["article"]
    if article["title"]:
        st.subheader(article["title"])

    st.markdown("#### 📌 3줄 요약")
    with st.container(border=True):
        for line in result["summary_lines"]:
            st.markdown(f"- {line}")

    st.markdown("#### 📖 어려운 용어")
    originals = {t["term"]: t for t in analysis["terms"]}
    for t in result["terms"]:
        with st.expander(f"**{t['term']}**", expanded=True):
            st.write(t["explanation"])
            if t["example"]:
                st.caption(f"예시: {t['example']}")
            if st.button("단어장에 저장", key=f"save_{t['term']}"):
                save_to_vocab(originals.get(t["term"]), article)


def save_to_vocab(term, article: Article):
    if term is None:
        st.error("저장할 용어 정보를 찾지 못했어요.")
        return
    email = vocab.current_user_email()
    if not email:
        vocab.request_login(term, article)  # 2번: 로그인 안내 창
        return
    try:
        # 단어장에는 정확한 원본 설명을 저장
        vocab.save_term(email, term, article["url"], article["title"])
        st.toast(f"'{term['term']}' 저장 완료!")
    except Exception as e:
        st.error(f"단어장 저장에 실패했어요. ({e})")


# ---- 페이지: 단어장 (화면 본문은 features/vocab.py, 2번) ------------------------

def page_vocab():
    st.header("📒 내 단어장")
    email = vocab.require_login()
    if email:
        vocab.render_vocab_page(email)


# ---- 페이지: 퀴즈 (화면 본문은 features/quiz.py, 4번) ---------------------------

def page_quiz():
    st.header("📝 금융 용어 퀴즈")
    email = vocab.require_login()
    if email:
        quiz.render_quiz_page(email)


# ---- 실행 --------------------------------------------------------------------

PAGES = {"📰 뉴스 읽기": page_news, "📒 내 단어장": page_vocab, "📝 퀴즈": page_quiz}
PAGES[sidebar()]()
