from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.auth import authenticate, AuthError
from app import tools, data_store
from app.schemas import ToolRequest


TOOL_METADATA = [
    {
        "name": "list_students",
        "description": "List students accessible to the caller, optionally filtered by name.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"}
            },
            "required": [],
            "additionalProperties": False
        }
    },
    {
        "name": "get_roadmap",
        "description": "Get the learning roadmap for a student.",
        "input_schema": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"}
            },
            "required": ["student_id"],
            "additionalProperties": False
        }
    },
    {
        "name": "list_sessions",
        "description": "List a student's upcoming or past sessions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": ["upcoming", "past"]
                }
            },
            "required": ["student_id"],
            "additionalProperties": False
        }
    },
    {
        "name": "get_progress",
        "description": "Retrieve a student's progress logs, optionally filtered by date range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "from": {"type": "string", "format": "date"},
                "to": {"type": "string", "format": "date"}
            },
            "required": ["student_id"],
            "additionalProperties": False
        }
    },
    {
        "name": "search_faqs",
        "description": "Search frequently asked questions relevant to the caller's role.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"}
            },
            "required": ["query"],
            "additionalProperties": False
        }
    },
    {
        "name": "reschedule_session",
        "description": "Reschedule an eligible session, subject to scheduling policies.",
        "input_schema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "new_datetime": {"type": "string", "format": "date-time"}
            },
            "required": ["session_id", "new_datetime"],
            "additionalProperties": False
        }
    },
    {
        "name": "escalate_to_coach",
        "description": "Create an escalation task for the student's assigned coach.",
        "input_schema": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "reason": {"type": "string"},
                "summary": {"type": "string"}
            },
            "required": ["student_id", "reason", "summary"],
            "additionalProperties": False
        }
    },
    {
        "name": "log_feedback",
        "description": "Record feedback submitted by an authorized caller.",
        "input_schema": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "text": {"type": "string"}
            },
            "required": ["student_id", "text"],
            "additionalProperties": False
        }
    }
]


app = FastAPI(
    title="Alcovia AI Agent Tool Layer",
    description="Secure backend tools for the Alcovia AI assistant.",
    version="1.0.0"
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    errors = exc.errors()

    message = "Invalid request."

    if errors:
        first_error = errors[0]
        location = " -> ".join(
            str(item) for item in first_error["loc"]
        )
        message = f"Invalid value at {location}."

    return JSONResponse(
        status_code=400,
        content={
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": message
            }
        }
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

@app.get("/tools")
def get_tools():
    return {"tools": TOOL_METADATA}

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
    
@app.post("/reset")
def reset_application():
    data_store.reset_data()
    data_store.clear_action_log()
    return {
        "ok": True,
        "message": "Application data and action log reset successfully."
    }