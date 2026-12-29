from fastapi import Depends, FastAPI

from app.auth import get_company

app = FastAPI()


@app.get("/me")
def me(company: str = Depends(get_company)):
    return {"company": company}