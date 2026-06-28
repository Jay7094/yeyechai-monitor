import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
import os
import sys

URL = "https://myship.7-11.com.tw/general/detail/GM2512190485866"
TARGET_SPEC = "30g"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    )
}


def check_stock():
    resp = requests.get(URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # 方法一：掃所有 button
    for btn in soup.find_all("button"):
        text = btn.get_text(strip=True)
        if TARGET_SPEC in text:
            if btn.has_attr("disabled") or "無庫存" in text:
                return False, text
            return True, text

    # 方法二：掃規格 class（備用）
    for item in soup.select(".spec-item, .sku-item, [class*='spec'], [class*='sku']"):
        text = item.get_text(strip=True)
        if TARGET_SPEC in text:
            classes = " ".join(item.get("class", []))
            if item.has_attr("disabled") or "無庫存" in text or "disabled" in classes:
                return False, text
            return True, text

    return None, "找不到對應規格，頁面結構可能已變更"


def send_email(subject, body):
    sender   = os.environ["GMAIL_USER"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    # 支援多個收件人，用逗號分隔
    receivers = [r.strip() for r in os.environ.get("NOTIFY_EMAIL", sender).split(",")]

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"]    = sender
    msg["To"]      = ", ".join(receivers)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, receivers, msg.as_string())
    print(f"✅ Email 已送出！收件人：{', '.join(receivers)}")


if __name__ == "__main__":
    in_stock, detail = check_stock()

    if in_stock is True:
        print(f"🎉 有庫存了！規格：{detail}")
        send_email(
            subject="🟢 野要擦 30g 鋁罐 補貨通知！",
            body=(
                f"野要擦 30g 鋁罐 現在有庫存了，快去買！\n\n"
                f"規格資訊：{detail}\n\n"
                f"立即購買：{URL}\n\n"
                f"--- 由 GitHub Actions 自動監控 ---"
            ),
        )
        sys.exit(0)
    elif in_stock is False:
        print(f"⏳ 仍無庫存：{detail}")
        sys.exit(0)
    else:
        print(f"⚠️ 警告：{detail}")
        sys.exit(1)
