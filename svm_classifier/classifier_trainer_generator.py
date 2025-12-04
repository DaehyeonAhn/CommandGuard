import re
import json
from collections import defaultdict
from typing import List, Dict, Tuple

def preprocess(text: str) -> str:

    t = text.strip().lower()

    # 한글/영문/숫자만 남기고 나머지 공백
    t = re.sub(r"[^0-9a-zA-Z가-힣,\s]", " ", t)

    # 쉼표 제거 (금액)
    t = t.replace(",", "")

    # 중복 공백 제거
    t = re.sub(r"\s+", " ", t).strip()

    return t

# 문자 n-gram 추출
def char_ngrams(s: str, n_min: int = 2, n_max: int = 4) -> List[str]:

    s = s.replace(" ", "_")

    grams: List[str] = []
    for n in range(n_min, n_max + 1):
        if len(s) < n:
            continue
        for i in range(len(s) - n + 1):
            grams.append(s[i:i+n])

    return grams

def build_feature_map(
    texts: List[str],
    n_min: int = 2,
    n_max: int = 4,
    min_count: int = 1
) -> Dict[str, int]:

    freq: Dict[str, int] = defaultdict(int)

    # 빈도 카운트
    for txt in texts:
        pre = preprocess(txt)
        grams = char_ngrams(pre, n_min, n_max)
        
        for g in grams:
            freq[g] += 1

    feat2idx: Dict[str, int] = {}
    next_idx = 1
    for g, c in freq.items():
        if c >= min_count:
            feat2idx[g] = next_idx
            next_idx += 1

    return feat2idx

def encode_example(
    text: str,
    label: int,
    feat2idx: Dict[str, int],
    n_min: int = 2,
    n_max: int = 4
) -> str:

    pre = preprocess(text)
    grams = char_ngrams(pre, n_min, n_max)

    counts: Dict[int, float] = defaultdict(float)
    for g in grams:
        idx = feat2idx.get(g)
        if idx is not None:
            counts[idx] += 1.0

    items: List[Tuple[int, float]] = sorted(counts.items(), key=lambda x: x[0])

    feat_str = " ".join(f"{idx}:{val}" for idx, val in items)

    return f"{label} {feat_str}".strip()

def write_dat_file(
    texts: List[str],
    labels: List[int],
    feat2idx: Dict[str, int],
    path: str,
    n_min: int = 2,
    n_max: int = 4
) -> None:

    assert len(texts) == len(labels)

    with open(path, "w", encoding="utf-8") as f:
        for txt, lab in zip(texts, labels):
            line = encode_example(txt, lab, feat2idx, n_min, n_max)
            f.write(line + "\n")

def save_feature_map(feat2idx: Dict[str, int], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(feat2idx, f, ensure_ascii=False)


def load_feature_map(path: str) -> Dict[str, int]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
    
def load_training_file(path: str):
    """
    파일 형식:
        <label> <sentence>
    """
    texts = []
    labels = []
    
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            parts = line.split(maxsplit=1)

            if len(parts) != 2:
                continue

            label = int(parts[0])
            sentence = parts[1]

            labels.append(label)
            texts.append(sentence)

    return texts, labels

if __name__ == "__main__":

    train_texts, train_labels = load_training_file("train.txt")

    # 1) feature index 매핑 생성
    feat2idx = build_feature_map(train_texts, n_min=2, n_max=4, min_count=1)

    # 2) 학습 파일 생성
    write_dat_file(train_texts, train_labels, feat2idx, "train.dat", n_min=2, n_max=4)

    # 3) feature map 저장 (나중에 예측할 때 재사용)
    save_feature_map(feat2idx, "feature_map.json")

    ## print(f"feature 개수: {len(feat2idx)}")
    print("train.dat 파일이 생성되었습니다.")