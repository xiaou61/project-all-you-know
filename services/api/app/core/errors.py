from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError


class ApiError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(message)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    @app.exception_handler(ValidationError)
    async def validation_error_handler(_request: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": _validation_messages(exc.errors())},
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_error_handler(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": _validation_messages(exc.errors())},
        )


def _validation_messages(errors: list[dict]) -> list[str]:
    return [_validation_message(error) for error in errors]


def _validation_message(error: dict) -> str:
    loc = [str(item) for item in error.get("loc", []) if item != "body"]
    field = loc[-1] if loc else "字段"
    label = _FIELD_LABELS.get(field, field)
    error_type = str(error.get("type", ""))
    context = error.get("ctx") or {}

    if error_type.endswith("string_too_short"):
        minimum = context.get("min_length")
        return f"{label}至少需要 {minimum} 个字符" if minimum else f"{label}长度太短"
    if error_type.endswith("string_too_long"):
        maximum = context.get("max_length")
        return f"{label}最多允许 {maximum} 个字符" if maximum else f"{label}长度太长"
    if "email" in error_type or field == "email":
        return f"{label}格式不正确"
    if error_type.endswith("missing"):
        return f"请填写{label}"
    return f"{label}: {error.get('msg', '输入不合法')}"


_FIELD_LABELS = {
    "email": "邮箱",
    "password": "密码",
    "url": "仓库链接",
    "api_key": "API Key",
    "base_url": "Base URL",
    "model": "模型",
    "embedding_model": "Embedding 模型",
}
