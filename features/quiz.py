"""
④ 금융 상식 퀴즈 — 담당: 4번

할 일
1. make_quiz(items): 단어장 용어를 바탕으로 객관식·OX 문제 만들기
2. grade(item, user_answer): 채점
3. 문제와 정답이 맞는지 검증 (정답이 틀린 문제 비율을 prompts/quiz.md에 기록)
4. render_quiz_page(email): 퀴즈 화면 만들기 (화면 안쪽은 자유, docs/화면명세서.md 05는 참고 예시)
   (화면 함수도 이 파일에 둡니다. app.py는 불러서 배치만 합니다 → docs/의사결정기록.md D-18)

지켜야 할 것
- 반환 형식은 core/schemas.py의 QuizItem 목록
- answer는 options 안의 문자열과 정확히 같아야 함
- 단어장에 저장된 정의를 근거로만 문제를 내기 (근거 없는 상식 문제 금지 → 오답 방지)
"""

import json

import streamlit as st

from core import llm, state
from core.config import QUIZ_SIZE
from core.schemas import QuizItem, VocabItem


def make_quiz(items: list[VocabItem], size: int = QUIZ_SIZE) -> list[QuizItem]:
    if not items:
        return []
    if not llm.is_available():
        return _dummy_quiz(items)

    source = [{"term": i["term"], "definition": i["definition"]} for i in items]
    # TODO(4번): 프롬프트 개선 (오답 보기의 난이도, OX 비율 등)
    data = llm.generate_json(
        keys=["quiz"],
        system="너는 금융 용어 퀴즈를 만드는 출제자야.",
        prompt=(
            f"아래 용어와 정의만 근거로 퀴즈 {size}개를 만들어. 객관식과 OX를 섞어.\n"
            "객관식 options는 4개, OX options는 [\"O\", \"X\"]. answer는 options 중 하나와 똑같이.\n"
            '형식: {"quiz": [{"type": "객관식|OX", "question": "", "options": [], '
            '"answer": "", "explanation": "", "term": ""}]}\n\n'
            f"[용어]\n{json.dumps(source, ensure_ascii=False)}"
        ),
    )
    return [q for q in data["quiz"] if q.get("answer") in q.get("options", [])][:size]


def grade(item: QuizItem, user_answer: str) -> bool:
    return user_answer == item["answer"]


def _dummy_quiz(items: list[VocabItem]) -> list[QuizItem]:
    first = items[0]
    return [
        {
            "type": "OX",
            "question": f"[연습용] '{first['term']}'에 대한 설명이 맞으면 O: {first['definition']}",
            "options": ["O", "X"],
            "answer": "O",
            "explanation": "[연습용] 단어장의 정의를 그대로 옮긴 문장이에요.",
            "term": first["term"],
        }
    ]


# ---- 화면 (app.py가 불러서 배치) ---------------------------------------------


def render_quiz_page(user_email: str) -> None:
    """퀴즈 화면 본문 (화면명세서 05). 제목과 로그인 확인은 app.py가 먼저 합니다.

    TODO(4번): 화면은 자유롭게 (참고: 화면명세서 05의 안내 문구, 보기 2열, 점수 카드)
    """
    from features import vocab  # 단어장은 vocab.py 함수로만 읽기 (docs/DB명세서.md)

    if st.button("내 단어장으로 퀴즈 만들기", type="primary"):
        try:
            items = vocab.load_terms(user_email)
            with st.spinner("문제를 만들고 있어요..."):
                st.session_state[state.QUIZ] = make_quiz(items)
            # 새 퀴즈마다 보기 선택 상자의 key를 바꿔서 이전 퀴즈의 선택이 남지 않게 함
            st.session_state[state.QUIZ_ID] = st.session_state.get(state.QUIZ_ID, 0) + 1
            st.session_state.pop(state.QUIZ_GRADED, None)
        except Exception as e:
            st.error(f"퀴즈를 만들지 못했어요. ({e})")

    questions = st.session_state.get(state.QUIZ)
    if questions is None:
        return
    if not questions:
        st.caption("단어장에 단어를 먼저 저장해 주세요.")
        return

    quiz_id = st.session_state.get(state.QUIZ_ID, 0)
    answers = []
    for i, q in enumerate(questions, start=1):
        answers.append(st.radio(
            f"{i}. [{q['type']}] {q['question']}", q["options"], index=None, key=f"quiz{quiz_id}_q{i}",
        ))

    if st.button("채점하기"):
        st.session_state[state.QUIZ_GRADED] = True

    if st.session_state.get(state.QUIZ_GRADED):
        score = 0
        for i, (q, a) in enumerate(zip(questions, answers), start=1):
            ok = a is not None and grade(q, a)
            score += ok
            (st.success if ok else st.error)(f"{i}번 {'정답' if ok else '오답'} — 정답: {q['answer']}. {q['explanation']}")
        st.metric("점수", f"{score} / {len(questions)}")
