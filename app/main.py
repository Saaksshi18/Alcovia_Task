
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app.schemas import ToolRequest

app = FastAPI(
    title="Alcovia AI Agent Tool Layer",
    description="Secure backend tools for the Alcovia AI assistant.",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "Alcovia Tool Layer is running",
        "status": "healthy"
    }


@app.get("/health")
def health_check():
    return {
        "ok": True,
        "status": "healthy"
    }


@app.post("/tools/{tool_name}")
def execute_tool(tool_name: str, request: ToolRequest):

    return JSONResponse(
        status_code=501,
        content={
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": f"Tool '{tool_name}' is not implemented yet."
            }
        }
    )
