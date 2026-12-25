from pydantic import BaseModel


class EndpointStats(BaseModel):
    count: int
    p50_ms: float | None
    p95_ms: float | None
    p99_ms: float | None


class StatsResponse(BaseModel):
    endpoints: dict[str, EndpointStats]
