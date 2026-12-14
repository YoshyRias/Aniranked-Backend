from fastapi import APIRouter, HTTPException
from fastapi.params import Depends
from pydantic import BaseModel, field_validator, Field, ConfigDict
from fastapi_restful.cbv import cbv
from sqlalchemy.orm import Session
from routers.base import BaseAPI

router = APIRouter(
    prefix="/books",
    tags=["books"]
)


@cbv(router)
class Books(BaseAPI):
#db : Session = Depends(get_db)
    @router.get("/")
    def get_likes(self):
        return []

    @router.get("/{book_id}")
    def get_book_by_id(self, book_id: int):
        return []

    @router.post("/")
    def create_book(self):
        return []

    @router.delete("/")
    def delete_book(self):
        return []

