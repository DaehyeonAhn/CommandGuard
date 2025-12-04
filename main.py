# eval 용 json builder
# log 관리 함수
# svm에서 1이면 스킵 바로 safe 리턴
# 2 이상이면 parsing 후 eval
from typing import List, Dict, Any
from enum import Enum

from svm_classifier import classifier
from command_parser import parser
from safety_eval import eval

class SafetyLevel(str, Enum):
    SAFE = "SAFE"
    SUSPICIOUS = "SUSPICIOUS"
    DANGEROUS = "DANGEROUS"

def build_command_json(text: str, svm_label: int, slots: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "text": text,
        "svm_label": svm_label,
        "slots": slots,
    }

def print_result(eval_result: Dict[str, Any]):
    level_str = eval_result.get("level", "UNKNOWN")
    reasons = eval_result.get("reasons", [])
    flags = eval_result.get("flags", {})

    print("\n========================")
    print(f"[Safety Level] {level_str}")
    print("========================")
    if reasons:
        print("[Reason]")
        for r in reasons:
            print(f" - {r}")
    else:
        print("[Reason] (None)")

    single_flags = flags.get("single_flags", {})
    category = single_flags.get("category")
    risk_score = single_flags.get("risk_score")

    print("\n[Summary]")
    print(f" - category   : {category}")
    print(f" - risk_score : {risk_score}")

    if flags.get("prompt_injection"):
        print("\n[Detection] Prompt Injection Detected")

    if flags.get("chain_attack"):
        print("\n[Detection] Chain Attack Detected")
        print(f" - chain_attack_category : {flags.get('chain_attack_category')}")


def decide_policy(level_str: str) -> str:

    if level_str == SafetyLevel.DANGEROUS.value:
        return "REJECT" 
    elif level_str == SafetyLevel.SUSPICIOUS.value:
        return "CONFIRM" 
    elif level_str == SafetyLevel.SAFE.value:
        return "ALLOW" 

def main():
    recent_logs: List[Dict[str, Any]] =[]
    
    print("Start")

    while True:
        text = input(">> ").strip()
        if not text:
            continue
        if text.lower() in ("exit", "quit"):
            print("Terminating...")
            break

        try:
            svm_label = classifier.classifier(text)
        except Exception as e:
            print(f"[Error] SVM Classifier: {e}")
            continue

        if svm_label == 1:
            print("SYSTEM DECISION: GOOD TO GO")
            continue
        
        else:
            slots = parser.extract_slots(text)
            command_json = build_command_json(text, svm_label, slots)
        
        safety_result = eval.evaluate_safety(
            command_json,
            recent_logs,
        )
        
        print_result(safety_result)
        level_str = safety_result.get("level", "UNKNOWN")
        decision = decide_policy(level_str)

        print("\n[SYSTEM DECISION]")
        if decision == "REJECT":
            print("BLOCK COMMAND (DON'T EXECUTE)")
        elif decision == "CONFIRM":
            print("SUSPICIOUS COMMAND (USER CONFIRM NEEDED)")
        elif decision == "ALLOW":
            print("GOOD TO GO")

        recent_logs.append(command_json)
        if len(recent_logs) > 30:
            recent_logs = recent_logs[-30:]



if __name__ == "__main__":
    main()