"""Telegram alert delivery (synchronous, fire-and-forget)."""
import requests


class TelegramClient:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = str(chat_id)
        self._base = f"https://api.telegram.org/bot{bot_token}"

    def _send(self, text: str, parse_mode: str = "HTML") -> bool:
        if not self.bot_token or not self.chat_id:
            return False
        try:
            r = requests.post(
                f"{self._base}/sendMessage",
                json={"chat_id": self.chat_id, "text": text, "parse_mode": parse_mode},
                timeout=10,
            )
            return r.status_code == 200
        except Exception:
            return False

    def send_bid_submitted(self, project_title: str, amount: float, currency: str = "$") -> bool:
        text = (
            f"🤖 <b>Auto-bid submitted</b>\n"
            f"📋 {project_title}\n"
            f"💰 {currency}{amount:,.0f}"
        )
        return self._send(text)

    def send_bid_awarded(self, project_title: str, amount: float, currency: str = "$") -> bool:
        text = (
            f"🏆 <b>Bid awarded!</b>\n"
            f"📋 {project_title}\n"
            f"💰 {currency}{amount:,.0f}"
        )
        return self._send(text)

    def send_new_message(self, client_name: str, project_title: str, preview: str) -> bool:
        text = (
            f"💬 <b>New message from {client_name}</b>\n"
            f"📋 {project_title}\n"
            f"{preview[:200]}"
        )
        return self._send(text)

    def send_test(self) -> bool:
        return self._send("✅ <b>Bidswala</b> — Telegram connection verified!")

    def get_me(self) -> dict:
        try:
            r = requests.get(f"{self._base}/getMe", timeout=10)
            return r.json()
        except Exception:
            return {}
