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

흐름
  단어장(VocabItem) → 용어 고르기(_pick_terms) → 프롬프트(_build_prompt) → Gemini(llm.generate_json)
  → 문항 검사(_validate: 유형·보기·정답·용어·중복) → 모자라면 한 번만 더 요청 → list[QuizItem]
"""

import json
import random
from html import escape

import streamlit as st

from core import llm, state
from core.config import QUIZ_SIZE
from core.schemas import QuizItem, VocabItem

QUIZ_TYPES = ("객관식", "OX")
OX_OPTIONS = ["O", "X"]
MC_OPTION_COUNT = 4

# quiz.py 안에서만 쓰는 값: {문항 순번: 고른 답}
# 다른 메뉴에 다녀와도 고른 답이 남고, 채점 후에는 이 값으로만 점수를 계산 (점수 고정)
_ANSWERS = "_quiz_answers"


# ---- 퀴즈 만들기 --------------------------------------------------------------


def make_quiz(items: list[VocabItem], size: int = QUIZ_SIZE) -> list[QuizItem]:
    if not items:
        return []
    if not llm.is_available():
        return _dummy_quiz(items, size)

    picked = _pick_terms(items, size)
    system, prompt = _build_prompt(picked, size, pool=[i["term"] for i in items])
    quiz: list[QuizItem] = []
    # 검사를 통과한 문항이 모자라면 한 번만 더 요청 (한도 초과·네트워크 오류는 LLMError로 바로 올라감)
    for _ in range(2):
        data = llm.generate_json(prompt, system=system, keys=["quiz"])
        quiz = _dedupe(quiz + _validate(data["quiz"], items))
        if len(quiz) >= size:
            break
    return quiz[:size]


def _pick_terms(items: list[VocabItem], size: int) -> list[VocabItem]:
    """단어장이 크면 매번 다른 용어 size개를 골라서 같은 문제가 반복되지 않게 함"""
    return random.sample(items, min(len(items), size))


_MC_TERM = "용어 고르기"   # 질문 = 바꿔 쓴 설명, 보기 = 용어 4개
_MC_DESC = "설명 고르기"   # 질문 = "'용어'에 대한 설명으로 알맞은 것은?", 보기 = 설명 4개


def _plan(items: list[VocabItem], size: int) -> list[str]:
    """문항별 출제 계획 (v2에서 추가, v3에서 수정): 유형·용어·방식·OX 정답을 코드가 정함
    → 문항 수, 객관식 3 : OX 2 비율, OX 정답 쏠림을 Gemini에 맡기지 않음
    v3: 용어와 방식의 짝을 매번 섞어서 같은 단어장이어도 같은 문제가 덜 반복되게 함
    계획은 JSON 배열이 아니라 글 줄로 줌 (v2에서 Gemini가 배열 모양을 따라 해 형식이 깨졌음)"""
    n_ox = size * 2 // 5
    n_mc = size - n_ox
    terms = random.sample([i["term"] for i in items], len(items))
    mc_kinds = random.sample([_MC_TERM, _MC_DESC] * n_mc, n_mc)
    if _MC_DESC not in mc_kinds and n_mc >= 2:
        mc_kinds[0] = _MC_DESC  # 설명 고르기를 적어도 1문제
    ox_answers = (["O", "X"] * n_ox)[:n_ox]
    random.shuffle(ox_answers)
    slots = [f"객관식 · {kind}" for kind in mc_kinds] + [f"OX · 정답 {a}" for a in ox_answers]
    slots = random.sample(slots, len(slots))
    return [f"{k + 1}번: {slot} · 용어: {terms[k % len(terms)]}" for k, slot in enumerate(slots)]


_SYSTEM = """너는 대학생을 위한 금융 용어 복습 퀴즈 출제자야.
반드시 지킬 것
1. 근거: [용어 정의]에 적힌 내용만 사용한다. 정의에 없는 사실·숫자·예시를 새로 만들지 않는다.
2. 베끼지 않기: 질문·보기·OX 문장 모두 정의 문장을 그대로 옮기지 말고, 뜻이 같도록 다른 표현으로 바꿔 쓴다. (정답이 O인 OX 문장도 마찬가지)
3. 정답은 하나: 정의를 읽은 사람이면 정답을 하나로 고를 수 있어야 한다.
4. 객관식 (보기 4개는 서로 다르고 길이·형식이 비슷하게. "모두 정답", "정답 없음" 같은 보기 금지)
   - 용어 고르기: 질문은 바꿔 쓴 설명 + "…을 뜻하는 용어는?". 보기는 용어 4개, 오답은 [오답 후보 용어]에서 고른다 (모자라면 비슷한 분야의 실제 금융 용어). 질문에 정답 용어를 쓰지 않는다.
   - 설명 고르기: 질문은 반드시 "'용어'에 대한 설명으로 알맞은 것은?" 모양. 보기는 설명 4개, 오답은 다른 용어의 뜻이거나 정의의 핵심을 반대로 바꾼 설명.
5. OX
   - 문장의 주어로 용어 이름을 꼭 쓴다. 예: "OO은 …이다."
   - 정답이 X인 문장은 정의의 핵심 한 가지만 반대로 바꾼다 (예: 올린다↔내린다, 줄인다↔늘린다, 있다↔없다).
   - '항상', '절대', '모든' 같은 극단적인 표현과 이중 부정은 쓰지 않는다.
6. 해설: 1~2문장. 학생은 정의를 볼 수 없으니 "제시된 정의와 일치한다" 같은 말 대신 뜻을 직접 풀어서 왜 정답인지 설명하고, X 문제는 어느 부분이 틀렸는지 말한다.
7. answer는 options 중 하나와 글자까지 똑같이, term은 계획에 적힌 용어 이름 그대로 쓴다.
8. 답은 맨 바깥이 반드시 {"quiz": [...]} 모양인 JSON 객체 하나다. 배열만 따로 보내지 않는다."""


def _build_prompt(items: list[VocabItem], size: int, pool: list[str] | None = None) -> tuple[str, str]:
    """(system, prompt). 버전별 내용과 결과는 prompts/quiz.md (v1·v2 원문도 그곳에 보관). 현재 v3"""
    source = [{"term": i["term"], "definition": i["definition"]} for i in items]
    names = {i["term"] for i in items}
    distractors = [t for t in dict.fromkeys(pool or []) if t not in names][:10] + sorted(names)
    plan = "\n".join(_plan(items, size))
    prompt = (
        f"아래 [출제 계획]대로 문제 {size}개를 순서대로 만들어. 계획의 유형·방식·용어·OX 정답을 바꾸지 마.\n\n"
        f"[용어 정의]\n{json.dumps(source, ensure_ascii=False)}\n\n"
        f"[오답 후보 용어]\n{json.dumps(distractors, ensure_ascii=False)}\n\n"
        f"[출제 계획]\n{plan}\n\n"
        '답 형식 (이 모양 그대로): {"quiz": [{"type": "객관식", "question": "", "options": ["", "", "", ""], '
        '"answer": "", "explanation": "", "term": ""}, {"type": "OX", "question": "", "options": ["O", "X"], '
        '"answer": "", "explanation": "", "term": ""}]}'
    )
    return _SYSTEM, prompt


# ---- 문항 검사 ----------------------------------------------------------------


def _norm(text: str) -> str:
    """비교용: 공백 제거 + 소문자"""
    return "".join(str(text).split()).lower()


def _validate(raw, items: list[VocabItem]) -> list[QuizItem]:
    """Gemini가 준 문항 목록에서 형식이 맞는 것만 남김 (틀린 문항은 버림)"""
    if not isinstance(raw, list):
        return []
    terms = {_norm(i["term"]): i["term"] for i in items}
    return _dedupe([q for q in (_clean_item(r, terms) for r in raw) if q is not None])


def _clean_item(q, terms: dict[str, str]) -> QuizItem | None:
    """문항 1개 검사. 통과하면 정리된 QuizItem, 아니면 None
    - type은 객관식/OX, question·explanation이 비어 있지 않음
    - term은 단어장에 있는 용어 (단어장 밖의 상식 문제 방지)
    - 객관식: 서로 다른 보기 4개 + 정답이 보기 안에 / OX: 보기 ["O","X"] + 정답 O 또는 X
    """
    if not isinstance(q, dict):
        return None
    qtype = str(q.get("type") or "").strip()
    question = str(q.get("question") or "").strip()
    explanation = str(q.get("explanation") or "").strip()
    answer = str(q.get("answer") or "").strip()
    term = terms.get(_norm(q.get("term") or ""))
    options = q.get("options")
    if qtype not in QUIZ_TYPES or not question or not explanation or term is None:
        return None
    if not isinstance(options, list):
        return None
    options = [str(o).strip() for o in options]

    if qtype == "OX":
        answer = answer.upper()
        if sorted(o.upper() for o in options) != OX_OPTIONS or answer not in OX_OPTIONS:
            return None
        options = list(OX_OPTIONS)
    else:
        if len(options) != MC_OPTION_COUNT or "" in options:
            return None
        if len({_norm(o) for o in options}) != MC_OPTION_COUNT:  # 같은 보기 중복
            return None
        if answer not in options:
            return None
        options = random.sample(options, len(options))  # 정답이 늘 첫 번째에 오는 쏠림 방지

    return {"type": qtype, "question": question, "options": options,
            "answer": answer, "explanation": explanation, "term": term}


def _dedupe(quiz: list[QuizItem]) -> list[QuizItem]:
    """같은 질문(공백 무시)은 하나만"""
    seen, result = set(), []
    for q in quiz:
        key = _norm(q["question"])
        if key not in seen:
            seen.add(key)
            result.append(q)
    return result


def grade(item: QuizItem, user_answer: str) -> bool:
    return user_answer == item["answer"]


# ---- 연습용 (API 키가 없을 때) --------------------------------------------------

_DUMMY_WRONG_TERMS = ["환율", "국채", "유동성", "배당", "예금자보호", "채권", "기준금리", "인플레이션"]


def _dummy_quiz(items: list[VocabItem], size: int = QUIZ_SIZE) -> list[QuizItem]:
    """단어장 정의를 그대로 써서 만든 [연습용] 문제 (객관식 3 + OX 2)"""
    pool = random.sample(items, len(items))
    names = {i["term"] for i in items}
    n_ox = size * 2 // 5
    quiz: list[QuizItem] = []
    for n in range(size):
        item = pool[n % len(pool)]
        others = [i for i in items if i["term"] != item["term"]]
        if n < size - n_ox:
            wrong = [o["term"] for o in random.sample(others, min(3, len(others)))]
            wrong += [t for t in _DUMMY_WRONG_TERMS if t not in names and t not in wrong][: 3 - len(wrong)]
            quiz.append({
                "type": "객관식",
                "question": f"[연습용] 다음 설명에 알맞은 용어는? — {item['definition']}",
                "options": random.sample([item["term"]] + wrong, MC_OPTION_COUNT),
                "answer": item["term"],
                "explanation": f"[연습용] 단어장에 저장된 '{item['term']}'의 정의예요.",
                "term": item["term"],
            })
        elif others and n % 2 == 0:
            other = random.choice(others)
            quiz.append({
                "type": "OX",
                "question": f"[연습용] '{item['term']}'의 뜻은 다음과 같다. — {other['definition']}",
                "options": list(OX_OPTIONS),
                "answer": "X",
                "explanation": f"[연습용] 이 설명은 '{other['term']}'의 정의예요. "
                               f"'{item['term']}'는 {item['definition']}",
                "term": item["term"],
            })
        else:
            quiz.append({
                "type": "OX",
                "question": f"[연습용] '{item['term']}'의 뜻은 다음과 같다. — {item['definition']}",
                "options": list(OX_OPTIONS),
                "answer": "O",
                "explanation": "[연습용] 단어장의 정의를 그대로 옮긴 문장이에요.",
                "term": item["term"],
            })
    return _dedupe(quiz)


# ---- 화면 (app.py가 불러서 배치) ---------------------------------------------
# 화면 안쪽은 4번 자유 영역 (D-21). 색은 화면명세서 색 (정답 #E3F1E8/#14492F, 오답 #FBE7E4/#7A2318)

_CSS = """
<style>
.dd-quiz-intro { font-size: 14px; color: #5A5F57; line-height: 1.6; }
[class*="st-key-quiz_card_"] { border: 1px solid #E3E5DF; border-radius: 12px; padding: 14px 16px; background: #FFFFFF; gap: 8px; }
.dd-q-head { font-size: 12px; color: #5A5F57; }
.dd-q-badge { display: inline-block; padding: 1px 8px; margin-right: 6px; border-radius: 10px;
              background: #E6EFE9; color: #14492F; font-weight: 700; }
.dd-q-text { margin-top: 4px; font-size: 15px; font-weight: 700; color: #1D1F1C; line-height: 1.55; }
[class*="st-key-quiz_card_"] [data-testid="stElementContainer"]:has([role="radiogroup"]),
[class*="st-key-quiz_card_"] [data-testid="stRadio"] { width: 100% !important; }
[class*="st-key-quiz_card_"] div[role="radiogroup"] { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; width: 100%; }
[class*="st-key-quiz_card_"] div[role="radiogroup"] > div { width: 100%; }
[class*="st-key-quiz_card_"] label[data-testid="stRadioOption"] {
  width: 100%; margin: 0; padding: 8px 10px; border: 1px solid #D5D8D0; border-radius: 8px; background: #FFFFFF;
}
[class*="st-key-quiz_card_"] label[data-testid="stRadioOption"]:has(input:checked) { border-color: #1F6B47; background: #F0F4F1; }
.dd-result { padding: 10px 12px; border-radius: 8px; font-size: 13px; line-height: 1.65; }
.dd-result.ok { background: #E3F1E8; color: #14492F; }
.dd-result.no { background: #FBE7E4; color: #7A2318; }
.dd-result .dd-exp { color: #2B2F29; }
.dd-score { display: flex; gap: 36px; align-items: flex-end; padding: 16px 22px; margin-bottom: 4px;
            border: 1px solid #E3E5DF; border-radius: 12px; background: #FAFBF9; }
.dd-score div { font-size: 13px; color: #5A5F57; }
.dd-score b { display: block; font-size: 30px; line-height: 1.2; color: #1F6B47; }
</style>
"""


def render_quiz_page(user_email: str) -> None:
    """퀴즈 화면 본문 (화면명세서 05). 제목과 로그인 확인은 app.py가 먼저 합니다."""
    from features import vocab  # 단어장은 vocab.py 함수로만 읽기 (docs/DB명세서.md)

    st.html(_CSS)
    questions = st.session_state.get(state.QUIZ)

    # 1. 위쪽: 안내 + [퀴즈 만들기] (아직 퀴즈가 없을 때만 단어장 개수를 미리 확인)
    items = None
    if not questions:
        try:
            items = vocab.load_terms(user_email)
        except Exception as e:
            st.error(f"단어장을 불러오지 못했어요. ({e})")
            return
        if not items:
            st.caption("단어장에 단어를 먼저 저장해 주세요. 뉴스를 읽고 어려운 용어를 [단어장에 저장]하면 퀴즈로 복습할 수 있어요.")
            st.button("뉴스 읽으러 가기", icon=":material/article:", type="primary",
                      on_click=_go_page, args=("news",), key="quiz_go_news")
            return

    c_info, c_btn = st.columns([3, 1.4], vertical_alignment="center")
    if items is not None:
        c_info.html(f'<div class="dd-quiz-intro">내 단어장 용어 <b>{len(items)}개</b>로 문제 {QUIZ_SIZE}개를 만들어요.<br>'
                    f"객관식 {QUIZ_SIZE - QUIZ_SIZE * 2 // 5}개 · OX {QUIZ_SIZE * 2 // 5}개, "
                    "단어장에 저장된 정의로만 출제해요.</div>")
    elif st.session_state.get(state.QUIZ_GRADED):
        c_info.html('<div class="dd-quiz-intro">채점이 끝났어요. 해설을 확인하고 <b>다시 풀거나</b> 새 퀴즈를 만들어 보세요.</div>')
    else:
        c_info.html('<div class="dd-quiz-intro">모든 문제에 답을 고른 뒤 <b>[채점하기]</b>를 눌러 주세요.</div>')
    label = "새 퀴즈 만들기" if questions else "내 단어장으로 퀴즈 만들기"
    if c_btn.button(label, type="primary", key="quiz_make", use_container_width=True):
        if items is None:
            try:
                items = vocab.load_terms(user_email)
            except Exception as e:
                st.error(f"단어장을 불러오지 못했어요. ({e})")
                return
        if _create_quiz(items):
            questions = st.session_state[state.QUIZ]

    if not questions:
        if items is not None and len(items) < 3:
            st.info("단어가 적어서 같은 용어로 여러 문제가 나올 수 있어요. 단어를 더 저장하면 문제가 다양해져요.")
        return

    # 2. 문제 카드
    graded = st.session_state.get(state.QUIZ_GRADED, False)
    quiz_id = st.session_state.get(state.QUIZ_ID, 0)
    answers = st.session_state.setdefault(_ANSWERS, {})

    if graded:
        _score_card(questions, answers)

    for i, q in enumerate(questions):
        with st.container(key=f"quiz_card_{i}"):
            st.html(f'<div class="dd-q-head"><span class="dd-q-badge">{escape(q["type"])}</span>{i + 1}번 문제</div>'
                    f'<div class="dd-q-text">{escape(q["question"])}</div>')
            chosen = answers.get(i)
            st.radio(
                f"{i + 1}번 답", q["options"],
                index=q["options"].index(chosen) if chosen in q["options"] else None,
                key=f"quiz{quiz_id}_q{i}", label_visibility="collapsed",
                disabled=graded, on_change=_remember, args=(quiz_id, i),
            )
            if graded:
                _result_box(q, answers.get(i))

    # 3. 아래쪽 버튼
    if not graded:
        if st.button("채점하기", type="primary", key="quiz_grade"):
            missing = [str(i + 1) for i in range(len(questions)) if answers.get(i) is None]
            if missing:
                st.warning(f"{', '.join(missing)}번 문제의 답을 골라 주세요.")
            else:
                st.session_state[state.QUIZ_GRADED] = True
                st.rerun()
    else:
        st.button("같은 문제 다시 풀기", icon=":material/replay:", key="quiz_retry", on_click=_reset_answers)


def _create_quiz(items: list[VocabItem]) -> bool:
    """퀴즈를 새로 만들어 session_state에 넣음. 실패하면 안내만 하고 이전 퀴즈는 그대로"""
    try:
        with st.spinner("단어장 용어로 문제를 만들고 있어요..."):
            quiz = make_quiz(items)
    except llm.LLMQuotaError:
        st.error("Gemini 사용량 한도를 넘었어요. 잠시 후 다시 시도해 주세요. (계속되면 조장에게 알려 주세요)")
        return False
    except llm.LLMError as e:
        st.error(f"AI가 퀴즈를 만들지 못했어요. 다시 눌러 주세요. ({e})")
        return False
    except Exception as e:  # 예상 못한 오류에도 화면이 멈추지 않게
        st.error(f"퀴즈를 만들다가 문제가 생겼어요. ({type(e).__name__}: {e})")
        return False
    if not quiz:
        st.error("형식이 맞는 문제를 만들지 못했어요. 다시 눌러 주세요.")
        return False

    st.session_state[state.QUIZ] = quiz
    _reset_answers()  # 새 퀴즈마다 보기 선택 상자의 key가 바뀌어 이전 선택·채점이 남지 않음
    if len(quiz) < QUIZ_SIZE:
        st.info(f"검사를 통과한 문제가 {len(quiz)}개라서 {len(quiz)}문제만 출제했어요.")
    return True


def _remember(quiz_id: int, i: int) -> None:
    st.session_state.setdefault(_ANSWERS, {})[i] = st.session_state.get(f"quiz{quiz_id}_q{i}")


def _reset_answers() -> None:
    st.session_state[state.QUIZ_ID] = st.session_state.get(state.QUIZ_ID, 0) + 1
    st.session_state[state.QUIZ_GRADED] = False
    st.session_state[_ANSWERS] = {}


def _go_page(page: str) -> None:
    st.session_state[state.PAGE] = page


def _score_card(questions: list[QuizItem], answers: dict) -> None:
    score = sum(grade(q, answers.get(i)) for i, q in enumerate(questions))
    total = len(questions)
    st.html(f'<div class="dd-score"><div>점수<b>{score} / {total}</b></div>'
            f'<div>정답률<b>{round(score / total * 100)}%</b></div>'
            f'<div>틀린 문제<b>{total - score}개</b></div></div>')


def _result_box(q: QuizItem, chosen: str | None) -> None:
    ok = chosen is not None and grade(q, chosen)
    head = "⭕ 정답" if ok else "❌ 오답"
    mine = "" if ok else f" · 내 답: {escape(chosen or '선택 안 함')}"
    st.html(f'<div class="dd-result {"ok" if ok else "no"}"><b>{head}</b> · 정답: <b>{escape(q["answer"])}</b>{mine}'
            f'<br><span class="dd-exp">{escape(q["explanation"])}</span>'
            f'<br><small>관련 용어: {escape(q["term"])}</small></div>')
