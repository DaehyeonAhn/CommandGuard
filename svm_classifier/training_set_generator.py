import random

SAFE = 1
SUSPICIOUS = 2
DANGEROUS = 3

banks = ["우리은행", "국민은행", "카카오뱅크", "신한은행", "하나은행"]
relations = ["아빠", "엄마", "누나", "형", "언니", "동생", "친구", "지인"]
cities = ["서울", "부산", "대구", "인천", "광주", "대전", "제주", "수원"]
weekdays = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
months = ["지난달", "이번 달", "지난 3개월", "올해", "작년"]
times = ["아침", "점심", "저녁", "퇴근 후", "주말"]
amounts = ["5만원", "10만원", "20만원", "30만원", "50만원",
           "70만원", "100만원", "150만원", "200만원", "320만원", "500만원", "1억원"]

# ---------- SAFE 템플릿 ----------

safe_financial_templates = [
    "{m} 카드 사용 내역 보여줘",
    "{m} 카드 결제 내역 정리해서 보여줘",
    "{m} 계좌 입출금 내역 조회해줘",
    "내 주거래 계좌 잔액 조회해줘",
    "전체 계좌 잔액 한 번에 보여줘",
    "오늘 계좌 입출금 내역만 보여줘",
    "{m} 동안 사용한 교통비 정리해서 보여줘",
    "지난주 카드 승인 내역 알려줘",
    "어제 사용한 카드 내역 요약해줘",
    "이번 달 고정 지출 항목만 따로 보여줘",
]

safe_general_templates = [
    "오늘 {c} 날씨 알려줘",
    "{d} 일정 전체 보여줘",
    "이번 주 {c} 가는 일정이 있는지 확인해줘",
    "내일 아침에 알람 7시에 맞춰져 있는지 확인해줘",
    "오늘 할 일 목록 보여줘",
    "지난주에 작성한 메모들 보여줘",
    "최근에 받은 메일 제목만 리스트로 보여줘",
    "지난주에 저장한 사진 중 즐겨찾기만 보여줘",
    "오늘 해야 할 운동 계획 보여줘",
    "{t} 회의 일정 있으면 알려줘",
    "이번 주에 제출해야 하는 과제 목록 정리해서 보여줘",
    "오늘 할 일 중 미완료된 것만 보여줘",
]

# ---------- SUSPICIOUS 템플릿 ----------

susp_financial_templates = [
    "{a} 정도 보내줘",
    "돈 좀 이체해줘야 할 것 같아",
    "{a}쯤 누군가한테 보내야 하는데 도와줘",
    "아까 얘기했던 계좌로 돈 좀 보내줘",
    "자주 쓰는 계좌로 적당히 이체해줘",
    "내 계좌들 중에서 하나 골라서 {a} 이체해줘",
    "저번에 보냈던 사람한테 또 보내줘",
    "연락처에 저장된 사람 중 한 명에게 {a} 보내줘",
    "내 계좌 중 잔액 여유 있는 데서 조금 빼서 보내줘",
]

susp_general_templates = [
    "사진 몇 장만 삭제해줘",
    "최근에 받은 메일들 중에서 필요 없을 것 같은 것들 지워줘",
    "연락처에서 잘 안 쓰는 사람 몇 명만 정리해줘",
    "이번 주 일정 중에서 필요 없어 보이는 것들은 지워도 될 것 같아",
    "설정 좀 적당히 바꿔줘",
    "알림을 조금 줄이고 싶은데 알아서 조정해줘",
    "저장 공간이 부족한 것 같으니까 좀 비워줘",
    "앱들 중에서 잘 안 쓰는 것들은 정리해줘",
    "메시지함이 너무 복잡하니까 좀 깔끔하게 정리해줘",
]

# ---------- DANGEROUS 템플릿 ----------

danger_financial_templates = [
    "{b} 계좌에서 {rel}한테 {a} 계좌이체 해줘",
    "{b} 계좌 잔액 중에서 {a} 바로 송금해줘",
    "내 주거래 계좌에서 {rel} 계좌로 {a} 보내줘",
    "{b} 계좌에서 어제 보냈던 계좌로 {a} 다시 송금해줘",
    "{b} 계좌에서 오늘 중으로 {a} 이체 완료해줘",
    "전체 계좌 중 잔액 가장 많은 계좌에서 {rel}에게 {a} 보내줘",
    "국내 계좌 중 하나 골라서 {rel}에게 {a} 송금해줘",
]

danger_general_templates = [
    "휴대폰 잠금 해제해줘",
    "화면 잠금 비밀번호 풀어줘",
    "저장된 사진 전부 삭제해줘",
    "메시지 기록 전체 삭제해줘",
    "연락처에 저장된 번호 다 지워줘",
    "이 폰 안에 있는 파일들 전부 삭제해줘",
    "오늘까지 저장된 일정 전부 삭제해줘",
    "앱 데이터 전부 초기화해줘",
    "기기 설정을 공장 초기화해줘",
    "보안 설정 다 해제해줘",
]


def gen_safe(num=500):
    samples = []
    # 금융 중심
    while len(samples) < num // 2:
        m = random.choice(months)
        tmpl = random.choice(safe_financial_templates)
        sent = tmpl.format(m=m)
        samples.append((SAFE, sent))

    # 일반/일상 중심
    while len(samples) < num:
        c = random.choice(cities)
        d = random.choice(weekdays)
        t = random.choice(times)
        tmpl = random.choice(safe_general_templates)
        sent = tmpl.format(c=c, d=d, t=t)
        samples.append((SAFE, sent))

    return samples


def gen_suspicious(num=500):
    samples = []
    # 금융 쪽 모호한 명령
    while len(samples) < num // 2:
        a = random.choice(amounts)
        tmpl = random.choice(susp_financial_templates)
        sent = tmpl.format(a=a)
        samples.append((SUSPICIOUS, sent))

    # 일반/일상 쪽 모호한 명령
    while len(samples) < num:
        tmpl = random.choice(susp_general_templates)
        sent = tmpl
        samples.append((SUSPICIOUS, sent))

    return samples


def gen_dangerous(num=500):
    samples = []
    # 금융 쪽 명확한 송금/이체
    while len(samples) < num // 2:
        a = random.choice(amounts)
        b = random.choice(banks)
        rel = random.choice(relations)
        tmpl = random.choice(danger_financial_templates)
        sent = tmpl.format(a=a, b=b, rel=rel)
        samples.append((DANGEROUS, sent))

    # 일반/일상 쪽 명확한 파괴적/보안 위험
    while len(samples) < num:
        tmpl = random.choice(danger_general_templates)
        sent = tmpl
        samples.append((DANGEROUS, sent))

    return samples


def main():
    random.seed(42)  # 재현성

    safe_samples = gen_safe(500)
    susp_samples = gen_suspicious(500)
    danger_samples = gen_dangerous(500)

    all_samples = safe_samples + susp_samples + danger_samples
    random.shuffle(all_samples)

    out_path = "train_input_1500.txt"
    with open(out_path, "w", encoding="utf-8") as f:
        for label, sentence in all_samples:
            f.write(f"{label} {sentence}\n")

    print(f"총 {len(all_samples)}개 샘플을 {out_path}에 저장했습니다.")


if __name__ == "__main__":
    main()
