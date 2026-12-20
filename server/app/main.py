from fastapi import FastAPI

# The name `app` matters: the test imports it as "from app.main import app",
# and Uvicorn will start it as "app.main:app".
app = FastAPI()


# Plain `def`, not `async def`: nothing here waits on I/O, and FastAPI runs a
# plain function in a worker thread so it never blocks the event loop.
@app.get("/health")
def health():
    return {"status": "ok"}
