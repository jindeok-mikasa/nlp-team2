"""비밀값(.streamlit/secrets.toml)을 안전하게 읽는 도우미.

secrets.toml이 없어도 앱이 죽지 않게 해서,
키가 없는 팀원도 '연습용 가짜 데이터'로 화면을 띄워 볼 수 있습니다.
"""

import streamlit as st


def get_secret(key: str, default=None):
    try:
        return st.secrets.get(key, default)
    except Exception:  # secrets.toml 파일 자체가 없을 때
        return default


def has_secret(key: str) -> bool:
    return bool(get_secret(key))
