import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from utils import encrypt

import redis.asyncio as redis
from fastapi import FastAPI, Request, Depends, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.httpsredirect import HTTPSRedirectMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from config import ALLOWED_ORIGINS
from models import audit_log as log
from routers import password_router
from utils import database
from utils.database import async_session_maker

if os.getenv("DISABLE_SQLALCHEMY_LOGS", "false").lower() == "true":
    logging.getLogger("sqlalchemy.engine").disabled = True
    logging.getLogger("sqlalchemy.pool").disabled = True
    logging.getLogger("sqlalchemy").disabled = True

async def get_remote_address(request: Request) -> str:
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.client.host
    return ip

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        db_url = os.getenv("DATABASE_URL", "")
        if "sqlite" in db_url and "/" in db_url:
            db_path = db_url.split("///")[-1]
            db_dir = os.path.dirname(db_path)
            if db_dir and not os.path.exists(db_dir):
                os.makedirs(db_dir, exist_ok=True)
                logging.info(f"Created database directory: {db_dir}")
        
        logging.info("Creating database and tables...")
        await database.create_db_and_tables()
        logging.info("Database and tables created successfully!")
        
        redis_url = os.getenv("REDIS_URL")
        if redis_url:
            r = redis.from_url(redis_url, encoding="utf-8", decode_responses=True)
            await FastAPILimiter.init(r, identifier=get_remote_address)
            logging.info("Redis rate limiter initialized successfully!")
        else:
            logging.warning("REDIS_URL not found, rate limiting disabled")
        
    except Exception as e:
        logging.error(f"Error during startup: {e}")
        raise

    yield
    
    try:
        logging.info("API is shutting down...")
        await FastAPILimiter.close()
    except Exception as e:
        logging.error(f"Error during shutdown: {e}")

class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):

        ip = await get_remote_address(request)
        method = request.method
        path = request.url.path
        timestamp = datetime.now(timezone.utc)
        user_agent = request.headers.get("user-agent")
        
        secret_key = os.getenv("SECRET_KEY")
        
        logging.info(f"Audit: {method} {path} from {ip}")

        response = await call_next(request)
        
        status_code = response.status_code

        try:
            async with async_session_maker() as session:
                
                audit_entry = log.AuditLog(
                    ip=encrypt.encrypt_data(secret_key, ip),
                    method=method,
                    path=path,
                    timestamp=timestamp,
                    user_agent=user_agent,
                    status_code=status_code,
                )
                session.add(audit_entry)
                await session.commit()
                logging.info(f"Audit log saved: {method} {path} -> {status_code}")
        except Exception as e:
            logging.error(f"Error saving audit log: {e}")

        return response
    
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "connect-src 'self'; "
            "font-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        ).strip().replace("    ", " ")

        response.headers["Content-Security-Policy"] = csp
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

        for header in ["server", "x-powered-by"]:
            try:
                del response.headers[header]
            except KeyError:
                pass

        return response

app = FastAPI(
    lifespan=lifespan, 
    docs_url=None, 
    redoc_url=None,
    title="Password Manager API",
    description="Secure Password Management System"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["*"],
    
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]
)

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(AuditMiddleware)


app.add_middleware(SecurityHeadersMiddleware)


app.add_middleware(HTTPSRedirectMiddleware)

app.include_router(password_router.router, dependencies=[Depends(RateLimiter(times=10, seconds=60))])

port = int(os.environ.get("PORT", 8000))

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=port)
