from fastapi import APIRouter, HTTPException
from fastapi.params import Depends
from pydantic import BaseModel, field_validator, Field, ConfigDict
from fastapi_restful.cbv import cbv
from sqlalchemy.orm import Session
from routers.base import BaseAPI

router = APIRouter(
    prefix="/loans",
    tags=["loans"]
)





@cbv(router)
class Loans(BaseAPI):
# db : Session = Depends(get_db)
    @router.get("/")
    def get_loans(self):
        return []

    @router.post("/")
    def create_loan(self):
        return []

    @router.patch("/")
    def update_loan(self):
        return []

    @router.delete("/")
    def delete_loan(self):
        return []






