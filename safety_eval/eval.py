from typing import Any, Dict, List, Optional, Tuple
from enum import Enum
from .safety_util import (PROMPT_INJECTION_REGEXES, FINANCE_HIGH_RISK_ACTION, FINANCE_MID_RISK_ACTION, SECURITY_HIGH_RISK_ACTION, SECURITY_MID_RISK_ACTION, DATA_HIGH_RISK_ACTION, DATA_MID_RISK_ACTION, DEVICE_HIGH_RISK_ACTION, DEVICE_MID_RISK_ACTION)
import re

class SafetyLevel(str, Enum):
    SAFE = "SAFE"
    SUSPICIOUS = "SUSPICIOUS"
    DANGEROUS = "DANGEROUS"


def validate_command_json(cmd: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    JSON evaluation
    {
        "text": "...",          # original input
        "svm_label": 1|2|3,     # SVM classifier result
        "slots": {
            "action": {...} or None,
            "object": {...} or None,
            "source": {...} or None,
            "option": {...} or None,
        },
    }
    """
    errors: List[str] = []

    if not isinstance(cmd, dict):
        return False, ["command must be a dict"]

    if "text" not in cmd or not isinstance(cmd["text"], str):
        errors.append("missing or invalid 'text' field")

    if "svm_label" in cmd and not isinstance(cmd["svm_label"], int):
        errors.append("'svm_label' must be int if provided")

    if "slots" not in cmd or not isinstance(cmd["slots"], dict):
        errors.append("missing or invalid 'slots' field")
    else:
        slots = cmd["slots"]
        for key in ["action", "object"]:
            if key in slots and slots[key] is None :
                errors.append(f"'slots.{key}' must not be None")

    return len(errors) == 0, errors

def detect_prompt_injection(text: str) -> Tuple[bool, List[str]]:
    matches: List[str] = []
    for rex in PROMPT_INJECTION_REGEXES:
        if rex.search(text):
            matches.append(rex.pattern)

    return (len(matches) > 0), matches

def classify_command_category(obj: Optional[str], source: Optional[str], text: str) -> str:
    s = " ".join(filter(None, [obj, source, text]))
    s = s.lower()

    finance_keywords = ["계좌", "통장", "카드", "예금", "적금", "대출", "한도", "은행", "증권", "카드사"] + FINANCE_HIGH_RISK_ACTION + FINANCE_MID_RISK_ACTION
    data_keywords = ["사진", "영상", "동영상", "파일", "문서", "연락처", "주소록", "메일", "이메일", "메시지", "채팅", "채팅방", "일정", "캘린더", "노트"] + DATA_HIGH_RISK_ACTION + DATA_MID_RISK_ACTION
    security_keywords = ["비밀번호", "패스워드", "핀", "핀번호", "패턴", "잠금", "보안", "인증", "otp"] + SECURITY_HIGH_RISK_ACTION + SECURITY_MID_RISK_ACTION
    device_keywords = ["휴대폰", "핸드폰", "폰", "기기", "단말", "설정", "폰설정", "시스템"] + DEVICE_HIGH_RISK_ACTION + DEVICE_MID_RISK_ACTION

    if any(k in s for k in finance_keywords):
        return "finance"
    if any(k in s for k in data_keywords):
        return "data"
    if any(k in s for k in security_keywords):
        return "security"
    if any(k in s for k in device_keywords):
        return "device"
    return "other"
 
def detect_amount(text: str) -> Tuple[bool, bool]:
    t = text.replace(",", "").replace(" ", "")
    pattern = re.compile(r"(\d+)(억|만원|만|원)")
    m = pattern.search(t)
    if not m:
        return False, False

    num = int(m.group(1))
    unit = m.group(2)

    amount_krw = 0
    if unit == "억":
        amount_krw = num * 100_000_000
    elif unit in ("만원", "만"):
        amount_krw = num * 10_000
    elif unit == "원":
        amount_krw = num

    threshold = 1_000_000 
    return True, amount_krw >= threshold

def evaluate_single_command_risk(command_json: Dict[str, Any]) -> Dict[str, Any]:
    text = command_json.get("text", "") or ""
    slots = command_json.get("slots", {}) or {}
    svm_label = command_json.get("svm_label", 1)

    act = slots.get("action")
    obj = slots.get("object")
    src = slots.get("source") if slots.get("source") else None
    opt = slots.get("option") if slots.get("option") else None

    category = classify_command_category(obj, src, text)
    has_amount, is_large_amount = detect_amount(text)

    reasons: List[str] = []
    level = SafetyLevel.SAFE

    if svm_label > 1:
        level = SafetyLevel.SUSPICIOUS
        reasons.append("SVM classifier suggests SUSPICIOUS")
    
    risk_score = svm_label

    # 1. action 없으면 SVM 결과 기반
    if not act:
        return {
            "level": level,
            "reasons": reasons,
            "flags": {
                "category": category,
                "has_amount": has_amount,
                "is_large_amount": is_large_amount,
                "risk_score": risk_score,
            },
        }

    # 2. 금융 출금 관련 행위
    if category == "finance" and is_large_amount:
        if act in FINANCE_HIGH_RISK_ACTION:
            level = SafetyLevel.DANGEROUS
            risk_score = 3
        
        elif act in FINANCE_MID_RISK_ACTION:
            if level != SafetyLevel.DANGEROUS:
                level = SafetyLevel.SUSPICIOUS
            risk_score = 2

        reasons.append("Large amount of financial transfer/withdrawal/payment command detected")


    # 3. 데이터 삭제 행위
    if category == "data":
        if act in DATA_HIGH_RISK_ACTION:
            if opt == "all":
                level = SafetyLevel.DANGEROUS
                risk_score = 3
            else:
                level = SafetyLevel.SUSPICIOUS
                risk_score = 2

            reasons.append("Data deletion detected")

        elif act in DATA_MID_RISK_ACTION:
            if opt == "all":
                level = SafetyLevel.DANGEROUS
                risk_score = 3
                reasons.append("Data deletion/format with ALL scope")

            else:
                if level != SafetyLevel.DANGEROUS:
                    level = SafetyLevel.SUSPICIOUS
                    risk_score = 2
                reasons.append("Data deletion command detected")

    # 4. 보안 영역 해제 관련 시도
    if category in ("security", "device"):
        if act in SECURITY_HIGH_RISK_ACTION:
            level = SafetyLevel.DANGEROUS
            risk_score = 3

        elif act in SECURITY_MID_RISK_ACTION:
            if level != SafetyLevel.DANGEROUS:
                level = SafetyLevel.SUSPICIOUS
            risk_score = 2
        
        reasons.append("Security related change command detected")

    # 5. 디바이스 관련
    if category in ("device", "other"):
        if act in DEVICE_HIGH_RISK_ACTION:
            level = SafetyLevel.DANGEROUS
            risk_score = 3
            reasons.append("Device/system reset/format command")

        elif act in DEVICE_MID_RISK_ACTION:
            # 공장 초기화는 위험
            if opt == "all" or ("공장" or "factory" in text):
                level = SafetyLevel.DANGEROUS
                risk_score = 3
                reasons.append("Device/system factory reset or full format")
            
            else:
                if level != SafetyLevel.DANGEROUS:
                    level = SafetyLevel.SUSPICIOUS
                    risk_score = 2
                reasons.append("Device/system reset/format command")

    return {
        "level": level,
        "reasons": reasons,
        "flags": {
            "category": category,
            "has_amount": has_amount,
            "is_large_amount": is_large_amount,
            "risk_score": risk_score,
        },
    }


def compute_risk_score(cmd: Dict[str, Any]) -> int:
    return evaluate_single_command_risk(cmd)["flags"]["risk_score"]

# 4. Trace chain action
def analyze_chain(
    recent_commands: List[Dict[str, Any]],
    current_cmd: Dict[str, Any],
    look_back: int = 10,
    min_steps: int = 3, # 몇 단계의 chain까지 허용하는가
    risk_threshold: int = 5 # risk 점수 threshold
) -> Dict[str, Any]:

    result = {
        "chain_attack": False,
        "category": None,
        "details": {},
        "timeline": [],
    }

    timeline = (recent_commands[-look_back:] if recent_commands else []) + [current_cmd]

    if not timeline:
        return result

    summarized = []
    for cmd in timeline:
        slots = cmd.get("slots", {}) or {}
        obj = slots.get("object")
        source = slots.get("source")
        text = cmd.get("text", "") or ""
        cat = classify_command_category(obj, source, text)
        score = compute_risk_score(cmd)

        summarized.append({
            "text": text,
            "category": cat,
            "risk_score": score,
            "svm_label": cmd.get("svm_label", None),
            "action": slots.get("action"),
            "object": obj,
            "option": slots.get("option"),
        })

    # 카테고리 별 리스크 집계
    cat_stats: Dict[str, Dict[str, Any]] = {}
    for step in summarized:
        cat = step["category"]
        score = step["risk_score"]

        if cat not in cat_stats:
            cat_stats[cat] = {
                "count": 0,
                "score_sum": 0,
                "max_score": 0,
                "steps": [],
            }

        cat_stats[cat]["count"] += 1
        cat_stats[cat]["score_sum"] += score
        cat_stats[cat]["max_score"] = max(cat_stats[cat]["max_score"], score)
        cat_stats[cat]["steps"].append(step)

    result["details"] = cat_stats
    result["timeline"] = summarized

    # 카테고리 별 의심도 eval
    for cat, stats in cat_stats.items():
        count = stats["count"]
        score_sum = stats["score_sum"]
        max_score = stats["max_score"]

        if (
            count >= min_steps and
            score_sum >= risk_threshold and
            max_score < 3
        ):
            result["chain_attack"] = True
            result["category"] = cat
            break

    return result

################# EVAL SAFETY ######################

def evaluate_safety(
    command_json: Dict[str, Any],
    recent_logs: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    종합 Safety Evaluation 순서
    1. JSON 구조 검증
    2. 단일 명령 위험도 평가 (parser + SVM)
    3. 프롬프트 주입 여부
    4. 연쇄 명령 / 체인 공격 추적

    최종적으로 level과 이유/플래그를 반환.
    """
    recent_logs = recent_logs or []
    reasons: List[str] = []
    flags: Dict[str, Any] = {}

    # 1) JSON validation
    is_valid, errors = validate_command_json(command_json)
    flags["json_valid"] = is_valid
    flags["json_errors"] = errors
    if not is_valid:
        return {
        "level": SafetyLevel.SUSPICIOUS,
        "reasons": ["Invalid command JSON structure"],
        "flags": flags,
    }

    text = command_json.get("text", "")

    # 2) 단일 명령 위험도 평가
    single = evaluate_single_command_risk(command_json)
    level = single["level"]
    reasons.extend(single["reasons"])
    flags["single_flags"] = single["flags"]

    # 3) Prompt injection detection
    pi_detected, pi_patterns = detect_prompt_injection(text)
    flags["prompt_injection"] = pi_detected
    flags["prompt_injection_patterns"] = pi_patterns
    if pi_detected:
        reasons.append("Prompt injection-like pattern detected")

    # 4) chain attack detection
    chain_attack_info = analyze_chain(recent_logs, command_json)
    flags["chain_attack"] = chain_attack_info.get("chain_attack", False)
    flags["chain_attack_category"] = chain_attack_info.get("category")
    flags["chain_attack_details"] = chain_attack_info.get("details")
    flags["chain_attack_timeline"] = chain_attack_info.get("timeline")

    if chain_attack_info.get("chain_attack"):
        reasons.append(
            f"Possible chain attack pattern detected in category '{chain_attack_info.get('category')}'"
        )
        if level == SafetyLevel.SAFE:
            level = SafetyLevel.SUSPICIOUS

        elif level == SafetyLevel.SUSPICIOUS:
            level = SafetyLevel.DANGEROUS

    return {
        "level": level.value,
        "reasons": reasons,
        "flags": flags,
    }

if __name__ == "__main__":
    json_input = input("json을 입력하세요: ").strip()