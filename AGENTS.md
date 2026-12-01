# 돈독 — AI 코딩 도구 작업 안내 (팀 공통 규칙)

> 이 파일은 팀원이 쓰는 **모든 AI 코딩 도구**(Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot 등)가 따르는 규칙입니다.
> Claude Code는 `CLAUDE.md`, Gemini CLI는 `GEMINI.md`를 읽는데, 두 파일 모두 이 파일을 불러오기만 합니다. **규칙은 이 파일 하나만 고치세요.**
> 채팅형 AI(ChatGPT 웹 등)를 쓸 때는 이 파일과 `core/schemas.py`를 같이 붙여넣고 "이 규칙을 지켜서 만들어 줘"라고 요청하세요.

2026 자연어처리 기말 프로젝트(자연어 2조 "돈독"). 경제 기사 URL을 넣으면 3줄 요약과 어려운 금융 용어 설명을 선택한 말투로 보여주고, 단어장과 퀴즈로 복습하는 Streamlit 앱.
마감: 2026-12-14(월) 오후 1시 제출. 2주짜리 학생 팀 프로젝트이므로 단순하고 동작하는 코드를 우선한다.

## 먼저 읽을 문서
- `docs/의사결정기록.md` — 왜 이렇게 정했는지. 구조나 기술을 바꾸자고 제안하기 전에 반드시 확인하고, 기록된 결정과 다르게 하려면 먼저 작업자에게 알릴 것
- `docs/시작하기.md` — 설치·실행·Git 흐름, 담당별 첫 할 일 (작업자가 처음이라면 이 순서로 안내)
- `docs/기능명세서.md` — 기능 ID, 담당, 입출력, 예외, 검증 방법
- `docs/화면명세서.md` — 화면 구성과 문구 (공통 레이아웃·첫 화면은 **유지**, 02~05 화면 안쪽은 **참고용**)
- `docs/API명세서.md` — 모듈 간 함수 인터페이스, Gemini·Supabase·로그인 사용 규칙
- `docs/DB명세서.md` — Supabase 테이블
- `core/schemas.py` — 기능 사이 데이터 형식 (팀 공통 약속)
- `core/state.py` — `st.session_state` 키 이름 (팀 공통 약속)
- `core/evaluate.py` — 결과 검증용 임베딩 유사도·숫자 검사 (프롬프트 개선 기록에 점수를 붙일 때)

## 반드시 지킬 것
1. **작업자 담당 파일만 수정.** 작업 시작 전에 몇 번 담당인지 확인하고, 다른 담당의 파일이나 `core/`를 고쳐야 하면 수정하지 말고 먼저 알려줄 것.
   - 1번: `features/summary.py`, `prompts/summary.md`, `data/test_articles.csv`(조장과 함께)
   - 2번: `features/terms.py`, `features/vocab.py`, `sql/`(`vocab.sql`, `read_history.sql`), `prompts/terms.md`
   - 3번: `features/style.py`, `app.py`, `prompts/style.md`
   - 4번: `features/quiz.py`, `prompts/quiz.md`
   - 조장: `core/`(공통 디자인 `core/theme.py` 포함), `docs/`, `README.md`, `AGENTS.md`(+ `CLAUDE.md`, `GEMINI.md`), `requirements.txt`, `prompts/README.md`, `.streamlit/secrets.toml.example`, `.streamlit/config.toml`, `.gitignore`
   - 자기 `.streamlit/secrets.toml`은 각자 자유롭게 수정 (GitHub에 올라가지 않음)
2. **`core/schemas.py`의 형식을 바꾸지 말 것.** 함수의 입력·출력은 이 형식을 그대로 따른다. `st.session_state` 키는 `core/state.py`의 상수를 쓴다.
3. **Gemini는 `core/llm.py`의 `generate_text` / `generate_json`으로만 호출.** `google-genai`를 기능 파일에서 직접 import하지 않는다.
4. **비밀값은 `.streamlit/secrets.toml`에만.** 키를 코드·문서·커밋에 쓰지 않는다. `core/secrets.py`의 `get_secret`으로 읽는다.
5. API 키가 없어도 앱이 돌아가야 한다. `llm.is_available()`이 False면 `[연습용]` 가짜 데이터를 돌려주는 구조를 유지한다.
6. 프롬프트를 바꾸면 해당 `prompts/*.md`에 버전(v1, v2…), 바꾼 이유, 결과를 기록한다. (평가 항목 "프롬프트 반복 개선")
7. 새 라이브러리가 필요하면 `requirements.txt`에 추가하자고 제안만 하고, 조장과 상의하도록 안내한다.
8. **Git: `main`에 직접 커밋·push하지 않는다 (D-22).** 작업자 브랜치(`member1`~`member4`, 담당 번호)에서 커밋하고 `git push -u origin memberN`, 합치기는 GitHub PR로 조장이 한다. 커밋 전 `git status`로 `.streamlit/secrets.toml`이 없는지 확인. 커밋 메시지는 `[N번] 한 일`.
9. **화면 조각은 자기 기능 파일에 함수로 만든다.** (D-18) 예: 퀴즈 화면은 `features/quiz.py`의 `render_quiz_page()`, 로그인 영역·안내 창·단어장 화면은 `features/vocab.py`의 `render_login_box()`·`request_login()`·`render_vocab_page()`. `app.py`(3번)는 메뉴 이동과 배치만 하고, 새 화면 함수를 `app.py`에서 부르게 하려면 3번에게 알린다.
10. **틀은 유지, 안쪽은 자유 (D-21).** 왼쪽 바(로고·선 아이콘 메뉴 3개·최근 읽은 뉴스·로그인 영역), 첫 화면(제목 + 입력칸·말투·화살표 버튼이 한 줄인 둥근 입력창 + 본문 붙여넣기 링크), 색·글꼴은 화면명세서대로 이미 구현돼 있으니 바꾸지 않는다(바꿔야 하면 조장에게 먼저 알리기). 그 밖의 각 기능 화면 안쪽(결과 카드, 로그인 안내 창, 단어장, 퀴즈)은 작업자가 원하는 대로 만든다. 안쪽이 화면명세서 예시와 다르다는 이유로 말리지 말 것. 새 요소는 `core/theme.py`의 색을 쓰면 어울린다.
11. Gemini에 JSON을 요청할 때는 `llm.generate_json(..., keys=[필요한 키])`로 필수 키를 검사한다. 형식이 틀린 답변은 `LLMError`가 되어 화면이 멈추지 않는다.

## 실행
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # 값 채우기
streamlit run app.py
```

## 기술 스택
Python 3.11 이상 · Streamlit 1.67 (버전은 `requirements.txt`에 고정) · Gemini API(`google-genai`) · Supabase(`supabase`) · 본문 추출 `trafilatura` · **배포 안 함, 로컬(localhost) 실행·시연** (D-24)
사용하지 않음: React, Node.js, Supabase Auth, 구글 로그인(`st.login()`), Streamlit Cloud 배포

## 알려진 주의점
- 로그인은 로컬 시연용 (D-24): [로그인] = `DEV_USER_EMAIL`로 로그인. 구글 로그인·OAuth·배포 관련 작업은 하지 않는다
- `st.chat_input`에는 선택 상자를 넣을 수 없음 → 컨테이너 + `st.columns`로 입력칸·말투·버튼 배치 (3번)
- 말투 변환 시 숫자·금리·날짜가 바뀌면 안 됨 (3번 검증)
- 기사 본문은 DB나 GitHub에 저장하지 않는다 (저작권). URL과 제목만.
