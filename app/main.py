from __future__ import annotations
import logging
from contextlib import asynccontextmanager
import app.pydantic_compat  # noqa: F401  # apply ForwardRef shim before FastAPI imports pydantic
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from dms.config import settings
from dms.message_store import MessageStore
from dms.placeholders import PlaceholderProvider
from dms.renderer import Renderer
from dms.driver import MatrixDriver
from dms.rrfb import rrfb_client
from . import routes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.message_store = MessageStore(settings.matrix_width, settings.matrix_height)
    app.state.placeholder_provider = PlaceholderProvider()
    app.state.renderer = Renderer(settings.matrix_width, settings.matrix_height)
    app.state.driver = MatrixDriver(settings.matrix_width, settings.matrix_height, settings.brightness)
    app.state.rrfb_client = rrfb_client
    logger.info("DMS components initialized")
    yield
    logger.info("Shutting down DMS app")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Raspberry Pi DMS API",
        version="0.1.0",
        description="API for controlling 64x32 LED matrix with Sense HAT placeholders",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(routes.router)
    return app


app = create_app()
