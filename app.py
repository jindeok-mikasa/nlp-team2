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
from html import escape
from pathlib import Path
from urllib.parse import urlparse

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


def _input_box(placeholder: str):
    """둥근 네모 입력창: [URL 입력칸 | 말투 ▾ | ↑]  (st.chat_input에는 선택 상자를 못 넣어서 columns로)
    첫 화면(가운데)과 결과 화면(맨 아래)에서 같은 key로 그려서 입력값·말투가 그대로 이어짐"""
    if st.session_state.pop("_clear_url", False):
        st.session_state["url_input"] = ""  # 새 기사를 읽고 나면 입력칸 비우기 (채팅처럼)
    if st.session_state.get(state.STYLE, DEFAULT_STYLE) != DEFAULT_STYLE:
        st.html(_STYLE_PICKED_CSS)  # 기본값이 아닌 말투를 고르면 말투 버튼을 초록으로
    with st.container(key="input_box"):
        c_url, c_style, c_go = st.columns([6, 1.6, 0.55], vertical_alignment="center")
        url = c_url.text_input("기사 URL", placeholder=placeholder,
                               label_visibility="collapsed", key="url_input", on_change=_url_entered)
        c_style.selectbox("말투", list(STYLES), index=_style_index(),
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
        st.session_state["_clear_url"] = True
        run_analysis("url", url.strip())
    elif open_url:
        run_analysis("url", open_url)


def page_news():
    analysis = st.session_state.get(state.ANALYSIS)
    if not analysis:
        # 01 첫 화면: 가운데 제목 + 입력창
        st.html('<div class="dd-spacer"></div>')
        theme.page_title("어떤 기사가 어려웠나요?")
        _input_box("경제 기사 URL을 붙여넣으세요")
    else:
        # 02 결과 화면: 결과 위, 입력창은 채팅처럼 맨 아래 (말투만 바꾸면 이 기사를 새 말투로)
        show_result(analysis, st.session_state.get(state.STYLE, DEFAULT_STYLE))
        st.html('<div style="height: 8px"></div>')
        _input_box("다른 기사 URL을 붙여넣으세요")


# ---- 결과 화면 (02) ----------------------------------------------------------
# 화면 안쪽은 3번 자유 영역 (D-21). 색은 core/theme.py의 화면명세서 색을 그대로 씀.

_RESULT_CSS = """
<style>
.dd-article-title { margin: 0; font-size: 22px; font-weight: 700; color: #1D1F1C; line-height: 1.4; }
.dd-source { margin-top: 4px; font-size: 12px; color: #5A5F57; }
.dd-source a { color: #1F6B47; }
.dd-section { margin: 10px 0 2px; font-size: 15px; font-weight: 700; color: #1D1F1C; }
.dd-section span { font-weight: 400; color: #5A5F57; font-size: 13px; }
.dd-summary { border: 1px solid #E3E5DF; border-radius: 12px; background: #FAFBF9; padding: 12px 18px 12px 34px;
              margin: 0; font-size: 14px; line-height: 1.75; color: #2B2F29; }
[class*="st-key-term_card_"] { border: 1px solid #E3E5DF; border-radius: 12px; padding: 14px 16px; gap: 6px; background: #FFFFFF; }
.dd-term { font-size: 16px; font-weight: 700; color: #1D1F1C; }
.dd-term-exp { font-size: 14px; line-height: 1.6; color: #2B2F29; }
.dd-term-ex { font-size: 12px; line-height: 1.5; color: #5A5F57; }
[class*="st-key-save_"] button, [class*="st-key-saved_"] button {
  min-height: 40px; padding: 0 12px; border: 1px solid #1F6B47; border-radius: 8px; background: #FFFFFF; color: #1F6B47;
}
[class*="st-key-save_"] button p, [class*="st-key-saved_"] button p { font-size: 13px; font-weight: 700; }
[class*="st-key-save_"] button:hover { background: #F0F4F1; color: #14492F; border-color: #14492F; }
[class*="st-key-saved_"] button, [class*="st-key-saved_"] button:disabled, [class*="st-key-saved_"] button:disabled * {
  background: #F0F4F1 !important; color: #1F6B47 !important; border-color: #1F6B47 !important; opacity: 1 !important;
}
</style>
"""

_STYLE_PICKED_CSS = """
<style>
.st-key-input_box .react-aria-ComboBox > div { border-color: #1F6B47 !important; background: #F0F4F1 !important; }
.st-key-input_box .react-aria-ComboBox input { color: #14492F; font-weight: 700; }
</style>
"""


def _saved_terms(email: str | None) -> set[str]:
    """이미 단어장에 있는 용어 이름 ("✓ 저장됨" 표시용). 불러오기에 실패해도 화면은 그대로"""
    if not email:
        return set()
    try:
        return {item["term"] for item in vocab.load_terms(email)}
    except Exception:
        return set()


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

    st.html(_RESULT_CSS)
    flash = st.session_state.pop("_save_flash", None)
    if flash:
        st.toast(flash, icon=":material/check_circle:")

    # 1. 기사 제목 + 원문 링크 (붙여넣은 본문이면 둘 다 없음)
    article = analysis["article"]
    if article["title"]:
        st.html(f'<h2 class="dd-article-title">{escape(article["title"])}</h2>')
    if article["url"]:
        site = urlparse(article["url"]).netloc.removeprefix("www.")
        st.html(f'<div class="dd-source">{escape(site)} · '
                f'<a href="{escape(article["url"], quote=True)}" target="_blank" rel="noopener">원문 보기 ↗</a></div>')

    # 2. 3줄 요약 카드
    st.html('<div class="dd-section">3줄 요약</div>')
    items = "".join(f"<li>{escape(line)}</li>" for line in result["summary_lines"])
    st.html(f'<ul class="dd-summary">{items}</ul>')

    # 3. 어려운 용어 2열 카드
    originals = analysis["terms"]  # 말투 변환 결과는 원본과 같은 순서 (style._align_terms)
    if not result["terms"]:
        return
    st.html(f'<div class="dd-section">어려운 용어 <span>{len(result["terms"])}개</span></div>')
    saved = _saved_terms(vocab.current_user_email())
    cols = st.columns(2, gap="small")
    for i, t in enumerate(result["terms"]):
        with cols[i % 2], st.container(key=f"term_card_{i}"):
            st.html(f'<div class="dd-term">{escape(t["term"])}</div>'
                    f'<div class="dd-term-exp">{escape(t["explanation"])}</div>'
                    + (f'<div class="dd-term-ex">예시: {escape(t["example"])}</div>' if t["example"] else ""))
            # 버튼 이름은 순번으로: 같은 용어가 두 번 나와도 화면이 멈추지 않게
            if t["term"] in saved:
                st.button("저장됨", icon=":material/check:", key=f"saved_{i}", disabled=True)
            elif st.button("단어장에 저장", icon=":material/menu_book:", key=f"save_{i}"):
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
        st.session_state["_save_flash"] = f"'{term['term']}' 저장 완료! 내 단어장에서 볼 수 있어요."
        st.rerun()  # 버튼을 "저장됨"으로 바꿔서 다시 그리기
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

# 말투 선택 상자는 뉴스 읽기 화면에만 있어서, 다른 메뉴에 다녀오면 Streamlit이 값을 지움
# → 매번 다시 넣어 두면 고른 말투가 유지됨 (Streamlit 공식 우회 방법)
if state.STYLE in st.session_state:
    st.session_state[state.STYLE] = st.session_state[state.STYLE]

PAGES = {"news": page_news, "vocab": page_vocab, "quiz": page_quiz}
PAGES[sidebar()]()
