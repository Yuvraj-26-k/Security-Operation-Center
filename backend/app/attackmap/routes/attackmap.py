import asyncio

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.attackmap.engines.attack_generator import generate_attack
from app.security.security import authenticate_websocket, get_current_user

router = APIRouter(prefix="/attackmap", tags=["Attack Map"])


@router.get("/live", dependencies=[Depends(get_current_user)])
def live_attack():
    return generate_attack()


@router.websocket("/ws")
async def websocket_attack_map(websocket: WebSocket):
    lifetime = await authenticate_websocket(websocket)
    if lifetime is None:
        return
    try:
        async with asyncio.timeout(lifetime):
            while True:
                await websocket.send_json(generate_attack())
                await asyncio.sleep(1)
    except TimeoutError:
        await websocket.close(code=1008)
    except WebSocketDisconnect:
        pass
