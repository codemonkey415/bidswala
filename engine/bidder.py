"""Auto-bid engine: generate proposal then submit."""
import threading
from datetime import date
from models import Project, Bid, BidStatus, AIModel
from api.ai import generate_proposal
from api.freelancer import FreelancerClient
from api.telegram import TelegramClient


class BidEngine:
    def __init__(self, config):
        self.config = config
        self._today_count = 0
        self._today_date = date.today()
        self._lock = threading.Lock()

    def _reset_if_new_day(self):
        today = date.today()
        if today != self._today_date:
            self._today_date = today
            self._today_count = 0

    @property
    def today_bids(self) -> int:
        self._reset_if_new_day()
        return self._today_count

    def can_bid(self) -> bool:
        rules = self.config.get_rules()
        self._reset_if_new_day()
        return self._today_count < rules.max_bids_per_day

    def auto_bid(
        self,
        project: Project,
        on_token: callable = None,
        on_done: callable = None,
        on_error: callable = None,
    ):
        """Run in a background thread: generate proposal → submit → notify."""
        def _run():
            try:
                if not self.can_bid():
                    if on_error:
                        on_error("Daily bid limit reached")
                    return

                # Generate proposal
                full_proposal = ""
                model = AIModel(self.config.get("ai_model", AIModel.CLAUDE.value))
                cfg = {
                    "anthropic_key": self.config.get("anthropic_key", ""),
                    "openai_key": self.config.get("openai_key", ""),
                    "ollama_base_url": self.config.get("ollama_base_url", ""),
                    "ollama_model": self.config.get("ollama_model", "llama3"),
                }
                for token in generate_proposal(
                    project,
                    self.config.get("profile", ""),
                    self.config.get("proposal_template", ""),
                    model,
                    cfg,
                ):
                    full_proposal += token
                    if on_token:
                        on_token(token)

                # Submit bid
                fl = FreelancerClient(
                    self.config.get("freelancer_token", ""),
                    self.config.get("freelancer_sandbox", False),
                )
                rules = self.config.get_rules()
                amount = (project.min_budget + project.max_budget) / 2
                period = 30 if project.project_type.value == "hourly" else 14

                fl.submit_bid(project.id, amount, period, full_proposal)

                with self._lock:
                    self._today_count += 1

                bid = Bid(
                    id=f"auto_{project.id}",
                    project_title=project.title,
                    project_id=project.id,
                    amount=amount,
                    period=period,
                    status=BidStatus.PENDING,
                    when="just now",
                    model=model.value,
                    auto=True,
                    proposal=full_proposal,
                )

                # Telegram notification
                tg = TelegramClient(
                    self.config.get("telegram_bot_token", ""),
                    self.config.get("telegram_chat_id", ""),
                )
                if self.config.get("telegram_on_message", True):
                    tg.send_bid_submitted(project.title, amount, project.currency)

                if on_done:
                    on_done(bid)

            except Exception as e:
                if on_error:
                    on_error(str(e))

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        return t

    def manual_bid(
        self,
        project: Project,
        amount: float,
        period: int,
        proposal: str,
        model_name: str,
        on_done: callable = None,
        on_error: callable = None,
    ):
        def _run():
            try:
                fl = FreelancerClient(
                    self.config.get("freelancer_token", ""),
                    self.config.get("freelancer_sandbox", False),
                )
                fl.submit_bid(project.id, amount, period, proposal)

                with self._lock:
                    self._today_count += 1

                bid = Bid(
                    id=f"manual_{project.id}",
                    project_title=project.title,
                    project_id=project.id,
                    amount=amount,
                    period=period,
                    status=BidStatus.PENDING,
                    when="just now",
                    model=model_name,
                    auto=False,
                    proposal=proposal,
                )

                tg = TelegramClient(
                    self.config.get("telegram_bot_token", ""),
                    self.config.get("telegram_chat_id", ""),
                )
                if self.config.get("telegram_on_message", True):
                    tg.send_bid_submitted(project.title, amount, project.currency)

                if on_done:
                    on_done(bid)

            except Exception as e:
                if on_error:
                    on_error(str(e))

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        return t
