from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from northgrove.chat import answer, render

WEB = Path(__file__).resolve().parents[2] / "web"

app = FastAPI()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


@app.post("/api/chat")
def chat(request: ChatRequest) -> dict:
    return {"reply": render(answer(request.message))}


app.mount("/", StaticFiles(directory=WEB, html=True))


def main() -> None:
    uvicorn.run(app, host="127.0.0.1", port=8080)
