"""Public and internal contracts for a single planning mission."""

from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from src.agent.contracts import Draft

Mode = Literal["standard", "agentic"]
Origin = Literal["replay", "live"]
Status = Literal[
    "running",
    "success",
    "clarification",
    "unsupported",
    "incomplete",
    "blocked",
    "error",
]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    prompt: str = Field(min_length=3, max_length=900)
    mode: Mode = "standard"
    origin: Origin = "replay"


class Usage(BaseModel):
    calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0
    tavily_credits: int = 0
    tavily_reserved: int = 0


class Step(BaseModel):
    label: str
    kind: Literal["tool", "model", "validation", "decision"]
    tool: str
    status: Literal["pending", "ok", "warning", "error"] = "pending"
    ms: int = 0
    summary: str = ""
    params: dict[str, str | int | float] = {}
    arguments_valid: bool = True
    source: str = ""
    alternatives: list[str] = []
    action: str = ""
    reason: str = ""


class Proof(BaseModel):
    label: str
    value: str
    status: Literal["Verified", "Unknown", "Contradicted"]
    source: str
    checked_at: str
    raw: str = ""
    detail: str = ""


class Finding(BaseModel):
    title: str
    reason: str
    url: str = ""
    status: Literal["Unknown", "Contradicted", "Verified"] = "Unknown"


class Segment(BaseModel):
    type: Literal["trajet", "activité"]
    start: str
    end: str
    cents: int = 0
    title: str = ""
    description: str = ""
    location: str = ""
    url: str = ""
    id: str = ""
    category: str = ""
    proofs: list[Proof] = []
    a: str = ""
    b: str = ""
    margin_min: int = 0
    seconds_engine: float = 0
    distance_m: float = 0


class Result(BaseModel):
    id: str
    mode: Mode
    origin: Origin
    status: Status = "running"
    message: str = ""
    model: str = ""
    recorded_at: str = ""
    time_ms: int = 0
    tool_calls: int = 0
    cache_hits: int = 0
    usage: Usage = Usage()
    recording: Literal["saved", "failed"] | None = None
    recorded_usage: Usage | None = None
    activated: bool = False
    recovered: bool = False
    trigger: str = ""
    intent: Draft | None = None
    steps: list[Step] = []
    findings: list[Finding] = []
    segments: list[Segment] = []
    total_cents: int | None = None
    calendar_url: str | None = None
    counts: dict[str, int] = {}


class Service(Protocol):
    usage: dict

    def chat(
        self,
        messages: list[dict],
        *,
        tools: list[dict] | None = None,
        response_format: dict | None = None,
        max_tokens: int = 512,
    ) -> dict: ...
    def search(self, query: str) -> dict: ...
    def extract(self, url: str) -> dict: ...


class Choice(BaseModel):
    model_config = ConfigDict(frozen=True)
    name: Literal[
        "next_page",
        "search_official",
        "extract_official",
        "alternatives",
        "solve_again",
        "stop",
    ]
    target: str
    reason: str

    @property
    def token(self) -> str:
        return self.name + "/" + self.target
