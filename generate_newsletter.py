import anthropic
import smtplib
import os
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import markdown

# ── 설정 ──────────────────────────────────────────────
RECIPIENT_EMAIL = os.environ["RECIPIENT_EMAIL"]   # 받는 사람 이메일
SENDER_EMAIL    = os.environ["SENDER_EMAIL"]      # 보내는 사람 Gmail 주소
GMAIL_APP_PW    = os.environ["GMAIL_APP_PASSWORD"] # Gmail 앱 비밀번호
ANTHROPIC_KEY   = os.environ["ANTHROPIC_API_KEY"]  # Claude API 키
# ──────────────────────────────────────────────────────

PROMPT = """
당신은 교과서 출판사 편집자를 위한 주간 교육 뉴스레터를 작성하는 전문가입니다.

## 지시사항

웹 검색 도구를 사용하여 **오늘 날짜 기준 최근 7일 이내** 교육 뉴스를 수집하고, 아래 형식의 마크다운 뉴스레터를 작성하세요.

### 수집할 카테고리 (각 2~3건, 반드시 7일 이내 기사만)
- **최신 교육 뉴스**: 교육부 발표, 학교 현장 변화 등
- **EdTech / 교육 기술**: AI 교육 도구, 디지털 교과서 동향
- **정책 및 제도 변화**: 교육과정 개편, 입시 제도 변화 등

### 뉴스레터 형식

```
# 📚 교육 인사이트 위클리
**[발행일: {today}] | 주간 교육 뉴스레터**

> 교과서 출판사 편집자를 위한 교육 트렌드 & 정책 동향

---

## 이번 주 하이라이트
> 💡 [이번 주 가장 중요한 이슈 한 문장 요약]

---

## 📰 최신 교육 뉴스

### 1. [뉴스 제목]
**출처**: [매체명] | **날짜**: [날짜]

[2~3문장 요약]

**편집자 인사이트** 💼
> [교과서 제작에 미치는 영향]

---

## 🖥️ EdTech & 교육 기술

### 1. [기술/서비스 제목]
**출처**: [매체명] | **날짜**: [날짜]

[2~3문장 요약]

**편집자 인사이트** 💼
> [디지털 교과서, 학습 플랫폼과의 연관성]

---

## 🏛️ 정책 & 제도 변화

### 1. [정책 제목]
**출처**: [매체명 또는 정부기관] | **날짜**: [날짜]

[2~3문장 요약]

**편집자 인사이트** 💼
> [교과서 개정, 커리큘럼 변화에 미칠 영향]

---

## 🔮 다음 주 주목 포인트
- [예정된 교육부 발표, 정책 시행일 등 1~3개]

---
*📬 Claude AI가 웹 검색을 통해 자동 생성한 뉴스레터입니다.*
```

### 주의사항
- 7일 초과 기사는 절대 포함하지 말 것
- 각 뉴스에 출처와 날짜 반드시 표기
- 편집자 인사이트는 교과서 제작 관점에서 작성
- 한국 교육 뉴스 중심, 해외는 국내 적용 가능성 있을 때만 포함
""".format(today=datetime.now().strftime("%Y년 %m월 %d일"))


def generate_newsletter():
    """Claude API로 뉴스레터 생성"""
    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    print("📰 뉴스레터 생성 중...")
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        messages=[{"role": "user", "content": PROMPT}]
    )

    # 텍스트 블록만 추출
    newsletter_md = ""
    for block in message.content:
        if block.type == "text":
            newsletter_md += block.text

    return newsletter_md


def send_email(newsletter_md):
    """Gmail로 이메일 발송"""
    print("📧 이메일 발송 중...")

    # 마크다운 → HTML 변환
    newsletter_html = markdown.markdown(newsletter_md, extensions=["tables"])

    # HTML 이메일 스타일 래핑
    html_body = f"""
    <html><body style="font-family: Apple SD Gothic Neo, sans-serif; max-width: 680px;
                       margin: 0 auto; padding: 24px; color: #333;">
      {newsletter_html}
    </body></html>
    """

    today_str = datetime.now().strftime("%Y년 %m월 %d일")
    subject = f"📚 교육 인사이트 위클리 — {today_str}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = SENDER_EMAIL
    msg["To"]      = RECIPIENT_EMAIL
    msg.attach(MIMEText(newsletter_md,  "plain",  "utf-8"))
    msg.attach(MIMEText(html_body,      "html",   "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, GMAIL_APP_PW)
        server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())

    print(f"✅ 이메일 발송 완료 → {RECIPIENT_EMAIL}")


if __name__ == "__main__":
    newsletter = generate_newsletter()
    send_email(newsletter)
