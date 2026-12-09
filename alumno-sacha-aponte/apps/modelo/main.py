from contextlib import asynccontextmanager
import json
import os
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server import MCPServer
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from pistas import preparar


MODELO_DIR = Path(__file__).resolve().parent
pipeline = joblib.load(MODELO_DIR / "modelo.joblib")
metricas = json.loads((MODELO_DIR / "metricas.json").read_text(encoding="utf-8"))
servidor_mcp = MCPServer(
    name="compras",
    description="Herramientas de búsqueda y predicción del proyecto de compras",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with servidor_mcp.session_manager.run():
        yield


class PrediccionInput(BaseModel):
    cantidad: int = Field(ge=1, le=100000, description="Número de unidades compradas")
    proveedor: str = Field(min_length=1, max_length=100, description="Nombre del proveedor")
    categoria: str = Field(min_length=1, max_length=100, description="Categoría de la compra")
    estado: str = Field(min_length=1, max_length=100, description="Estado de la compra")


app = FastAPI(title="API del modelo de compras", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://web-omega-six-v7c2vgocas.vercel.app"],
    allow_origin_regex=r"https?://localhost(:[0-9]+)?",
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/info")
def info():
    return metricas


@app.post("/predict")
def predict(datos: PrediccionInput):
    tabla = pd.DataFrame([datos.model_dump()])
    importe = float(pipeline.predict(preparar(tabla))[0])
    return {
        "prediccion_eur": round(importe, 2),
        "error_medio_eur": metricas["error_modelo_mae_eur"],
        "origen_datos": metricas["origen_datos"],
        "advertencia": metricas["advertencia"],
    }


class PideToken(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/mcp"):
            token = os.getenv("MCP_TOKEN")
            if not token:
                return JSONResponse(
                    {"error": "El servidor no tiene token"},
                    status_code=500,
                )
            autorizacion = request.headers.get("authorization", "")
            if autorizacion != f"Bearer {token}":
                return JSONResponse(
                    {"error": "Token invalido"},
                    status_code=401,
                )
        return await call_next(request)


app.add_middleware(PideToken)

@servidor_mcp.tool(
    name="buscar_compras",
    description=(
        "Busca compras por proveedor, categoría, tipo de pedido o centro. "
        "Devuelve hasta 50 filas sin CIF ni Comprador."
    ),
)
def buscar_compras(
    proveedor: str = "",
    categoria: str = "",
    cod_categoria: str = "",
    tipo_pedido: str = "",
    cod_centro: str = "",
    centro: str = "",
    importe_minimo: float = 0,
    importe_maximo: float = 100000,
) -> dict:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_ANON_KEY")
    tabla = os.getenv("SUPABASE_TABLE", "compras")
    if not url or not key:
        return {
            "error": "Faltan SUPABASE_URL y SUPABASE_ANON_KEY",
            "filas": [],
        }
    if importe_minimo > importe_maximo:
        raise ValueError("importe_minimo no puede superar importe_maximo")

    import httpx

    cabeceras = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
    }
    parametros = {
        "select": (
            "uuid,Fecha_contable,Tipo_pedido,Importe,Cod_categoria,"
            "Descripcion_categoria,Cod_centro,Centro,Proveedor"
        ),
        "limit": "50",
        "and": f"(Importe.gte.{importe_minimo},Importe.lte.{importe_maximo})",
    }
    if proveedor:
        parametros["Proveedor"] = f"ilike.*{proveedor}*"
    if categoria:
        parametros["Descripcion_categoria"] = f"ilike.*{categoria}*"
    if cod_categoria:
        parametros["Cod_categoria"] = f"eq.{cod_categoria}"
    if tipo_pedido:
        parametros["Tipo_pedido"] = f"ilike.*{tipo_pedido}*"
    if cod_centro:
        parametros["Cod_centro"] = f"eq.{cod_centro}"
    if centro:
        parametros["Centro"] = f"ilike.*{centro}*"

    with httpx.Client(timeout=30) as cliente:
        respuesta = cliente.get(
            f"{url.rstrip('/')}/rest/v1/{tabla}",
            headers=cabeceras,
            params={**parametros, "importe_eur": f"gte.{importe_minimo}"},
        )
        respuesta.raise_for_status()
        filas = respuesta.json()
    return {"filas": filas[:50]}


@servidor_mcp.tool(
    name="predecir_importe",
    description="Devuelve una predicción sintética para probar el modelo; no usar en compras reales.",
)
def predecir_importe(
    cantidad: int,
    proveedor: str,
    categoria: str,
    estado: str,
) -> dict:
    tabla = pd.DataFrame([{
        "cantidad": cantidad,
        "proveedor": proveedor,
        "categoria": categoria,
        "estado": estado,
    }])
    importe = float(pipeline.predict(preparar(tabla))[0])
    return {
        "prediccion_eur": round(importe, 2),
        "error_medio_eur": metricas["error_modelo_mae_eur"],
        "origen_datos": metricas["origen_datos"],
        "advertencia": metricas["advertencia"],
    }


app_mcp = servidor_mcp.streamable_http_app(
    streamable_http_path="/",
)
app.mount("/mcp", app_mcp)
