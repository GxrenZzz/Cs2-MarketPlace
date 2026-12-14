from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.errors import AppException, InvalidCredentialsError
from app.modules.skins.router import skins_router
from app.modules.users.router import users_router


app = FastAPI(debug=settings.DEBUG)

app.include_router(skins_router)
app.include_router(users_router)


@app.exception_handler(AppException)
async def app_exception_handler(
    request: Request,
    exc: AppException
):
    headers = {}

    if isinstance(exc, InvalidCredentialsError):
        headers["WWW-Authenticate"] = "Bearer"

    return JSONResponse(
        status_code=exc.code,
        content={
            "message": exc.message,
            "code": exc.code,
            "details": exc.details
        },
        headers=headers
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    errors = [
        {
            "type": error["type"],
            "loc": error["loc"],
            "msg": error["msg"]
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={"detail": errors}
    )