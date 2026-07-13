from fastapi import FastAPI

app = FastAPI(title="MoniMari API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
