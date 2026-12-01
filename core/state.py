"""st.session_state 키 이름 (팀 공통 약속)

여러 담당이 같은 session_state 값을 읽고 쓰므로, 키 이름을 문자열로 직접 쓰지 말고
여기 있는 상수를 쓰세요. 오타 하나로 "값이 안 넘어오는" 버그를 막을 수 있습니다.

    from core import state
    st.session_state[state.ANALYSIS] = result

새 키가 필요하면 조장에게 말하고 여기에 추가합니다.
"""

# ③ 화면 (3번) ---------------------------------------------------------------
PAGE = "page"                  # 왼쪽 메뉴에서 고른 화면 ("news" | "vocab" | "quiz")
ANALYSIS = "analysis"          # 지금 보고 있는 기사의 AnalysisResult
SHOW_PASTE = "show_paste"      # "본문 붙여넣기" 입력칸을 펼쳤는지
STYLE = "style"                # 말투 선택 상자의 값 (Style)

# ② 로그인·단어장·최근 읽은 뉴스 (2번) ----------------------------------------
HISTORY = "read_history"       # 로그인 전에 읽은 기사 목록 list[HistoryItem]
PENDING_TERM = "pending_term"  # 로그인 전에 [단어장에 저장]을 누른 용어 {"term": Term, "article": Article}
MEMORY_VOCAB = "_memory_vocab"  # Supabase 설정 전 연습용 단어장 {email: {term: VocabItem}}

# ④ 퀴즈 (4번) ---------------------------------------------------------------
QUIZ = "quiz"                  # 지금 풀고 있는 list[QuizItem]
QUIZ_ID = "quiz_id"            # 퀴즈를 새로 만들 때마다 1씩 증가 (보기 선택 상자 key에 사용)
QUIZ_GRADED = "quiz_graded"    # [채점하기]를 눌렀는지
