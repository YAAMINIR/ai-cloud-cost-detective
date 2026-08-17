"""
main.py

FastAPI application entrypoint for AI Cloud Cost Detective.
Wires together: custom JWT auth, Azure CLI scanning, OpenAI cost analysis,
Azure PostgreSQL storage, and WebSocket progress streaming.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, Dict

from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

import asyncpg

import auth
import db
from ai_analyzer import AIAnalysisError, analyze_resources
from azure_scanner import AzureCLIError, list_resource_groups, list_resources
from progress import manager as progress_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai-cloud-cost-detective")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await db.init_db()
        logger.info("Database initialized.")
    except Exception as exc:
        logger.warning("Database not available at startup: %s", exc)
    yield
    await db.close_db()


app = FastAPI(title="AI Cloud Cost Detective", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Schemas ----------

class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AnalyzeRequest(BaseModel):
    resource_group: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    email: str


# ---------- Auth routes ----------

@app.post("/api/auth/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(req: SignupRequest):
    existing = await db.get_user_by_email(req.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    password_hash = auth.hash_password(req.password)
    try:
        user = await db.create_user(req.email, password_hash)
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=400, detail="Email already registered")

    token = auth.create_access_token(str(user["id"]), user["email"])
    return TokenResponse(access_token=token, email=user["email"])


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(req: LoginRequest):
    user = await db.get_user_by_email(req.email)
    if not user or not auth.verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = auth.create_access_token(str(user["id"]), user["email"])
    return TokenResponse(access_token=token, email=user["email"])


# ---------- Resource group / analysis routes ----------

@app.get("/api/resource-groups")
async def get_resource_groups(current_user: Dict[str, Any] = Depends(auth.get_current_user)):
    try:
        return {"resource_groups": list_resource_groups()}
    except AzureCLIError as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message})


async def _run_analysis(analysis_id: str, resource_group: str) -> None:
    try:
        await progress_manager.push(analysis_id, "fetching", "Fetching resource groups...")
        await asyncio.sleep(0)  # yield control

        await progress_manager.push(
            analysis_id, "scanning", f"Scanning resources in {resource_group}..."
        )
        resources = await asyncio.to_thread(list_resources, resource_group)

        await progress_manager.push(analysis_id, "analyzing", "Analyzing costs with AI...")
        result = await asyncio.to_thread(analyze_resources, resource_group, resources)

        await progress_manager.push(analysis_id, "storing", "Storing results...")
        await db.complete_analysis(
            analysis_id=analysis_id,
            resources_scanned=len(resources),
            issues_found=len(result.get("issues", [])),
            estimated_savings=result.get("estimated_savings", "$0/month"),
            analysis_result=result,
        )

        await progress_manager.push(
            analysis_id,
            "complete",
            "Analysis complete",
            extra={
                "result": result,
                "resources_scanned": len(resources),
                "issues_found": len(result.get("issues", [])),
            },
        )
    except (AzureCLIError, AIAnalysisError) as exc:
        await db.fail_analysis(analysis_id, exc.message)
        await progress_manager.push(analysis_id, "error", exc.message)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error during analysis %s", analysis_id)
        await db.fail_analysis(analysis_id, str(exc))
        await progress_manager.push(analysis_id, "error", f"Unexpected error: {exc}")


@app.post("/api/analyze", status_code=status.HTTP_202_ACCEPTED)
async def analyze(
    req: AnalyzeRequest, current_user: Dict[str, Any] = Depends(auth.get_current_user)
):
    analysis_id = await db.create_analysis(current_user["id"], req.resource_group)
    asyncio.create_task(_run_analysis(analysis_id, req.resource_group))
    return {"analysis_id": analysis_id}


@app.get("/api/history")
async def history(current_user: Dict[str, Any] = Depends(auth.get_current_user)):
    return {"analyses": await db.list_history(current_user["id"])}


@app.get("/api/analysis/{analysis_id}")
async def get_analysis(
    analysis_id: str, current_user: Dict[str, Any] = Depends(auth.get_current_user)
):
    result = await db.get_analysis(analysis_id, current_user["id"])
    if not result:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return result


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# ---------- WebSocket ----------

@app.websocket("/ws/progress/{analysis_id}")
async def ws_progress(websocket: WebSocket, analysis_id: str):
    await progress_manager.connect(analysis_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await progress_manager.disconnect(analysis_id, websocket)
