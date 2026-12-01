# API명세서

우리 서비스는 따로 REST API 서버를 만들지 않아요. Streamlit 앱(`app.py`)이 각 기능 모듈의 **Python 함수**를 직접 부르고, 기능 모듈이 외부 API(Gemini, Supabase, 구글 로그인)를 부릅니다.
그래서 이 문서는 **① 팀 내부 함수 인터페이스**와 **② 외부 API 사용 규칙**을 정리합니다.

```
app.py (화면)
 ├─ features/summary.py ─┐
 ├─ features/terms.py   ─┼─ core/llm.py ── Gemini API
 ├─ features/style.py   ─┤
 ├─ features/quiz.py    ─┘
 └─ features/vocab.py ───── Supabase / st.login (구글)
```

데이터 형식(`Article`, `Term` 등)은 전부 `core/schemas.py`에, `st.session_state` 키 이름은 `core/state.py`에 정의돼 있어요.

**화면 함수 규칙 (D-18):** 각 기능의 화면 조각은 그 기능 파일에 `render_*` 함수로 만들고, `app.py`(3번)는 메뉴 이동과 배치만 합니다. 아래 표에서 "화면"이라고 적힌 함수가 그것이에요. 함수 이름과 입력은 지키고, 함수 **안의 화면 모양은 담당자 자유**입니다. 왼쪽 바·첫 화면·색·글꼴(틀)은 유지 (D-21).

### core/theme.py · 조장 (공통 디자인)
| 함수 | 설명 |
|---|---|
| `apply_theme()` | 공통 CSS 적용. `app.py`에서 `set_page_config` 다음 한 번 |
| `logo(name)`, `section_label(text)`, `page_title(text)` | 왼쪽 바 로고, 왼쪽 바 작은 제목, 첫 화면 큰 제목 |
| `user_badge(email)` | 로그인 후 이니셜 동그라미 + 이메일 |
| `GREEN`, `GREEN_LIGHT`, `GREEN_DARK`, `TEXT`, `TEXT_BODY`, `TEXT_SUB`, `BORDER` | 화면명세서 색 (새 요소를 만들 때 사용) |

## ① 내부 함수 인터페이스

### features/summary.py · 1번
| 함수 | 입력 | 출력 | 예외 |
|---|---|---|---|
| `fetch_article(url: str)` | 기사 URL | `Article` | `ArticleFetchError` |
| `article_from_text(text: str)` | 붙여넣은 본문 | `Article` | |
| `clean_text(text: str)` | 원문 텍스트 | 전처리된 텍스트 | |
| `summarize(article: Article)` | `Article` | `Summary` (lines 3개) | `LLMError` |

### features/terms.py · 2번
| 함수 | 입력 | 출력 | 예외 |
|---|---|---|---|
| `extract_terms(article: Article)` | `Article` | `list[Term]` (최대 5개, 원본) | `LLMError` |

### features/style.py · 3번
| 함수 | 입력 | 출력 | 예외 |
|---|---|---|---|
| `convert_style(summary, terms, style)` | `Summary`, `list[Term]`, `"초급자"\|"초초급자"\|"고양이"` | `StyledResult` | `LLMError` |

### features/vocab.py · 2번
| 함수 | 입력 | 출력 | 비고 |
|---|---|---|---|
| `current_user_email()` | | `str \| None` | 로그인 안 했으면 None |
| `login_configured()` | | `bool` | secrets에 `[auth]`가 있는지 |
| `start_login()` / `logout()` | | | `st.login()` / `st.logout()` |
| `save_term(user_email, term, article_url="", article_title="")` | `Term` 원본 | | vocab upsert |
| `load_terms(user_email)` | | `list[VocabItem]` | 최근 저장 순 |
| `delete_term(user_email, term)` | 용어 이름 | | |
| `history_key(article)` | `Article` | `str` | URL, 붙여넣은 본문은 `pasted:<해시 16자리>` |
| `history_title(article)` | `Article` | `str` | 제목, 없으면 본문 앞 30자 |
| `record_read(user_email, article)` | 이메일 또는 None, `Article` | | 기사를 읽을 때마다 3번이 호출. session_state 목록 맨 위에 추가, 로그인 상태면 DB에도 저장 |
| `save_history(user_email, items)` | `list[HistoryItem]` | | read_history upsert. 로그인 직후 session_state 목록 전체를 넘김 *(Supabase 부분 2번 구현 예정)* |
| `load_history(user_email)` | 이메일 또는 None | `list[HistoryItem]` | 최근 읽은 순 20개 *(Supabase 부분 2번 구현 예정)* |
| `render_login_box()` | | | **화면** 왼쪽 바 맨 아래 로그인 영역 |
| `require_login()` | | `str \| None` | **화면** 로그인 안 했으면 안내 + 버튼, None 반환 |
| `request_login(term, article)` | `Term`, `Article` | | **화면** 로그인 전 [단어장에 저장] → 안내 창(화면명세서 03), 누르려던 용어를 `state.PENDING_TERM`에 보관 |
| `render_vocab_page(user_email)` | | | **화면** 내 단어장 본문(화면명세서 04) |

### features/quiz.py · 4번
| 함수 | 입력 | 출력 | 비고 |
|---|---|---|---|
| `make_quiz(items, size=5)` | `list[VocabItem]` | `list[QuizItem]` | answer가 options에 없는 문제는 제외 |
| `grade(item, user_answer)` | `QuizItem`, 선택한 답 | `bool` | |
| `render_quiz_page(user_email)` | | | **화면** 퀴즈 본문(화면명세서 05) |

### core/llm.py · 조장 (모두 사용)
| 함수 | 설명 |
|---|---|
| `generate_text(prompt, system=None, temperature=0.3)` | 일반 텍스트 답변 |
| `generate_json(prompt, system=None, temperature=0.2, keys=None)` | JSON 답변(dict/list). 프롬프트에 원하는 JSON 모양을 꼭 적기. `keys=["lines"]`처럼 필수 키를 주면 없을 때 `LLMError` |
| `is_available()` | API 키가 있는지. False면 각 기능은 `[연습용]` 가짜 데이터 반환 |
| `model_name()` | `GEMINI_MODEL`이 없거나 비어 있으면 `core/config.py` 기본값 |
| `LLMError` | 호출 실패, 빈 답변, JSON 파싱 실패, 필수 키 누락 시 발생 |
| `LLMQuotaError` | 한도 초과(429). `LLMError`의 한 종류라 `except LLMError`로도 잡힘. 따로 안내하려면 먼저 잡기 |

| `embed(texts)` | 문장 목록 → 벡터 목록 (`gemini-embedding-001`, 24시간 캐시). 보통은 아래 `core/evaluate.py`를 쓰기 |

### core/evaluate.py · 조장 (검증용, D-23)
앱 화면에는 쓰지 않고, 프롬프트를 고치며 결과를 비교할 때 씁니다. API 키 필요.

| 함수 | 출력 | 설명 |
|---|---|---|
| `similarity(a, b)` | `float` 0~1 | 두 글의 뜻 유사도. 말투만 바꿈 ≈ 0.97, 무관한 문장 ≈ 0.74 |
| `missing_numbers(original, converted)` | `list[str]` | 원본 숫자 중 변환본에 없는 것. 빈 목록 = 숫자 그대로 |
| `check_preserved(original, converted)` | `{"similarity", "missing_numbers", "ok"}` | 위 두 개를 한 번에. ok = 숫자 안 빠짐 + 유사도 0.9 이상 |
| `similarity_matrix(texts)` | 표 | 여러 글끼리 유사도. 비슷한 용어(0.94 이상) 찾기, 오답 보기 고르기 |
| `extract_numbers(text)` | `list[str]` | 글 속 숫자 (쉼표 제거) |

⚠️ 임베딩 유사도는 숫자가 틀려도 높게 나옵니다(2.50% → 3.50%여도 0.95). 숫자는 반드시 `missing_numbers`로 따로 확인

### core/state.py · 조장 (모두 사용)
| 상수 | 값의 형식 | 쓰는 곳 |
|---|---|---|
| `ANALYSIS` | `AnalysisResult` | 3번 (2번이 로그인 후 복원) |
| `STYLE` | `Style` | 3번 |
| `HISTORY` | `list[HistoryItem]` | 2번 (3번이 표시) |
| `PENDING_TERM` | `{"term": Term, "article": Article}` | 2번 |
| `MEMORY_VOCAB` | `{email: {term: VocabItem}}` | 2번 (Supabase 설정 전) |
| `QUIZ`, `QUIZ_ID`, `QUIZ_GRADED` | `list[QuizItem]`, `int`, `bool` | 4번 |

## ② 외부 API

### Gemini API
- 라이브러리: `google-genai`
- 모델: `secrets.toml`의 `GEMINI_MODEL` (없으면 `core/config.py`의 기본값). Google AI Studio에 표시된 이름 사용
- 규칙: **반드시 `core/llm.py`를 통해서만 호출** (각자 다른 방식으로 부르면 합칠 때 꼬임)
- 키: 조장 키 하나를 팀원 개발용·배포 앱이 함께 사용 (D-20)
- 한도: 처음엔 무료 등급(4명이 같은 한도를 나눠 씀, 하루 한도는 한국 시간 오후 4~5시에 초기화). 한도 초과(`LLMQuotaError`)가 나면 조장에게 알림 → 조장이 결제(유료 등급)로 전환, 키는 그대로
- 오류 처리: 네트워크 오류, 잘못된 모델 이름 → `LLMError` → 화면에 "잠시 후 다시 시도" / 429(한도 초과) → `LLMQuotaError` → "사용량 한도를 넘었어요. 조장에게 알려 주세요" 같은 별도 문구

### Supabase
- 라이브러리: `supabase`
- 테이블: `vocab`, `read_history` (`docs/DB명세서.md`)
- 오류 시 앱이 멈추지 않게 `try/except`, 단어장 영역에만 오류 문구 표시

### 구글 로그인 (Streamlit 내장)
- `st.login()`, `st.logout()`, `st.user.is_logged_in`, `st.user.email`, `st.user.name`
- 필요 패키지: `Authlib`
- 설정: `.streamlit/secrets.toml`의 `[auth]` (redirect_uri, cookie_secret, client_id, client_secret, server_metadata_url)
- 구글 클라우드: 조장 개인 계정의 프로젝트 `dondok-516404` → Google 인증 플랫폼, 웹 클라이언트 `dondok-streamlit`, 외부·테스트 모드 (12/1 생성, localhost 로그인 확인)
- 리디렉션 주소: 개발 `http://localhost:8501/oauth2callback`(등록됨), 배포 `https://<앱주소>.streamlit.app/oauth2callback`(배포 때 추가). 콘솔에는 둘 다 등록하고, `[auth].redirect_uri`는 실행하는 곳에 맞게 하나만 씀 (각자 컴퓨터 = localhost, Streamlit Cloud Secrets = 배포 주소)
- 구글 클라우드 OAuth 동의 화면이 "테스트" 상태면 **등록한 테스트 사용자만 로그인 가능**(최대 100명) → 개발 중엔 팀원·시연 계정 등록
- 일반 공개: 배포 후 브랜딩(홈페이지·개인정보처리방침 URL)을 채우고 [앱 게시]로 "프로덕션" 전환 → 모든 구글 계정 로그인 가능 (`docs/시작하기.md` 배포 체크리스트 5번)
