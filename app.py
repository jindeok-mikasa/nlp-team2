"""
돈독 — 어려운 금융 뉴스, 내 눈높이로 읽기

실행:  streamlit run app.py

화면 담당: 3번 — 메뉴 이동, 뉴스 읽기 화면, 왼쪽 바 배치
각 기능의 화면 조각은 그 기능 파일의 함수로 만들고, 여기서는 불러서 배치만 합니다. (D-18)
  - 로그인 영역·안내 창·단어장 화면: features/vocab.py (2번)
  - 퀴즈 화면: features/quiz.py (4번)
session_state 키 이름은 core/state.py의 상수를 씁니다.

⚠️ 틀(D-21): 왼쪽 바(로고·메뉴·최근 읽은 뉴스·로그인 영역)와 첫 화면 입력창의 모양은
   화면명세서대로 유지합니다. 색·글꼴·CSS는 core/theme.py와 .streamlit/config.toml (조장).
   결과 카드 등 화면 안쪽은 자유롭게 바꿔도 됩니다.
흐름: 기사 URL + 말투 선택 → ① 요약 + ② 용어 → ③ 말투 변환
      → [단어장에 저장] 누를 때 로그인 → 단어장 / 퀴즈
"""

import hashlib
from pathlib import Path

import streamlit as st

from core import llm, state, theme
from core.config import APP_NAME, DEFAULT_STYLE, STYLES
from core.schemas import AnalysisResult, Article, StyledResult
from features import quiz, style, summary, terms, vocab

st.set_page_config(page_title=APP_NAME, page_icon="📰", layout="centered", initial_sidebar_state="expanded")
theme.apply_theme()


# ---- 분석 (캐시) -------------------------------------------------------------
# 같은 URL/본문은 API를 다시 부르지 않습니다.
# 단, 요약·용어·말투 코드(프롬프트)를 고치면 캐시가 자동으로 새로 계산됩니다 (_prompt_version).

_PROMPT_FILES = ["features/summary.py", "features/terms.py", "features/style.py", "core/llm.py", "core/config.py"]


def _prompt_version() -> str:
    """프롬프트가 들어 있는 파일 내용의 지문. 파일을 고치면 값이 바뀌어 캐시가 무효화됨"""
    root = Path(__file__).parent
    h = hashlib.sha256()
    for name in _PROMPT_FILES:
        h.update((root / name).read_bytes())
    return h.hexdigest()[:12]


def _analyze(article: Article) -> AnalysisResult:
    return {
        "article": article,
        "summary": summary.summarize(article),
        "terms": terms.extract_terms(article),
    }


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def analyze_url(url: str, version: str) -> AnalysisResult:
    return _analyze(summary.fetch_article(url))


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def analyze_text(text: str, version: str) -> AnalysisResult:
    return _analyze(summary.article_from_text(text))


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def styled_result(analysis: AnalysisResult, style_name: str, version: str) -> StyledResult:
    # 말투를 바꿀 때는 이것만 다시 실행됩니다 (요약·용어 추출은 다시 안 함)
    return style.convert_style(analysis["summary"], analysis["terms"], style_name)


def run_analysis(kind: str, value: str):
    with st.spinner("기사를 읽고 있어요..."):
        try:
            version = _prompt_version()
            result = analyze_url(value, version) if kind == "url" else analyze_text(value, version)
        except summary.ArticleFetchError as e:
            st.error(f"기사 본문을 가져오지 못했어요. 'URL이 안 되면 본문 붙여넣기'를 이용해 주세요. ({e})")
            st.session_state[state.SHOW_PASTE] = True
            return
        except llm.LLMQuotaError as e:
            st.error(f"Gemini 사용량 한도를 넘었어요. 조장에게 알려 주세요. ({e})")
            return
        except llm.LLMError as e:
            st.error(f"AI 응답에 문제가 생겼어요. 잠시 후 다시 시도해 주세요. ({e})")
            return
        except Exception as e:  # 그 밖의 예상 못한 오류 (네트워크, 답 형식 등) → 화면이 멈추지 않게
            st.error(f"기사를 분석하다가 문제가 생겼어요. 본문 붙여넣기로 다시 해 보거나 디스코드에 알려 주세요. ({type(e).__name__}: {e})")
            return
    st.session_state[state.ANALYSIS] = result
    st.session_state[state.SHOW_PASTE] = False  # 다 읽었으면 붙여넣기 칸은 접기
    vocab.record_read(vocab.current_user_email(), result["article"])  # 최근 읽은 뉴스 맨 위에 추가
    st.rerun()  # 왼쪽 바는 이미 그려졌으니, 다시 그려서 방금 읽은 기사를 목록에 보여줌


# ---- 왼쪽 바 (틀: 화면명세서 공통 레이아웃) ------------------------------------

MENU = [  # (key, 이름, 선 아이콘: 메모지 / 책 / 물음표 동그라미)
    ("news", "뉴스 읽기", ":material/description:"),
    ("vocab", "내 단어장", ":material/book:"),
    ("quiz", "퀴즈", ":material/help:"),
]


def _go(page: str):
    st.session_state[state.PAGE] = page


def _open_history(item: dict):
    """최근 읽은 뉴스를 눌렀을 때: 같은 URL은 캐시에서 바로 다시 표시"""
    st.session_state[state.PAGE] = "news"
    if item["article_url"].startswith("pasted:"):
        st.toast("붙여넣은 기사는 본문을 다시 붙여넣어 주세요.")
        st.session_state[state.SHOW_PASTE] = True
    else:
        st.session_state["_open_url"] = item["article_url"]


def sidebar() -> str:
    page = st.session_state.setdefault(state.PAGE, "news")
    email = vocab.current_user_email()
    with st.sidebar, st.container(key="sidebar_root"):
        theme.logo(APP_NAME)

        with st.container(key="nav"):
            for key, label, icon in MENU:
                st.button(label, icon=icon, key=f"nav_{key}", on_click=_go, args=(key,),
                          type="primary" if page == key else "tertiary", use_container_width=True)

        history = vocab.load_history(email)
        theme.section_label("최근 읽은 뉴스")
        analysis = st.session_state.get(state.ANALYSIS)
        current = vocab.history_key(analysis["article"]) if analysis else None
        with st.container(key="history"):
            for i, item in enumerate(history):
                st.button(item["title"] or item["article_url"], key=f"hist_{i}", help=item["title"],
                          on_click=_open_history, args=(item,), use_container_width=True,
                          type="primary" if item["article_url"] == current and page == "news" else "tertiary")

        with st.container(key="login_box"):
            if not llm.is_available():
                st.caption("API 키가 없어 연습용 데이터로 동작 중이에요.")
            vocab.render_login_box()  # 2번
    return page


# ---- 페이지: 뉴스 읽기 --------------------------------------------------------

def _style_index() -> int:
    return list(STYLES).index(DEFAULT_STYLE)


def _toggle_paste():
    st.session_state[state.SHOW_PASTE] = not st.session_state.get(state.SHOW_PASTE, False)


def _url_entered():
    st.session_state["_submit_url"] = True  # Enter를 누르면 읽기


def page_news():
    analysis = st.session_state.get(state.ANALYSIS)
    if not analysis:
        st.html('<div class="dd-spacer"></div>')  # 첫 화면은 가운데쯤
    theme.page_title("어떤 기사가 어려웠나요?")

    # 둥근 네모 입력창: [URL 입력칸 | 말투 ▾ | ↑]  (st.chat_input에는 선택 상자를 못 넣어서 columns로)
    with st.container(key="input_box"):
        c_url, c_style, c_go = st.columns([6, 1.6, 0.55], vertical_alignment="center")
        url = c_url.text_input("기사 URL", placeholder="경제 기사 URL을 붙여넣으세요",
                               label_visibility="collapsed", key="url_input", on_change=_url_entered)
        style_name = c_style.selectbox("말투", list(STYLES), index=_style_index(),
                                       label_visibility="collapsed", key=state.STYLE)
        clicked = c_go.button(":material/arrow_upward:", type="primary", help="읽기", key="read_btn")

    st.button("URL이 안 되면 **본문 붙여넣기**", type="tertiary", key="paste_toggle", on_click=_toggle_paste)
    if st.session_state.get(state.SHOW_PASTE):
        pasted = st.text_area("기사 본문", height=150, placeholder="기사 본문을 붙여넣으세요")
        if st.button("붙여넣은 본문으로 읽기") and pasted.strip():
            run_analysis("text", pasted)

    submit = clicked or st.session_state.pop("_submit_url", False)
    open_url = st.session_state.pop("_open_url", None)
    if submit and url.strip():
        run_analysis("url", url.strip())
    elif open_url:
        run_analysis("url", open_url)

    analysis = st.session_state.get(state.ANALYSIS)
    if analysis:
        show_result(analysis, style_name)


def show_result(analysis: AnalysisResult, style_name: str):
    try:
        with st.spinner(f"'{style_name}' 말투로 바꾸는 중..."):
            result = styled_result(analysis, style_name, _prompt_version())
    except llm.LLMError as e:
        st.error(f"말투 변환에 실패했어요. ({e})")
        return
    except Exception as e:  # 예상 못한 오류에도 화면이 멈추지 않게
        st.error(f"말투를 바꾸다가 문제가 생겼어요. ({type(e).__name__}: {e})")
        return

    article = analysis["article"]
    if article["title"]:
        st.subheader(article["title"])

    st.markdown("#### 📌 3줄 요약")
    with st.container(border=True):
        for line in result["summary_lines"]:
            st.markdown(f"- {line}")

    st.markdown("#### 📖 어려운 용어")
    originals = analysis["terms"]  # 말투 변환 결과는 원본과 같은 순서 (style._align_terms)
    for i, t in enumerate(result["terms"]):
        with st.expander(f"**{t['term']}**", expanded=True):
            st.write(t["explanation"])
            if t["example"]:
                st.caption(f"예시: {t['example']}")
            # 버튼 이름은 순번으로: 같은 용어가 두 번 나와도 화면이 멈추지 않게
            if st.button("단어장에 저장", key=f"save_{i}"):
                save_to_vocab(originals[i] if i < len(originals) else None, article)


def save_to_vocab(term, article: Article):
    if term is None:
        st.error("저장할 용어 정보를 찾지 못했어요.")
        return
    email = vocab.current_user_email()
    if not email:
        vocab.request_login(term, article)  # 2번: 로그인 안내 창 (로그인하고 바로 저장)
        return
    try:
        # 단어장에는 정확한 원본 설명을 저장
        vocab.save_term(email, term, article["url"], article["title"])
        st.toast(f"'{term['term']}' 저장 완료!")
    except Exception as e:
        st.error(f"단어장 저장에 실패했어요. ({e})")


# ---- 페이지: 단어장 (화면 본문은 features/vocab.py, 2번) ------------------------

def page_vocab():
    st.header("내 단어장")
    email = vocab.require_login()
    if email:
        vocab.render_vocab_page(email)


# ---- 페이지: 퀴즈 (화면 본문은 features/quiz.py, 4번) ---------------------------

def page_quiz():
    st.header("금융 용어 퀴즈")
    email = vocab.require_login()
    if email:
        quiz.render_quiz_page(email)


# ---- 실행 --------------------------------------------------------------------

PAGES = {"news": page_news, "vocab": page_vocab, "quiz": page_quiz}
PAGES[sidebar()]()
