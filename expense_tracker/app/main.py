# app/main.py
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from app.routers import auth, budgets, dashboard, expenses, summaries
from fastapi.responses import RedirectResponse

app = FastAPI(title="Expense Tracker API", version="0.1.0")
app.include_router(auth.router)
app.include_router(budgets.router)
app.include_router(expenses.router)
app.include_router(summaries.router)
app.include_router(dashboard.router)


@app.exception_handler(status.HTTP_401_UNAUTHORIZED)
async def unauthorized_handler(request: Request, exc: HTTPException):
    if request.url.path.startswith("/dashboard") and "HX-Request" not in request.headers:
        return RedirectResponse(url="/dashboard/login", status_code=status.HTTP_303_SEE_OTHER)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard", status_code=307)