from fastapi import FastAPI

from app.config import Settings

settings = Settings()  # fail fast at boot if required env vars are missing

app = FastAPI(title="MoniMari API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
