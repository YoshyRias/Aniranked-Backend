from fastapi import FastAPI, UploadFile
from pydantic import ValidationError
from fastapi.exceptions import RequestValidationError
from fastapi import Request
from starlette import status
from starlette.responses import JSONResponse


from database import engine
import models
from routers import books, loans

app = FastAPI(title="myApp", description="myApp", version="1.0.0")

app.include_router(books.router)
app.include_router(loans.router)


app.get("/")
def root():
    return {
        "success": True,
        "status_code": 200,
        "message": "Hello World\nBesuche /docs für die API"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
