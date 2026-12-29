import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app import db
from app.auth import get_company
from app.fx import FXError, get_rate

app = FastAPI()
db.init_db()


class ConvertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Decimal = Field(gt=0, max_digits=15, decimal_places=4)
    source: str = Field(pattern=r"^[A-Z]{3}$")
    target: str = Field(default="EUR", pattern=r"^[A-Z]{3}$")
    date: dt.date | None = None

    @field_validator("source", "target", mode="before")
    @classmethod
    def uppercase(cls, value):
        return value.upper() if isinstance(value, str) else value

    @field_validator("date")
    @classmethod
    def not_in_future(cls, value):
        if value and value > dt.datetime.now(dt.timezone.utc).date():
            raise ValueError("date cannot be in the future")
        return value


async def raw_body(request: Request) -> bytes:
    return await request.body()


def fail(company, status, code, **data):
    row = db.save_record(company, status="FAILED", error_code=code, **data)
    return JSONResponse(
        status_code=status,
        content={"error": code, "execution_id": row["execution_id"]},
    )


@app.get("/me")
def me(company: str = Depends(get_company)):
    return {"company": company}


@app.post("/convert")
def convert(company: str = Depends(get_company), body: bytes = Depends(raw_body)):
    # Validated here, not by FastAPI, so bad requests get logged too
    try:
        req = ConvertRequest.model_validate_json(body)
    except ValidationError:
        return fail(company, 422, "INVALID_REQUEST",
                    raw_request=body[:1000].decode(errors="replace"))

    data = {"amount": req.amount, "source": req.source,
            "target": req.target, "requested_date": req.date}
    try:
        rate, rate_date = get_rate(req.source, req.target, req.date)
        result = (req.amount * rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
    except FXError as e:
        return fail(company, e.status, e.code, **data)
    except Exception:
        return fail(company, 500, "INTERNAL_ERROR", **data)

    # If saving fails, this raises and no unaudited result is returned
    return db.save_record(company, status="SUCCESS", rate=rate,
                          rate_date=rate_date, result=result, **data)

@app.get("/audit")
def audit(company: str = Depends(get_company), limit: int = Query(50, ge=1, le=100)):
    return db.get_records(company, limit)