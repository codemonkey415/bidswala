import json
import os
from pathlib import Path
from models import BidRules, AIModel

CONFIG_PATH = Path.home() / ".bidswala" / "config.json"


def _defaults() -> dict:
    return {
        "freelancer_token": "",
        "freelancer_sandbox": False,
        "ai_model": AIModel.CLAUDE.value,
        "anthropic_key": "",
        "openai_key": "",
        "ollama_model": "llama3",
        "ollama_base_url": "http://localhost:11434",
        "profile": (
            "Full-stack engineer, 8 yrs. Python/Django + React/TypeScript. "
            "Shipped 40+ SaaS products. Stripe, AWS, data pipelines. Fast weekly demos."
        ),
        "proposal_template": (
            "Write a compelling proposal under 250 words.\n"
            "- Open with something specific about THIS project\n"
            "- Show relevant experience briefly\n"
            "- Outline a clear first step\n"
            "- End with a direct question"
        ),
        "telegram_bot_token": "",
        "telegram_chat_id": "",
        "telegram_on_message": True,
        "telegram_on_award": True,
        "rules": {
            "min_budget": 250.0,
            "max_bids_per_day": 10,
            "min_client_score": 70,
            "scan_interval_minutes": 5,
            "required_keywords": ["python", "react", "automation"],
            "excluded_keywords": ["logo", "crypto", "nft", "data entry"],
            "project_types": ["fixed", "hourly"],
        },
        "auto_bid_enabled": False,
        "theme_direction": "aurora",
        "theme_mode": "light",
        "theme_density": "regular",
        "theme_accent": "#1b8a5a",
    }


class Config:
    def __init__(self):
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        self._data = _defaults()
        self.load()

    def load(self):
        if CONFIG_PATH.exists():
            try:
                saved = json.loads(CONFIG_PATH.read_text())
                self._data.update(saved)
            except Exception:
                pass

    def save(self):
        CONFIG_PATH.write_text(json.dumps(self._data, indent=2))

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value

    def get_rules(self) -> BidRules:
        r = self._data.get("rules", {})
        return BidRules(
            min_budget=r.get("min_budget", 250.0),
            max_bids_per_day=r.get("max_bids_per_day", 10),
            min_client_score=r.get("min_client_score", 70),
            scan_interval_minutes=r.get("scan_interval_minutes", 5),
            required_keywords=r.get("required_keywords", []),
            excluded_keywords=r.get("excluded_keywords", []),
            project_types=r.get("project_types", ["fixed", "hourly"]),
        )

    def set_rules(self, rules: BidRules):
        self._data["rules"] = {
            "min_budget": rules.min_budget,
            "max_bids_per_day": rules.max_bids_per_day,
            "min_client_score": rules.min_client_score,
            "scan_interval_minutes": rules.scan_interval_minutes,
            "required_keywords": rules.required_keywords,
            "excluded_keywords": rules.excluded_keywords,
            "project_types": rules.project_types,
        }
