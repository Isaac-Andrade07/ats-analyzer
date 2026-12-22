from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .routers import analises, auth, conta, pagamentos

CABECALHOS_SEGURANCA = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
CSP_API = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


class LimiteCorpo:
    """Recusa requisições com corpo maior que o permitido antes de lê-las inteiras."""

    def __init__(self, app, maximo: int):
        self.app, self.maximo = app, maximo

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        tamanho = dict(scope.get("headers") or []).get(b"content-length")
        if tamanho and tamanho.isdigit() and int(tamanho) > self.maximo:
            resposta = JSONResponse({"detail": "Arquivo ou requisição grande demais."}, status_code=413)
            return await resposta(scope, receive, send)
        recebido = 0

        async def receber_limitado():
            nonlocal recebido
            mensagem = await receive()
            if mensagem["type"] == "http.request":
                recebido += len(mensagem.get("body", b""))
                if recebido > self.maximo:
                    raise ValueError("corpo grande demais")
            return mensagem

        try:
            await self.app(scope, receber_limitado, send)
        except ValueError as erro:
            if str(erro) != "corpo grande demais":
                raise
            resposta = JSONResponse({"detail": "Arquivo ou requisição grande demais."}, status_code=413)
            await resposta(scope, receive, send)


docs = settings.docs_publicas
app = FastAPI(
    title="ATS Analyzer",
    version="1.0.0",
    docs_url="/docs" if docs else None,
    redoc_url=None,
    openapi_url="/openapi.json" if docs else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origens,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)


@app.middleware("http")
async def cabecalhos(request: Request, call_next):
    resposta = await call_next(request)
    resposta.headers.update(CABECALHOS_SEGURANCA)
    if request.url.path.startswith("/api/"):
        resposta.headers["Content-Security-Policy"] = CSP_API
        resposta.headers["Cache-Control"] = "no-store"
    return resposta


app.include_router(auth.router)
app.include_router(analises.router)
app.include_router(conta.router)
app.include_router(pagamentos.router)


@app.get("/api/saude")
def saude():
    return {"status": "ok"}


app = LimiteCorpo(app, settings.max_corpo_bytes)  # type: ignore[assignment]
