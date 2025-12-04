import re
import json
import subprocess
import os
from collections import defaultdict
from typing import List, Dict, Tuple
from .classifier_trainer_generator import preprocess, char_ngrams, encode_example

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FEATURE_MAP_PATH = os.path.join(BASE_DIR, "feature_map.json")

MODEL_PATH = os.path.join(BASE_DIR, "model")
CLASSIFY_EXE = os.path.join(BASE_DIR, "svm_multiclass_classify.exe")


def load_feature_map(path: str) -> Dict[str, int]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def make_input_dat(text: str, feat2idx: Dict[str, int], path: str, n_min: int = 2, n_max: int = 4):
    line = encode_example(text, 1, feat2idx, n_min=n_min, n_max=n_max)
    with open(path, "w", encoding="utf-8") as f:
        f.write(line + "\n")


def run_classifier(input_path: str, model_path: str, output_path: str):
    cmd = [CLASSIFY_EXE, input_path, model_path, output_path]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)


def read_prediction_label(path: str) -> int:
    with open(path, "r", encoding="utf-8") as f:
        line = f.readline().strip()

    if not line:
        raise ValueError("prediction 파일이 비어 있습니다.")

    first_token = line.split()[0]
    return int(first_token)

def classifier(input: str) -> int:
    
    feat2idx = load_feature_map(FEATURE_MAP_PATH)
    input_dat_path = os.path.join(BASE_DIR, "input.dat")
    prediction_path = os.path.join(BASE_DIR, "prediction")

    make_input_dat(input, feat2idx, input_dat_path, n_min=2, n_max=4)

    run_classifier(input_dat_path, MODEL_PATH, prediction_path)

    label = read_prediction_label(prediction_path)

    return label

if __name__ == "__main__":
    user_text = input("자연어 명령을 입력하세요: ").strip()

    label = classifier(user_text)

    print(f"예측 클래스: {label}")

