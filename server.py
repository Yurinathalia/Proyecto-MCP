"""
Servidor MCP que expone herramientas para consultar un microservicio REST.
Basado en la plantilla de herramientas matematicas (antigravity-mcp),
adaptado para hacer consultas HTTP a un servicio externo.

Herramientas:
  - consultar_usuario: obtiene el detalle de un usuario por id
  - consultar_posts_usuario: obtiene los posts/publicaciones de un usuario

Transporte configurable via .env: 'sse', 'streamable-http' o 'stdio'.
"""

import os
import sys
from typing import Optional

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# ------------------------------------------------------------------
# Configuracion desde .env
# ------------------------------------------------------------------
load_dotenv()

TRANSPORT = os.getenv("TRANSPORT", "streamable-http")
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

API_BASE_URL = os.getenv("API_BASE_URL", "https://jsonplaceholder.typicode.com").rstrip("/")
USUARIOS_ENDPOINT = os.getenv("USUARIOS_ENDPOINT", "/users")
POSTS_ENDPOINT = os.getenv("POSTS_ENDPOINT", "/posts")
AUTH_TOKEN = os.getenv("AUTH_TOKEN", "").strip()

# ------------------------------------------------------------------
# Instancia del servidor MCP
# ------------------------------------------------------------------
mcp = FastMCP(
    name="consulta-tools",
    host=HOST,
    port=PORT,
)


def _headers() -> dict:
    """Arma los headers HTTP, incluyendo Authorization si hay token."""
    headers = {"Accept": "application/json"}
    if AUTH_TOKEN:
        headers["Authorization"] = f"Bearer {AUTH_TOKEN}"
    return headers


async def _get(url: str, params: Optional[dict] = None) -> dict:
    """Hace un GET al microservicio y normaliza los errores."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, headers=_headers(), params=params)
            resp.raise_for_status()
            return {"error": False, "data": resp.json()}
        except httpx.HTTPStatusError as exc:
            return {
                "error": True,
                "status_code": exc.response.status_code,
                "detalle": exc.response.text,
            }
        except httpx.RequestError as exc:
            return {
                "error": True,
                "detalle": f"No se pudo conectar con el microservicio: {exc}",
            }


# ------------------------------------------------------------------
# Herramientas MCP
# ------------------------------------------------------------------

@mcp.tool()
async def consultar_usuario(usuario_id: int) -> dict:
    """
    Consulta el detalle de un usuario en el microservicio por su id.

    Args:
        usuario_id: id numerico del usuario a consultar.

    Returns:
        dict con los datos del usuario, o un dict de error si no existe
        o si la consulta falla.
    """
    url = f"{API_BASE_URL}{USUARIOS_ENDPOINT}/{usuario_id}"
    return await _get(url)


@mcp.tool()
async def consultar_posts_usuario(usuario_id: int) -> dict:
    """
    Consulta los posts/publicaciones asociados a un usuario.

    Args:
        usuario_id: id numerico del usuario dueno de los posts.

    Returns:
        dict con la lista de posts del usuario, o un dict de error si falla.
    """
    url = f"{API_BASE_URL}{POSTS_ENDPOINT}"
    params = {"userId": usuario_id}
    return await _get(url, params=params)


# ------------------------------------------------------------------
# Arranque del servidor segun el transporte configurado
# ------------------------------------------------------------------
def main() -> None:
    print(f"Transporte: {TRANSPORT}")
    print(f"Microservicio: {API_BASE_URL}")

    if TRANSPORT == "stdio":
        mcp.run(transport="stdio")
    elif TRANSPORT == "sse":
        print(f"Escuchando en http://{HOST}:{PORT}/sse")
        mcp.run(transport="sse")
    elif TRANSPORT == "streamable-http":
        print(f"Escuchando en http://{HOST}:{PORT}/mcp")
        mcp.run(transport="streamable-http")
    else:
        print(f"Transporte no soportado: {TRANSPORT}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
