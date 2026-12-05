"""
② 단어장 + 로그인 + 최근 읽은 뉴스 — 담당: 2번

할 일
1. Supabase 연결 (sql/vocab.sql, sql/read_history.sql로 테이블 만들기)
2. save_term / load_terms / delete_term 완성
3. 로그인은 로컬 시연용으로 이미 동작 (D-24: 배포 안 함 → 구글 로그인 없음)
4. (없음 — 구글로 갔다 오는 과정이 없어서 화면 기억이 지워지는 문제도 없음)
5. 로그인 안내 창(request_login), 단어장 화면(render_vocab_page) 다듬기 (화면 안쪽은 자유, 화면명세서 03·04는 참고 예시)
   단, 왼쪽 아래 로그인 영역(render_login_box)은 틀이라 모양 유지 (D-21)
6. 최근 읽은 뉴스(F-09): save_history / load_history Supabase 연결, 로그인 직후 한꺼번에 저장

화면 함수(render_*, request_login, require_login)도 이 파일에 있습니다.
app.py(3번)는 이 함수들을 불러서 배치만 합니다. → docs/의사결정기록.md D-18

[로그인]을 누르면 secrets.toml의 DEV_USER_EMAIL(없으면 test@test.com)로 로그인합니다.
Supabase 설정 전에는 화면을 켜 둔 동안만 단어장·읽은 목록이 유지됩니다(연습 모드).
"""

import hashlib
from html import escape
from datetime import datetime, timezone

import streamlit as st

from core import state, theme
from core.schemas import Article, HistoryItem, Term, VocabItem
from core.secrets import get_secret, has_secret

# ---- 로그인 (로컬 시연용, D-24) --------------------------------------------
# 이 프로젝트는 배포하지 않고 각자 컴퓨터(localhost)에서 실행·시연합니다.
# 그래서 구글 로그인 없이, [로그인]을 누르면 secrets.toml의 DEV_USER_EMAIL로 로그인한 것처럼 동작합니다.
# 로그인 상태는 화면을 켜 둔 동안만 유지 (새로고침하면 다시 로그인). 단어장은 이메일별로 Supabase에 저장.

DEFAULT_DEMO_EMAIL = "test@test.com"


def demo_email() -> str:
    """[로그인]을 누르면 쓸 이메일. secrets.toml의 DEV_USER_EMAIL (없으면 test@test.com)"""
    return get_secret("DEV_USER_EMAIL") or DEFAULT_DEMO_EMAIL


def current_user_email() -> str | None:
    """로그인한 사용자 이메일. 로그인 안 했으면 None."""
    return st.session_state.get(state.USER)


def start_login() -> str:
    """로그인 처리. 로그인 전에 읽은 뉴스 목록도 이때 한꺼번에 저장 (D-09)"""
    email = demo_email()
    st.session_state[state.USER] = email
    save_history(email, _session_history())
    return email


def logout() -> None:
    st.session_state.pop(state.USER, None)


# ---- 로그인 화면 조각 (app.py가 불러서 배치) ----------------------------------


def render_login_box() -> None:
    """왼쪽 바 맨 아래 로그인 영역 (화면명세서 공통 레이아웃, 틀이라 모양 유지)
    로그인 전: 안내 문구 + [로그인] / 로그인 후: 이니셜 동그라미 + 이메일 + [로그아웃]"""
    _show_flash()
    email = current_user_email()
    if email:
        c_user, c_out = st.columns([1.6, 1], vertical_alignment="center", gap="small")
        with c_user:
            theme.user_badge(email)
        c_out.button("로그아웃", key="logout_btn", on_click=logout)
    else:
        st.caption("로그인하면 단어장과 퀴즈를 쓸 수 있어요.")
        st.button("로그인", key="login_btn", on_click=start_login, use_container_width=True)


def require_login() -> str | None:
    """단어장·퀴즈 페이지 맨 위에서 호출. 로그인 안 했으면 안내를 보여 주고 None을 돌려줌."""
    email = current_user_email()
    if not email:
        st.info("로그인하면 사용할 수 있어요.")
        st.button("로그인", key="login_main", on_click=start_login)
    return email


@st.dialog("단어장에 저장")
def request_login(term: Term, article: Article) -> None:
    """로그인 전에 [단어장에 저장]을 눌렀을 때 뜨는 안내 창 (화면명세서 03)"""
    count = len(_session_history())
    st.markdown(f"### :material/menu_book: '{term['term']}'를 단어장에 저장할까요?")
    st.write(term["easy_explanation"])
    msg = "단어장은 로그인 후 사용할 수 있어요."
    if count:
        msg += f" 지금까지 읽은 뉴스 {count}개도 함께 저장돼요."
    st.caption(msg)

    if st.button("로그인하고 저장", type="primary", use_container_width=True):
        email = start_login()
        try:
            save_term(email, term, article["url"], article["title"])
            _flash(f"'{term['term']}' 저장 완료! 내 단어장에서 볼 수 있어요.", ":material/check_circle:")
        except Exception as e:
            _flash(f"로그인은 됐지만 단어장 저장에 실패했어요. ({e})", ":material/error:")
        st.rerun()  # 창 닫기 (같은 결과 화면 그대로)
    if st.button("나중에 할게요", type="tertiary", use_container_width=True):
        st.rerun()


# 창을 닫으면(st.rerun) 그 전에 띄운 알림이 사라질 수 있어서, 다음 실행 때 띄움
_FLASH_KEY = "_vocab_flash"


def _flash(msg: str, icon: str) -> None:
    st.session_state[_FLASH_KEY] = (msg, icon)


def _show_flash() -> None:
    flash = st.session_state.pop(_FLASH_KEY, None)
    if flash:
        st.toast(flash[0], icon=flash[1])


# ---- 단어장 (Supabase) ----------------------------------------------------

TABLE = "vocab"


def _supabase_ready() -> bool:
    return has_secret("SUPABASE_URL") and has_secret("SUPABASE_KEY")


@st.cache_resource
def _client():
    from supabase import create_client  # pip install supabase

    return create_client(get_secret("SUPABASE_URL"), get_secret("SUPABASE_KEY"))


def save_term(user_email: str, term: Term, article_url: str = "", article_title: str = "") -> None:
    item: VocabItem = {
        "user_email": user_email,
        "term": term["term"],
        "definition": term["definition"],
        "easy_explanation": term["easy_explanation"],
        "example": term["example"],
        "article_url": article_url,
        "article_title": article_title,
    }
    if not _supabase_ready():
        _memory_book(user_email)[item["term"]] = item
        return
    _client().table(TABLE).upsert(item, on_conflict="user_email,term").execute()


def load_terms(user_email: str) -> list[VocabItem]:
    if not _supabase_ready():
        return list(_memory_book(user_email).values())
    res = (
        _client().table(TABLE)
        .select("user_email,term,definition,easy_explanation,example,article_url,article_title")
        .eq("user_email", user_email)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data


def delete_term(user_email: str, term: str) -> None:
    if not _supabase_ready():
        _memory_book(user_email).pop(term, None)
        return
    _client().table(TABLE).delete().eq("user_email", user_email).eq("term", term).execute()


def _memory_book(user_email: str) -> dict:
    """Supabase 설정 전 연습용: 화면을 켜 둔 동안만 유지"""
    books = st.session_state.setdefault(state.MEMORY_VOCAB, {})
    return books.setdefault(user_email, {})


def render_vocab_page(user_email: str) -> None:
    """내 단어장 화면 본문 (화면명세서 04). 제목과 로그인 확인은 app.py가 먼저 합니다."""
    _show_flash()
    try:
        items = load_terms(user_email)
    except Exception as e:
        st.error(f"단어장을 불러오지 못했어요. ({e})")
        return

    if not items:
        st.caption("아직 저장한 단어가 없어요. 뉴스를 읽고 모르는 용어를 저장해 보세요.")
        st.button("뉴스 읽으러 가기", icon=":material/article:", type="primary",
                  on_click=_go_page, args=("news",), key="vocab_go_news")
        return

    # 위쪽 줄: 개수 + 검색 + 퀴즈 바로가기
    c_count, c_search, c_quiz = st.columns([1.2, 2, 1], vertical_alignment="center")
    c_count.markdown(f"저장한 단어 **{len(items)}개**")
    keyword = c_search.text_input("검색", placeholder="용어 검색", key="vocab_search",
                                  label_visibility="collapsed").strip()
    c_quiz.button("퀴즈 풀기", icon=":material/quiz:", on_click=_go_page, args=("quiz",),
                  key="vocab_go_quiz", use_container_width=True)

    if keyword:
        k = keyword.replace(" ", "").lower()
        items = [i for i in items
                 if k in (i["term"] + i["easy_explanation"]).replace(" ", "").lower()]
        if not items:
            st.caption(f"'{keyword}'(이)가 들어간 단어가 없어요.")
            return

    # 2열 카드, 최근 저장 순
    cols = st.columns(2, gap="medium")
    for idx, item in enumerate(items):
        with cols[idx % 2]:
            _vocab_card(user_email, item, idx)


def _vocab_card(user_email: str, item: VocabItem, idx: int) -> None:
    with st.container(border=True):
        c_term, c_del = st.columns([5, 1], vertical_alignment="center")
        c_term.markdown(f"**{item['term']}**")
        c_del.button("", icon=":material/delete:", type="tertiary", help="삭제",
                     key=f"del_{idx}_{item['term']}", on_click=_delete, args=(user_email, item["term"]))
        st.write(item["easy_explanation"])
        if item.get("definition"):
            st.caption(f"정의: {item['definition']}")
        if item.get("example"):
            st.caption(f"예시: {item['example']}")
        # 출처: URL로 읽은 기사만 (붙여넣은 본문이면 생략)
        if item.get("article_url") and item.get("article_title"):
            st.markdown(f"<small>출처: <a href='{escape(item['article_url'], quote=True)}' target='_blank'>"
                        f"{escape(item['article_title'])} ↗</a></small>", unsafe_allow_html=True)


def _delete(user_email: str, term: str) -> None:
    try:
        delete_term(user_email, term)
        _flash(f"'{term}'를 단어장에서 지웠어요.", ":material/delete:")
    except Exception as e:
        _flash(f"삭제하지 못했어요. ({e})", ":material/error:")


def _go_page(page: str) -> None:
    st.session_state[state.PAGE] = page


# ---- 최근 읽은 뉴스 (F-09) --------------------------------------------------
# 역할 나누기 (docs/기능명세서.md F-09)
#   2번: 아래 함수들 (session_state 보관, Supabase 저장·조회, 로그인 직후 한꺼번에 저장)
#   3번: 기사를 읽을 때 record_read() 호출, 왼쪽 바에 load_history() 결과 표시

HISTORY_TABLE = "read_history"
HISTORY_LIMIT = 20


def history_key(article: Article) -> str:
    """read_history.article_url에 넣을 값. 붙여넣은 본문은 "pasted:<본문 해시 앞 16자리>" """
    if article["url"]:
        return article["url"]
    return "pasted:" + hashlib.sha256(article["text"].encode("utf-8")).hexdigest()[:16]


def history_title(article: Article) -> str:
    """왼쪽 바에 보여줄 제목. 제목이 없으면(붙여넣은 본문) 본문 앞 30자"""
    if article["title"]:
        return article["title"]
    text = " ".join(article["text"].split())
    return text[:30] + ("…" if len(text) > 30 else "")


def record_read(user_email: str | None, article: Article) -> None:
    """기사를 하나 읽을 때마다 호출 (3번이 분석 성공 직후 호출)"""
    item: HistoryItem = {
        "user_email": user_email or "",
        "article_url": history_key(article),
        "title": history_title(article),
        "read_at": datetime.now(timezone.utc).isoformat(),
    }
    # 화면을 켜 둔 동안 보관 (로그인 전 목록 = 로그인 순간 한꺼번에 저장할 목록). 같은 기사는 맨 위로 이동
    items = [h for h in _session_history() if h["article_url"] != item["article_url"]]
    st.session_state[state.HISTORY] = [item] + items
    if user_email and _supabase_ready():
        save_history(user_email, [item])


def save_history(user_email: str, items: list[HistoryItem]) -> None:
    """read_history에 upsert. 로그인 직후에는 _session_history() 전체를 넘겨서 한꺼번에 저장.
    같은 기사(user_email, article_url)는 read_at만 갱신."""
    if not user_email or not items or not _supabase_ready():
        return
    rows = [
        {
            "user_email": user_email,  # 로그인 전 기록은 ""라서 지금 이메일로 채움
            "article_url": h["article_url"],
            "title": h["title"],
            "read_at": h["read_at"],
        }
        for h in items
    ]
    try:
        _client().table(HISTORY_TABLE).upsert(rows, on_conflict="user_email,article_url").execute()
    except Exception as e:
        # 기록 저장 실패로 화면이 멈추면 안 됨 → session_state 목록은 그대로 남음
        st.toast(f"읽은 뉴스 기록을 저장하지 못했어요. ({e})")


def load_history(user_email: str | None) -> list[HistoryItem]:
    """왼쪽 바 목록. 최근 읽은 순 최대 20개.
    로그인 + Supabase 설정 시 DB에서, 아니면(또는 오류 시) 화면을 켜 둔 동안의 목록."""
    if not user_email or not _supabase_ready():
        return _session_history()[:HISTORY_LIMIT]
    try:
        res = (
            _client().table(HISTORY_TABLE)
            .select("user_email,article_url,title,read_at")
            .eq("user_email", user_email)
            .order("read_at", desc=True)
            .limit(HISTORY_LIMIT)
            .execute()
        )
        return res.data
    except Exception:
        return _session_history()[:HISTORY_LIMIT]


def _session_history() -> list[HistoryItem]:
    return st.session_state.setdefault(state.HISTORY, [])
