from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as api_router
from app.api.agent import router as agent_router
from app.mcp.server import mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Genie API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(agent_router)


@app.get("/")
def health():
    return {"status": "ok", "service": "twiggy-genie"}


# Mount at "/" at the bottom so FastMCP's internal "/mcp" route is exposed at exact "/mcp"
app.mount("/", mcp.streamable_http_app())