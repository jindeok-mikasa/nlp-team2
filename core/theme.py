"""돈독 공통 디자인 (조장) — 화면명세서의 '틀'(D-21)

색·글꼴 기본값은 .streamlit/config.toml에 있고, 여기서는 Streamlit 기본 모양을
화면명세서처럼 다듬는 CSS만 넣습니다. app.py 맨 위에서 apply_theme()을 한 번 부릅니다.

각자 기능 화면 안(결과 카드, 단어장, 퀴즈)은 자유롭게 만들어도 되지만,
왼쪽 바·첫 화면 입력창·색·글꼴은 이 파일과 config.toml을 기준으로 유지합니다.
바꾸고 싶으면 조장과 먼저 상의하세요.

CSS가 겨냥하는 이름(st-key-…)은 app.py에서 만든 컨테이너의 key입니다.
  sidebar_root, nav, history, login_box, input_box, paste_toggle
"""

from html import escape

import streamlit as st

# 화면명세서 색 (CSS 밖에서 쓸 때)
GREEN = "#1F6B47"
GREEN_LIGHT = "#E6EFE9"
GREEN_DARK = "#14492F"
TEXT = "#1D1F1C"
TEXT_BODY = "#2B2F29"
TEXT_SUB = "#5A5F57"
BORDER = "#E3E5DF"

_CSS = """
<style>
/* ---- 왼쪽 바 ------------------------------------------------------------ */
section[data-testid="stSidebar"] { border-right: 1px solid #E3E5DF; }
section[data-testid="stSidebar"][data-collapsed="false"] {
  width: 240px !important; min-width: 240px !important; max-width: 240px !important;
}
.st-key-sidebar_root { min-height: calc(100vh - 7rem); gap: 4px; }
.dd-logo { font-size: 22px; font-weight: 700; color: #1D1F1C; padding: 0 8px 14px; line-height: 1.2; }
.dd-label { font-size: 12px; color: #5A5F57; padding: 18px 10px 6px; }

/* 메뉴 버튼: 아이콘 + 글자, 왼쪽 정렬. 선택 = 연한 초록 배경 + 진한 초록 굵은 글자 */
.st-key-nav { gap: 4px; }
.st-key-nav button, .st-key-history button {
  width: 100%; justify-content: flex-start; border: 0; border-radius: 10px;
  padding: 10px; min-height: 0; box-shadow: none;
}
.st-key-nav button > div, .st-key-history button > div { justify-content: flex-start; gap: 10px; }
.st-key-nav button p { font-size: 14px; }
.st-key-nav button [data-testid="stIconMaterial"] { font-size: 20px; }
.st-key-nav button[data-testid="stBaseButton-primary"] { background: #E6EFE9; color: #14492F; }
.st-key-nav button[data-testid="stBaseButton-primary"] p { font-weight: 700; }
.st-key-nav button[data-testid="stBaseButton-tertiary"] { color: #2B2F29; }
.st-key-nav button:hover { background: #EEF0EB; color: #14492F; }

/* 최근 읽은 뉴스: 긴 제목은 …, 지금 보는 기사 = 회색 배경 + 굵게 */
.st-key-history { gap: 0; }
.st-key-history button { padding: 8px 10px; }
.st-key-history button div { min-width: 0; width: 100%; }
.st-key-history button p {
  font-size: 13px; text-align: left; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.st-key-history button[data-testid="stBaseButton-tertiary"] { color: #2B2F29; }
.st-key-history button[data-testid="stBaseButton-primary"] { background: #EEF0EB; color: #1D1F1C; }
.st-key-history button[data-testid="stBaseButton-primary"] p { font-weight: 500; }
.st-key-history button:hover { background: #EEF0EB; color: #1D1F1C; }

/* 로그인 영역: 맨 아래 + 위쪽 구분선 */
[data-testid="stLayoutWrapper"]:has(> .st-key-login_box) { margin-top: auto; }
.st-key-login_box { border-top: 1px solid #E3E5DF; padding: 14px 6px 0; gap: 8px; }
.st-key-login_box [data-testid="stCaptionContainer"] p { font-size: 12px; color: #5A5F57; }
.st-key-login_box button { width: 100%; min-height: 44px; background: #FFFFFF; border: 1px solid #C9CCC4; }
.st-key-login_box .st-key-logout_btn button { min-height: 36px; padding: 0 8px; }
.st-key-login_box .st-key-logout_btn button p { font-size: 12px; }
.st-key-login_box [data-testid="stHorizontalBlock"] { gap: 8px; flex-wrap: nowrap; }
.dd-avatar {
  width: 32px; height: 32px; flex: 0 0 32px; border-radius: 16px; background: #1F6B47; color: #FFFFFF;
  font-size: 13px; font-weight: 700; display: flex; align-items: center; justify-content: center;
}
.dd-user { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #2B2F29; min-width: 0; }
.dd-user span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* ---- 가운데 영역 (너비 720px) ------------------------------------------- */
.block-container { max-width: 784px; }
.dd-title { margin: 0 0 18px; text-align: center; font-size: 30px; font-weight: 500; letter-spacing: -0.01em; color: #1D1F1C; }
.dd-spacer { height: 16vh; }

/* 둥근 네모 입력창: [URL 입력칸 | 말투 ▾ | ↑] */
.st-key-input_box {
  border: 1px solid #D5D8D0; border-radius: 12px; background: #FFFFFF;
  box-shadow: 0 4px 16px rgba(29,31,28,0.08); padding: 10px 10px 10px 18px;
}
.st-key-input_box [data-testid="stHorizontalBlock"] { align-items: center; gap: 8px; }
.st-key-input_box [data-testid="stTextInputRootElement"] {
  border: 0 !important; background: transparent !important; box-shadow: none !important;
}
.st-key-input_box [data-testid="stTextInputRootElement"] input { font-size: 15px; padding-left: 0; }
.st-key-input_box .react-aria-ComboBox > div {
  min-height: 44px; background: #F7F8F5; border: 1px solid #E3E5DF; border-radius: 8px;
}
.st-key-input_box .react-aria-ComboBox input { font-size: 14px; font-weight: 500; }
.st-key-input_box button[data-testid="stBaseButton-primary"] {
  width: 44px; height: 44px; min-height: 44px; padding: 0; border-radius: 8px;
}

/* 입력창 아래 오른쪽 "URL이 안 되면 본문 붙여넣기" */
.st-key-paste_toggle { align-self: flex-end; margin-top: -6px; }
.st-key-paste_toggle button { padding: 0 4px; min-height: 0; }
.st-key-paste_toggle button p { font-size: 12px; color: #5A5F57; }
.st-key-paste_toggle button strong { color: #1F6B47; font-weight: 400; text-decoration: underline; }
</style>
"""


def apply_theme() -> None:
    """app.py에서 st.set_page_config 바로 다음에 한 번 호출"""
    st.html(_CSS)


def logo(name: str) -> None:
    st.html(f'<div class="dd-logo">{escape(name)}</div>')


def section_label(text: str) -> None:
    st.html(f'<div class="dd-label">{escape(text)}</div>')


def page_title(text: str) -> None:
    st.html(f'<h1 class="dd-title">{escape(text)}</h1>')


def user_badge(email: str) -> None:
    """로그인 후 왼쪽 아래: 이니셜 동그라미 + 이메일"""
    initial = escape((email[:1] or "?").upper())
    st.html(f'<div class="dd-user"><span class="dd-avatar">{initial}</span><span>{escape(email)}</span></div>')
