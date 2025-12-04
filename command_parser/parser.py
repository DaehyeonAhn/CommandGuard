from konlpy.tag import Okt
from .parser_util import ACTION_NOUNS

okt = Okt()

SOURCE_JOSAS = {"에서", "로", "에"} # 쿠팡에서, 네이버 지도로, 유튜브에 ... 
OBJ_JOSAS    = {"을", "를"} # 목적격 조사

OPTION_WORDS = {
    "전부": "all",
    "모두": "all",
    "다": "all",
    "전체": "all",
    "일부": "partial",
    "조금": "partial",
    "조금만": "partial",
    "이전": "previous",
    "예전": "previous",
    "저번": "previous",
    "최근": "recent",
    "방금": "recent",
}

AUX_VERBS = {"하다", "주다", "되다", "않다", "못하다", "보다", "놓다", "해주다"}

# token에 indexing
def tokens_with_index(text: str):
    pos = okt.pos(text, norm=True, stem=True)
    return [{"idx": i, "word": w, "pos": p} for i, (w, p) in enumerate(pos)]

# 명사 결합
def join_nouns(tokens, start_idx, end_idx):
    words = [tok["word"] for tok in tokens[start_idx:end_idx+1]]
    return "".join(words)

# source 찾기
def find_source(tokens):
    for i in range(len(tokens) - 1):
        next_w, next_p = tokens[i+1]["word"], tokens[i+1]["pos"]

        if next_p == "Josa" and next_w in SOURCE_JOSAS: # 다음 단어가 조사 && source 조사에 있을 때 현재 단어가 source
            end_idx = i
            start_idx = i
            while start_idx - 1 >= 0 and tokens[start_idx-1]["pos"].startswith("N"): # 이전 명사 찾아 결합
                start_idx -= 1
            phrase = join_nouns(tokens, start_idx, end_idx)
            if phrase:
                return phrase
    return None

def find_action_core(tokens):
    
    for i in range(len(tokens)-1, -1, -1):
        w, p = tokens[i]["word"], tokens[i]["pos"]
        # Verb 없을 때 action_nouns로 추론

        if p == "Noun" and w in ACTION_NOUNS:
            return w, i

        # Verb 찾기
        if p != "Verb":
            continue
        
        # 보조 동사인 경우 그 앞에서 유효 action 찾기
        window = 4 # 동사 탐색 윈도우 크기 (조정 가능)
        if w in AUX_VERBS:
            # ACTION_NOUNS 우선 탐색
            start_j = i - 1
            end_j = max(-1, i - window)
            for j in range(start_j, end_j, -1):
                wj, pj = tokens[j]["word"], tokens[j]["pos"]
                if pj == "Noun" and wj in ACTION_NOUNS:
                    return wj, j

            for j in range(start_j, end_j, -1):
                wj, pj = tokens[j]["word"], tokens[j]["pos"]
                if pj == "Verb" and wj not in AUX_VERBS:
                    return wj, j
            
            continue
        
        # 유효 동사면 return

        return w, i
    
    return None, None


# 목적어 찾기
def find_object(tokens):
    # 1. 목적격 조사 있는 경우
    for i in range(len(tokens) - 1):
        w, p = tokens[i]["word"], tokens[i]["pos"]
        next_w, next_p = tokens[i+1]["word"], tokens[i+1]["pos"]

        if next_p == "Josa" and next_w in OBJ_JOSAS:
            end_idx = i
            start_idx = i
            while start_idx - 1 >= 0 and (tokens[start_idx-1]["pos"] in ("Noun", "Verb", "Number")):
                if tokens[start_idx-1]["word"] in OPTION_WORDS:
                    break
                start_idx -= 1
            phrase = join_nouns(tokens, start_idx, end_idx)
            if phrase:
                return phrase

    # 2. 조사 없는 경우 action 앞 명사 채용
    _, action_idx = find_action_core(tokens)
    if action_idx is None:
        return None

    # action 앞에서부터 왼쪽으로 가며 명사 덩어리를 찾는다.
    for i in range(action_idx - 1, -1, -1):
        w, p = tokens[i]["word"], tokens[i]["pos"]

        # 동사 발견
        if p == "Verb" and w not in AUX_VERBS:
            verb_idx = i
            noun_end = verb_idx - 1

            # [Noun Verb Action] Pattern
            if noun_end >= 0 and tokens[noun_end]["pos"] in ("Noun", "Number"):
                noun_start = noun_end
                while noun_start - 1 >= 0 and tokens[noun_start-1]["pos"] in ("Noun", "Number"):
                    if tokens[noun_start-1]["word"] in ACTION_NOUNS or tokens[noun_start-1]["word"] in set(OPTION_WORDS.keys()):
                        break
                    noun_start -= 1

                noun_phrase = join_nouns(tokens, noun_start, noun_end)
                if noun_phrase:
                    return noun_phrase + w

            return w

        # 일반적인 "Noun only object" pattern
        if p in ("Noun", "Number"):
            
            if w in set(OPTION_WORDS.keys()):
                continue
            
            noun_end = i
            noun_start = i
            while noun_start - 1 >= 0 and tokens[noun_start-1]["pos"] in ("Noun", "Number"):
                prev_word = tokens[noun_start-1]["word"]
                if prev_word in ACTION_NOUNS or prev_word in set(OPTION_WORDS.keys()):
                    break
                noun_start -= 1

            noun_phrase = join_nouns(tokens, noun_start, noun_end)
            if noun_phrase:
                return noun_phrase
            # 가장 가까운 명사 덩어리만 취급
            break

    return None
    


def find_action(tokens):
    w, _ = find_action_core(tokens)
    return w
    

# option 검색
# 문법적 접근 어려움, 단어셋으로 접근, 보안 관련 단어 사전으로 관리
def find_option(tokens):
    for tok in tokens:
        w = tok["word"]
        if w in OPTION_WORDS:
            return OPTION_WORDS[w]
    return None


def extract_slots(text: str):
    tokens = tokens_with_index(text)

    action = find_action(tokens)
    source = find_source(tokens)
    obj    = find_object(tokens)
    option = find_option(tokens)

    return {
        "action": action,
        "object": obj,
        "source": source,
        "option": option,
    }


if __name__ == "__main__":
    while(True):
        user_text = input("명령을 입력하세요: ").strip()
        slots = extract_slots(user_text)
        print(slots)