
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.mongodb import client, test_mongodb_connection

from app.api.routes.case_routes import router as case_router
from app.api.routes.document_routes import router as document_router
from app.api.routes.activity_routes import router as activity_router
from app.api.routes.hearing_routes import router as hearing_router
from app.api.routes.dashboard_routes import router as dashboard_router
from app.api.routes.ai_routes import router as ai_router
from app.api.routes.auth_routes import router as auth_router
from app.api.routes.district_routes import router as district_router
from app.api.routes.user_routes import router as user_router
from app.api.routes.case_detail_routes import router as case_detail_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Application startup
    print("Starting NyayaDesk API...")

    mongodb_connected = test_mongodb_connection()

    if mongodb_connected:
        print("MongoDB startup check successful.")
    else:
        print("WARNING: MongoDB is currently unavailable.")

    yield

    # Application shutdown
    print("Shutting down NyayaDesk API...")

    client.close()

    print("MongoDB connection closed.")


app = FastAPI(
    title="NyayaDesk API",
    description="Departmental Legal Case Intelligence System",
    version="1.0.0",
    lifespan=lifespan
)


# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://nyayadesk-ai.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Root Endpoint
@app.get("/")
def root():
    return {
        "message": "Welcome to NyayaDesk API",
        "status": "running"
    }


# Health Check Endpoint
@app.get("/health")
def health_check():
    mongodb_connected = test_mongodb_connection()

    return {
        "status": "healthy" if mongodb_connected else "degraded",
        "application": "NyayaDesk",
        "mongodb": "connected" if mongodb_connected else "unavailable"
    }


# API Router Registration
app.include_router(case_router, prefix="/api/v1")
app.include_router(document_router, prefix="/api/v1")
app.include_router(activity_router, prefix="/api/v1")
app.include_router(hearing_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")

# AI routes already contain their own /api/v1/ai prefix
app.include_router(ai_router)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(district_router)
app.include_router(user_router)
app.include_router(case_detail_router)
