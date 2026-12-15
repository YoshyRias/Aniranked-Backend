from fastapi import FastAPI
import models
from database import Base, engine
from routers import books, anime, user

app = FastAPI(title="myApp", description="myApp", version="1.0.0")

Base.metadata.create_all(bind=engine)
app.include_router(books.router)
app.include_router(anime.router)
app.include_router(user.router)


@app.get("/")
def root():
    return {
        "success": True,
        "status_code": 200,
        "message": "Hello World\nBesuche /docs für die API"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
