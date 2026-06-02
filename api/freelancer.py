"""Freelancer.com REST API v1 client."""
import requests
from typing import Optional
from models import Project, ProjectType

LIVE_BASE = "https://www.freelancer.com/api"
SANDBOX_BASE = "https://www.freelancer-sandbox.com/api"


class FreelancerClient:
    def __init__(self, token: str, sandbox: bool = False):
        self.token = token
        self.base = SANDBOX_BASE if sandbox else LIVE_BASE
        self.session = requests.Session()
        self.session.headers.update({
            "freelancer-oauth-v1": token,
            "Content-Type": "application/json",
        })

    def _get(self, path: str, params: dict = None) -> dict:
        r = self.session.get(f"{self.base}{path}", params=params, timeout=15)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, data: dict) -> dict:
        r = self.session.post(f"{self.base}{path}", json=data, timeout=15)
        r.raise_for_status()
        return r.json()

    def get_self(self) -> dict:
        return self._get("/users/0.1/self/")

    def search_projects(
        self,
        query: str = "",
        project_types: list[str] = None,
        min_budget: float = 0,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Project]:
        params = {
            "query": query,
            "limit": limit,
            "offset": offset,
            "job_details": True,
            "full_description": True,
            "compact": False,
            "active_only": True,
        }
        if project_types:
            # "fixed" -> "fixed-price", "hourly" -> "hourly"
            types = []
            for t in project_types:
                if t == "fixed":
                    types.append("fixed-price")
                else:
                    types.append(t)
            params["project_types[]"] = types

        data = self._get("/projects/0.1/projects/active/", params)
        result = data.get("result", {})
        raw_projects = result.get("projects", [])

        projects = []
        for p in raw_projects:
            budget = p.get("budget", {})
            min_b = budget.get("minimum", 0) or 0
            max_b = budget.get("maximum", 0) or min_b

            if min_b < min_budget:
                continue

            jobs = p.get("jobs", []) or []
            skills = [j.get("name", "") for j in jobs if j.get("name")]

            location = p.get("location", {}) or {}
            country = (location.get("country", {}) or {}).get("name", "Unknown")

            proj = Project(
                id=str(p.get("id", "")),
                title=p.get("title", ""),
                desc=p.get("description", ""),
                skills=skills,
                min_budget=min_b,
                max_budget=max_b,
                project_type=ProjectType.HOURLY if p.get("type") == "hourly" else ProjectType.FIXED,
                currency=p.get("currency", {}).get("sign", "$") if p.get("currency") else "$",
                posted="recently",
                bid_count=p.get("bid_stats", {}).get("bid_count", 0),
                country=country,
                flag="",
                verified=bool(p.get("client_has_deposit", False)),
                url=f"https://www.freelancer.com/projects/{p.get('seo_url', p.get('id', ''))}",
            )
            projects.append(proj)

        return projects

    def submit_bid(
        self,
        project_id: str,
        amount: float,
        period: int,
        description: str,
        milestone_percentage: int = 100,
    ) -> dict:
        payload = {
            "project_id": int(project_id),
            "amount": amount,
            "period": period,
            "description": description,
            "milestone_percentage": milestone_percentage,
        }
        return self._post("/projects/0.1/bids/", payload)

    def get_my_bids(self, limit: int = 50) -> list[dict]:
        data = self._get("/projects/0.1/bids/", {"limit": limit, "compact": False})
        return data.get("result", {}).get("bids", [])

    def get_messages(self, bid_id: str) -> list[dict]:
        data = self._get(f"/messages/0.1/threads/", {"context_id": bid_id, "context_type": "bid"})
        return data.get("result", {}).get("messages", [])
