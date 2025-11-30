"""FastAPI application entry point for the Member Data Q&A API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from starlette.middleware.base import BaseHTTPMiddleware

from src.config import get_settings
from src.middleware.rate_limit import (
    get_daily_limit_string,
    get_rate_limit_headers,
    get_rate_limit_string,
    limiter,
    rate_limit_exceeded_handler,
)
from src.models import AnswerResponse, QuestionRequest
from src.models.health import HealthResponse
from src.services import QAService
from src.services.messages_client import MessagesClient, MessagesClientError


class RateLimitHeaderMiddleware(BaseHTTPMiddleware):
    """Middleware to add rate limit headers to /ask responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """Add rate limit headers to successful /ask responses."""
        response = await call_next(request)

        # Add rate limit headers to /ask responses (not 429 - already has headers)
        if request.url.path == "/ask" and response.status_code != 429:
            settings = get_settings()
            headers = get_rate_limit_headers(settings)
            for key, value in headers.items():
                response.headers[key] = value

        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup - pre-load settings to validate config
    _ = get_settings()
    app.state.qa_service = QAService()
    app.state.messages_client = MessagesClient()
    yield
    # Shutdown (cleanup if needed)


app = FastAPI(
    title="Member Data Question-Answering API",
    description="API for natural-language questions about member data",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Add middleware for rate limit headers on successful responses
app.add_middleware(RateLimitHeaderMiddleware)


@app.get("/")
async def root():
    """Root endpoint returning API information."""
    return {
        "name": "Member Data Question-Answering API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.post("/ask", response_model=AnswerResponse)
@limiter.limit(get_rate_limit_string)
@limiter.limit(get_daily_limit_string)
async def ask_question(request: Request, question: QuestionRequest) -> AnswerResponse:
    """Submit a natural-language question about member data.

    Args:
        request: The FastAPI request object (required for rate limiting)
        question: The question request containing the natural-language question

    Returns:
        AnswerResponse with the answer to the question

    Raises:
        HTTPException: 400 if invalid, 429 if rate limited, 503 if unavailable
    """
    # Validate question is not just whitespace
    if not question.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    try:
        qa_service: QAService = app.state.qa_service
        answer = await qa_service.answer_question(question.question)
        return AnswerResponse(answer=answer)
    except MessagesClientError:
        raise HTTPException(
            status_code=503,
            detail="Unable to access member data service. Please try again later.",
        )
    except Exception:
        # Log the error in production
        raise HTTPException(
            status_code=503,
            detail="An error occurred processing your question. Try again later.",
        )


@app.get("/ping")
async def ping():
    """Quick connectivity check."""
    return {"pong": True}


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check the health status of the service.

    Returns:
        HealthResponse with service status and external API connectivity
    """
    messages_client: MessagesClient = app.state.messages_client
    external_api_ok = await messages_client.check_connectivity()

    return HealthResponse(
        status="healthy" if external_api_ok else "unhealthy",
        external_api="connected" if external_api_ok else "disconnected",
    )
