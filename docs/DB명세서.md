# DB명세서 (Supabase / PostgreSQL)

- 사용자 구분: 구글 로그인 이메일(`user_email`). 별도 회원 테이블 없음
- 프로젝트: Supabase 조직 `dondok` / 프로젝트 `dondok` (서울 `ap-northeast-2`, 무료 플랜). 2026-12-01 조장이 생성, 두 테이블 생성 완료
- 테이블 생성: Supabase → SQL Editor에서 `sql/*.sql` 실행 (구조를 바꿀 때는 2번이 SQL 파일을 고치고 같은 내용을 실행)
- 접속 정보: `SUPABASE_URL`, `SUPABASE_KEY` (secrets.toml, 절대 커밋 금지). `SUPABASE_KEY`는 **secret 키**(`sb_secret_...`). publishable 키로는 RLS 때문에 읽기·쓰기가 막힘
- 코드에서 접근: `features/vocab.py`만 Supabase를 직접 부름. 다른 기능은 vocab.py의 함수를 사용

## vocab — 단어장 (`sql/vocab.sql`)

| 컬럼 | 타입 | 필수 | 설명 |
|---|---|---|---|
| id | bigint (identity) | PK | 자동 번호 |
| user_email | text | ✓ | 사용자 구글 이메일 |
| term | text | ✓ | 용어. 예: 기준금리 |
| definition | text | | 정확한 정의 |
| easy_explanation | text | | 쉬운 설명 (말투 적용 전 원본) |
| example | text | | 예시 |
| article_url | text | | 이 용어가 나온 기사 (붙여넣은 본문이면 "") |
| article_title | text | | 기사 제목. 단어장 화면 "출처: 기사 제목 ↗" (D-19) |
| created_at | timestamptz | | 저장 시각 (기본값 now()) |

- 유니크: `(user_email, term)` → 같은 사람이 같은 단어를 다시 저장하면 덮어쓰기(upsert)
- 주요 조회
  - 내 단어장: `user_email = ?` 정렬 `created_at desc`
  - 삭제: `user_email = ? and term = ?`

## read_history — 최근 읽은 뉴스 (`sql/read_history.sql`)

| 컬럼 | 타입 | 필수 | 설명 |
|---|---|---|---|
| id | bigint (identity) | PK | 자동 번호 |
| user_email | text | ✓ | 사용자 구글 이메일 |
| article_url | text | ✓ | 기사 URL. 직접 붙여넣은 본문은 `pasted:<본문 SHA-256 앞 16자리>` (`vocab.history_key()`) |
| title | text | | 기사 제목 (왼쪽 바에 표시). 붙여넣은 본문은 본문 앞 30자 + "…" (`vocab.history_title()`) |
| read_at | timestamptz | | 읽은 시각 (기본값 now()) |

- 유니크: `(user_email, article_url)` → 같은 기사를 다시 읽으면 `read_at`만 갱신(upsert)
- 주요 조회
  - 왼쪽 바 목록: `user_email = ?` 정렬 `read_at desc` 최대 20개
  - 로그인 직후: 로그인 전 `session_state`의 목록을 한 번에 upsert
- 목록을 눌렀을 때: 결과가 `st.cache_data`에 남아 있으면 바로 표시. 캐시가 없으면(24시간 지남, 배포 앱이 잠들었다 깸) URL은 다시 분석하고, 붙여넣은 본문은 본문을 저장하지 않으므로 "본문을 다시 붙여넣어 주세요"로 안내

## 저장하지 않는 것
- 기사 본문 전체 (저작권) → URL과 제목만
- 요약·말투 변환 결과 → 앱 캐시(`st.cache_data`)에만, DB에는 저장 안 함

## 보안 메모
- 키는 서버(Streamlit)에서만 사용, 브라우저에 노출되지 않음
- 두 테이블 모두 RLS(행 단위 보안)를 **켜고 정책은 만들지 않음** → 공개(publishable) 키로는 아무것도 못 하고, 서버의 secret 키만 접근 가능. 코드 변경 없이 키가 새어도 피해를 줄임
- 사용자별로 자기 행만 보게 하는 정책은 만들지 않음 (구글 로그인을 Supabase Auth가 아니라 `st.login()`으로 하므로). 앱 코드가 `user_email`로 걸러서 보여줌 → 발표 때 "실제 서비스라면 사용자별 RLS 정책 적용" 한계로 언급
- 무료 프로젝트는 7일 동안 사용이 없으면 일시 중지됨 → 12/13 리허설 때 대시보드에서 상태 확인
