from contextlib import asynccontextmanager
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db import store
from app.api.routes import api, build_run


@asynccontextmanager
async def lifespan(app):
    store.load()
    if not store.state['runs']:
        await asyncio.to_thread(build_run, 'baseline', 'initial_baseline')
        store.save()
    yield


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:3000','http://127.0.0.1:3000'],allow_methods=['GET','POST'],allow_headers=['Content-Type'])
app.include_router(api)


@app.get('/health')
def health():
    return {'status':'ok','app':settings.app_name}
