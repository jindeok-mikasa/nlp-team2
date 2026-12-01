# 📰 돈독 — 어려운 금융 뉴스, 내 눈높이로 읽기

2026 자연어처리 기말 프로젝트 · 자연어 2조 **돈독**

> **돈독(讀)**: 돈을 읽다 = 금융 지식을 쌓다 · 팀원들이 돈독하다 · 돈독이 올랐다

경제 기사 URL을 넣으면 **3줄 요약**과 **어려운 금융 용어 설명**을 내가 고른 **말투**로 보여주고,
모르는 용어는 **단어장**에 모아 **퀴즈**로 복습하는 서비스입니다.

## 📚 명세서

> 👉 **처음이라면 [시작하기](docs/시작하기.md)부터!** 30분이면 내 컴퓨터에서 실행할 수 있어요.

| 문서 | 내용 |
|---|---|
| [시작하기](docs/시작하기.md) | 설치·실행 따라하기, Git 작업 흐름, 담당별 첫 할 일, 용어 풀이 |
| [의사결정 기록](docs/의사결정기록.md) | 왜 이렇게 정했는지 (주제, 말투, Streamlit, Gemini, Supabase, 로그인 등) |
| [기능명세서](docs/기능명세서.md) | 기능 ID(F-01~F-10), 담당, 입출력, 예외, 검증 |
| [화면명세서](docs/화면명세서.md) | 화면 5개 구성과 문구 (원본: Claude Design 캔버스) |
| [API명세서](docs/API명세서.md) | 모듈 간 함수 인터페이스, Gemini·Supabase·로그인 규칙 |
| [DB명세서](docs/DB명세서.md) | Supabase `vocab`, `read_history` 테이블 |
| [AGENTS.md](AGENTS.md) | AI 코딩 도구 공통 작업 규칙 (Claude Code·Codex·Cursor·Gemini CLI 등이 읽음) |

---

## 1. 화면 흐름

```
기사 URL 입력 + 말투 선택 (기본: 초급자)
   ↓ Enter
① 3줄 요약 + ② 금융 용어 설명
   ↓ 말투를 바꾸면 → ③ 같은 결과를 새 말투로 (요약·용어는 다시 안 만듦)
   ↓ [단어장에 저장] → 로그인 안 했으면 이때 로그인 (시연용)
📒 내 단어장  /  📝 퀴즈 (로그인 필요)
```

말투: **초급자**(기본) · **초초급자**(초등학생 눈높이) · **고양이**

## 2. 역할 분담

| 담당 | 기능 | 작업 파일 |
|---|---|---|
| 1번 | 기사 요약 (URL 본문 추출, 전처리, 3줄 요약) | `features/summary.py`, `prompts/summary.md` |
| 2번 | 금융 용어 정리 + 단어장 + 로그인 + 최근 읽은 뉴스 저장 (+ 로그인·단어장 화면 함수) | `features/terms.py`, `features/vocab.py`, `sql/`, `prompts/terms.md` |
| 3번 | 말투 변환 + 전체 화면 배치 (메뉴, 왼쪽 바, 뉴스 읽기 화면) | `features/style.py`, `app.py`, `prompts/style.md` |
| 4번 | 금융 상식 퀴즈 (+ 퀴즈 화면 함수) | `features/quiz.py`, `prompts/quiz.md` |
| 조장 | 공통 뼈대, 데이터 형식, 명세서, 시연 준비, 제출 | `core/`, `docs/`, `README.md`, `AGENTS.md`, `requirements.txt`, `prompts/README.md`, `.streamlit/secrets.toml.example` |

> 공통 테스트 기사 `data/test_articles.csv`는 1번과 조장이 함께 채워요.
> 각 기능의 화면 조각은 **자기 기능 파일의 함수**로 만들고, `app.py`(3번)는 불러서 배치만 해요. ([D-18](docs/의사결정기록.md))

## 3. 기술 스택

| 역할 | 사용 기술 |
|---|---|
| 언어 / 화면 | Python 3.11, Streamlit |
| LLM | Google Gemini API (`google-genai`) |
| 로그인 | 로컬 시연용 ([로그인] → `DEV_USER_EMAIL`), 구글 로그인 없음 (D-24) |
| 데이터베이스 | Supabase (단어장) |
| 실행·시연 | 각자 컴퓨터에서 `streamlit run app.py` (localhost, 배포 안 함) |

## 4. 폴더 구조

```
nlp-team2/
├── app.py                  # 화면 (실행 파일)
├── core/
│   ├── schemas.py          # ⭐ 기능 사이 데이터 형식 (팀 공통 약속)
│   ├── config.py           # 말투 목록, 용어 개수, 퀴즈 문항 수, 모델 이름
│   ├── llm.py              # Gemini 호출은 전부 여기로
│   ├── state.py            # st.session_state 키 이름 (팀 공통 약속)
│   ├── theme.py            # 공통 디자인 CSS (왼쪽 바·첫 화면 입력창, 틀)
│   ├── evaluate.py         # 검증용: 임베딩 유사도 + 숫자 검사 (D-23)
│   └── secrets.py          # 비밀값 읽기 도우미
├── features/
│   ├── summary.py          # ① 1번
│   ├── terms.py            # ② 2번
│   ├── vocab.py            # ② 2번 (단어장 + 로그인 + 최근 읽은 뉴스)
│   ├── style.py            # ③ 3번
│   └── quiz.py             # ④ 4번 (퀴즈 + 퀴즈 화면)
├── prompts/                # 프롬프트 v1 → v2 → v3 개선 기록
├── data/test_articles.csv  # 공통 테스트 기사 (링크만)
├── sql/                    # Supabase 테이블 (vocab, read_history)
├── docs/                   # 기능·화면·API·DB 명세서
├── AGENTS.md               # AI 코딩 도구 공통 작업 규칙
├── CLAUDE.md, GEMINI.md    # Claude Code·Gemini CLI용 연결 파일 (AGENTS.md를 불러옴)
├── .streamlit/config.toml  # 색·글꼴·Deploy 버튼 숨김 (틀)
├── .streamlit/secrets.toml.example
└── requirements.txt
```

## 5. 시작하기

```bash
# 1. 내려받기
git clone https://github.com/jindeok-mikasa/nlp-team2.git
cd nlp-team2

# 2. 가상환경 + 설치
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. 비밀 설정 파일 만들기
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
#    → GEMINI_API_KEY에 조장이 디스코드 개인 메시지로 준 팀 공용 키 넣기 (GEMINI_MODEL은 비워 둬도 돼요)

# 4. 실행
streamlit run app.py
```

- **Gemini 키는 조장 키 하나를 팀이 같이 써요** ([D-20](docs/의사결정기록.md)). 지금은 무료 등급이라, "한도 초과"(429) 오류가 나면 디스코드로 조장에게 알려 주세요. 조장이 결제(유료 등급)로 바꿔요.
- **키가 없어도 실행돼요.** `[연습용]` 가짜 데이터로 화면이 떠서 UI 작업을 먼저 할 수 있어요.
- **키를 넣으면** 1번이 URL 추출을 완성하기 전까지 URL 입력은 실패해요. 그동안은 **"본문 직접 붙여넣기"**로 진짜 요약을 확인하세요.
- 앱 왼쪽 아래 [로그인]을 누르면 `secrets.toml`의 `DEV_USER_EMAIL`로 로그인돼요. 배포하지 않는 프로젝트라 구글 로그인은 없어요 (D-24).

## 6. 데이터 형식 ⭐

정확한 정의는 [`core/schemas.py`](core/schemas.py)에 있어요. **형식을 바꾸려면 조장과 먼저 상의**하세요.
바이브코딩할 때는 `core/schemas.py`를 AI에게 같이 보여주고 "이 형식을 지켜서 만들어 줘"라고 요청하세요.

### ① 기사 요약 → `Article`, `Summary`
```json
{
  "article": {"url": "https://...", "title": "한국은행, 기준금리 동결", "text": "전처리된 본문..."},
  "summary": {"lines": ["문장1", "문장2", "문장3"]}
}
```

### ② 금융 용어 → `list[Term]`
```json
[
  {
    "term": "기준금리",
    "definition": "중앙은행이 정하는 정책 금리로, 시중 금리의 기준이 된다.",
    "easy_explanation": "모든 이자의 '출발점'이 되는 금리예요.",
    "example": "기준금리가 오르면 대출 이자도 대체로 올라요.",
    "context": "한국은행은 기준금리를 연 2.50%로 동결했다."
  }
]
```

### ③ 말투 변환 → `StyledResult`
①②의 원본을 **말투만** 바꿉니다. 용어 이름과 요약 문장 수(3개)는 그대로, 숫자·금리·날짜도 그대로.
```json
{
  "style": "고양이",
  "summary_lines": ["한국은행이 기준금리를 연 2.50%로 묶어 뒀다냥", "...", "..."],
  "terms": [{"term": "기준금리", "explanation": "모든 이자의 출발점이다냥", "example": "..."}]
}
```

### ② 단어장 (Supabase `vocab` 테이블) → `VocabItem`
```json
{"user_email": "me@gmail.com", "term": "기준금리", "definition": "...", "easy_explanation": "...", "example": "...", "article_url": "https://...", "article_title": "한국은행, 기준금리 동결"}
```
단어장에는 말투 변환 전 **정확한 원본 설명**을 저장합니다.

### ④ 퀴즈 → `list[QuizItem]`
```json
[
  {"type": "객관식", "question": "기준금리를 정하는 곳은?", "options": ["한국은행", "금융감독원", "국세청", "기획재정부"],
   "answer": "한국은행", "explanation": "...", "term": "기준금리"},
  {"type": "OX", "question": "기준금리가 오르면 대출 이자도 대체로 오른다.", "options": ["O", "X"],
   "answer": "O", "explanation": "...", "term": "기준금리"}
]
```
`answer`는 `options` 안의 문자열과 정확히 같아야 해요.

## 7. 협업 규칙

1. **자기 파일만 수정**하기. 다른 사람 파일이나 `core/`를 고쳐야 하면 디스코드에 먼저 말하기
2. **Gemini 호출은 `core/llm.py`의 `generate_text` / `generate_json`만** 사용하기
3. **`.streamlit/secrets.toml`은 절대 커밋하지 않기** (API 키 유출 → 요금 폭탄)
4. **`main`에 직접 push 금지.** 내 브랜치(`member1`~`member4`)에서 작업 → `git push -u origin member1` → GitHub에서 PR → 조장이 확인 후 합침 ([시작하기 6번](docs/시작하기.md), D-22)
5. 프롬프트를 바꾸면 `prompts/`에 기록 남기기
6. 디스코드에 매일 한 줄: **오늘 한 일 / 막힌 것** (PPT 참여도 근거)

## 8. 일정

| 날짜 | 목표 |
|---|---|
| ~12/2 | 개발 환경 설치, 조장에게 Gemini 키 받기, 각자 파일 확인 |
| ~12/7 | 첫 동작 버전 (URL → 요약 + 용어 설명), 단어장 연결 |
| ~12/10 | 프롬프트 v1→v3 개선, 말투 변경·단어장·퀴즈 연결 |
| ~12/12 | PPT, 시연 영상 (3분 이내) |
| 12/13 | 리허설 (발표용 컴퓨터 localhost에서 전체 흐름 확인) |
| **12/14** | **오후 1시 제출 · 오후 3시 발표** |
