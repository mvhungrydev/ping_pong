from fastapi import APIRouter

# An APIRouter collects routes outside the main app. main.py imports this
# variable and plugs it in with app.include_router(router).
router = APIRouter()


# Plain `def`, not `async def`: nothing here waits on I/O, and FastAPI runs a
# plain function in a worker thread so it never blocks the event loop.
@router.get("/health")
def health():
    print("health.py: Answering the health check")
    return {"status": "ok"}
