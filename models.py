from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class BidStatus(str, Enum):
    PENDING = "pending"
    VIEWED = "viewed"
    SHORTLISTED = "shortlisted"
    AWARDED = "awarded"
    LOST = "lost"
    SKIPPED = "skipped"


class ProjectType(str, Enum):
    FIXED = "fixed"
    HOURLY = "hourly"


class AIModel(str, Enum):
    CLAUDE = "claude"
    OPENAI = "openai"
    OLLAMA = "ollama"


@dataclass
class Project:
    id: str
    title: str
    desc: str
    skills: list[str]
    min_budget: float
    max_budget: float
    project_type: ProjectType
    currency: str
    posted: str
    bid_count: int
    country: str
    flag: str
    verified: bool
    score: int = 0  # computed match score 0-100
    url: str = ""


@dataclass
class Bid:
    id: str
    project_title: str
    project_id: str
    amount: float
    period: int
    status: BidStatus
    when: str
    model: str
    auto: bool
    proposal: str = ""


@dataclass
class Message:
    from_me: bool
    text: str
    at: str


@dataclass
class Thread:
    id: str
    name: str
    handle: str
    flag: str
    project: str
    unread: bool
    forwarded: bool
    when: str
    preview: str
    messages: list[Message] = field(default_factory=list)


@dataclass
class ActivityItem:
    title: str
    detail: str
    when: str
    kind: str  # award | msg | bid | ai | skip | scan


@dataclass
class BidRules:
    min_budget: float = 250.0
    max_bids_per_day: int = 10
    min_client_score: int = 70
    scan_interval_minutes: int = 5
    required_keywords: list[str] = field(default_factory=lambda: ["python", "react", "automation"])
    excluded_keywords: list[str] = field(default_factory=lambda: ["logo", "crypto", "nft", "data entry"])
    project_types: list[str] = field(default_factory=lambda: ["fixed", "hourly"])
