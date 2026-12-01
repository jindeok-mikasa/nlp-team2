"""팀 공통 설정값. 숫자나 말투를 바꾸고 싶으면 여기만 고치면 됩니다."""

APP_NAME = "돈독"
APP_TAGLINE = "어려운 금융 뉴스, 내 눈높이로 읽기"

# Gemini 모델 이름
# ⚠️ 모델 이름은 자주 바뀝니다. Google AI Studio에 표시된 이름을 확인해서
#    secrets.toml의 GEMINI_MODEL에 넣으세요. 없으면 아래 기본값을 씁니다.
DEFAULT_GEMINI_MODEL = "gemini-flash-latest"

# 말투 (③ 말투 변환 담당이 프롬프트를 채웁니다)
DEFAULT_STYLE = "초급자"
STYLES = {
    "초급자": "금융을 처음 접하는 성인 눈높이",
    "초초급자": "초등학생 눈높이",
    "고양이": "팀 고양이 캐릭터 말투",
}

# ② 기사 하나에서 뽑을 용어 개수
MAX_TERMS = 5

# ④ 한 번에 만들 퀴즈 문항 수
QUIZ_SIZE = 5
