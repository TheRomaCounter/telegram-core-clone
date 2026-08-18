import os
import json
import shutil
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app import database, models, schemas

UPLOAD_DIR = "static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                continue

manager = ConnectionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with database.engine.begin() as conn:
        await conn.run_sync(database.Base.metadata.create_all)
    yield

app = FastAPI(title="Telegram Core Clone API", version="1.0.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.post("/register", response_model=schemas.UserResponse)
async def register_user(user_in: schemas.UserCreate, db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(select(models.User).filter(models.User.username == user_in.username))
    db_user = result.scalars().first()
    if db_user:
        return db_user
    
    db_user = models.User(username=user_in.username)
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user

@app.get("/messages", response_model=list[schemas.MessageResponse])
async def get_messages(db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(
        select(models.Message)
        .order_by(models.Message.created_at.asc())
    )
    messages = result.scalars().all()
    
    response = []
    for msg in messages:
        user_res = await db.execute(select(models.User).filter(models.User.id == msg.sender_id))
        user = user_res.scalars().first()
        username = user.username if user else "Unknown"
        response.append({
            "id": msg.id,
            "sender_id": msg.sender_id,
            "username": username,
            "content": msg.content,
            "is_file": msg.is_file,
            "created_at": msg.created_at
        })
    return response

@app.post("/upload")
async def upload_file(sender_id: int, file: UploadFile = File(...), db: AsyncSession = Depends(database.get_db)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    file_url = f"http://localhost:8000/static/uploads/{file.filename}"
    
    db_msg = models.Message(sender_id=sender_id, content=file_url, is_file=True)
    db.add(db_msg)
    await db.commit()
    
    user_res = await db.execute(select(models.User).filter(models.User.id == sender_id))
    user = user_res.scalars().first()
    username = user.username if user else "Unknown"
    
    ws_payload = {
        "sender_id": sender_id,
        "username": username,
        "content": file_url,
        "is_file": True
    }
    await manager.broadcast(json.dumps(ws_payload))
    return {"url": file_url}

@app.websocket("/ws/{sender_id}")
async def websocket_endpoint(websocket: WebSocket, sender_id: int, db: AsyncSession = Depends(database.get_db)):
    await manager.connect(websocket)
    user_res = await db.execute(select(models.User).filter(models.User.id == sender_id))
    user = user_res.scalars().first()
    username = user.username if user else "Unknown"
    
    try:
        while True:
            data = await websocket.receive_text()
            
            async with database.async_session() as session:
                db_msg = models.Message(sender_id=sender_id, content=data, is_file=False)
                session.add(db_msg)
                await session.commit()
            
            ws_payload = {
                "sender_id": sender_id,
                "username": username,
                "content": data,
                "is_file": False
            }
            await manager.broadcast(json.dumps(ws_payload))
    except WebSocketDisconnect:
        manager.disconnect(websocket)
