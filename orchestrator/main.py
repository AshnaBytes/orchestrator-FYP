from fastapi import FastAPI
from pydantic import BaseModel
import os
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("orchestrator")


REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))


app = FastAPI(title="INA Orchestrator")

# Define input/output schemas
class ChatInput(BaseModel):
    user_id: str
    message: str

class ChatOutput(BaseModel):
    response: str

@app.get("/")
def home():
    return {"message": "Orchestrator is running!"}

@app.post("/ina/v1/chat", response_model=ChatOutput)
def chat_endpoint(chat_input: ChatInput):
    # For now, return a dummy response
    return ChatOutput(response=f"Received: {chat_input.message}")

# src/orchestrator/main.py
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from orchestrator.lib import state_manager  # relative import

logger = logging.getLogger("orchestrator")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="INA Orchestrator")

# example schemas (if you have schemas.py, you can import from there)
class ChatInput(BaseModel):
    user_id: str
    message: str

class ChatOutput(BaseModel):
    response: str

@app.get("/")
async def root():
    return {"message": "Orchestrator is running"}

@app.get("/ping-redis")
async def ping_redis():
    ok = await state_manager.ping_redis()
    if not ok:
        raise HTTPException(status_code=503, detail="Redis not reachable")
    # quick write/read test
    test_sid = "ping-test-session"
    success = await state_manager.set_session(test_sid, {"hello": "redis"})
    if not success:
        raise HTTPException(status_code=500, detail="Failed to write to Redis")
    data = await state_manager.get_session(test_sid)
    return {"redis_ping": ok, "write_ok": success, "read_data": data}

# Example endpoint skeleton that uses session storage
@app.post("/ina/v1/chat", response_model=ChatOutput)
async def chat_endpoint(payload: ChatInput):
    try:
        session_id = f"session:{payload.user_id}"
        session = await state_manager.get_session(session_id)

        if not session:
            session = {"messages": []}

        # Append current user message
        session["messages"].append({"from": "user", "text": payload.message})

        # Mock logic for response
        reply = f"Mock reply to '{payload.message}'"
        session["messages"].append({"from": "ina", "text": reply})

        # Save back to Redis
        saved = await state_manager.set_session(session_id, session)
        if not saved:
            raise Exception("Failed to save session")

        logger.info(f"Session {session_id} updated successfully.")
        return ChatOutput(response=reply)

    except Exception as e:
        logger.exception(f"Error in chat flow for {payload.user_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error during chat flow")


# optional: close redis on shutdown
@app.on_event("shutdown")
async def shutdown_event():
    await state_manager.close_redis()

@app.get("/health")
async def health_check():
    """
    Simple health check to confirm Orchestrator and Redis connectivity.
    """
    redis_ok = await state_manager.ping_redis()
    return {"status": "ok" if redis_ok else "degraded"}

