from pydantic import BaseModel, ConfigDict


class EndpointStats(BaseModel):
    count: int
    p50_ms: float | None
    p95_ms: float | None
    p99_ms: float | None


class StatsResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "endpoints": {
                        "/forward": {
                            "count": 3,
                            "p50_ms": 40.0,
                            "p95_ms": 80.0,
                            "p99_ms": 90.0,
                        }
                    }
                }
            ]
        }
    )

    endpoints: dict[str, EndpointStats]
