
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from app.auth import authenticate, AuthError
from app import tools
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

    
    available_tools = {
    "list_students": tools.tool_list_students,
    "get_roadmap": tools.tool_get_roadmap,
    "list_sessions": tools.tool_list_sessions,
    "get_progress": tools.tool_get_progress,
    "search_faqs": tools.tool_search_faqs,
    "reschedule_session": tools.tool_reschedule_session,
    "escalate_to_coach": tools.tool_escalate_to_coach,
    "log_feedback": tools.tool_log_feedback,
}
    
    if tool_name not in available_tools:
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": f"Unknown tool: {tool_name}"
            }
        }

    try:
        
        caller = authenticate(
            request.caller_id,
            request.role
        )

        
        result = available_tools[tool_name](
            caller,
            request.args
        )

        
        return {
            "ok": True,
            "data": result
        }

    except AuthError as error:
        return {
            "ok": False,
            "error": {
                "code": error.code,
                "message": error.message
            }
        }
