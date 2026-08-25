"""
Cliente de prueba para verificar el servidor MCP de consulta al microservicio
(Streamable HTTP). Lee la configuracion desde .env (o usa
http://127.0.0.1:8000 por defecto).

Nota: distintas versiones del SDK 'mcp' devuelven 2 o 3 valores desde
streamable_http_client (algunas incluyen un id de sesion adicional).
Este cliente se adapta automaticamente a ambos casos.
"""

import asyncio
import os
import sys

from dotenv import load_dotenv
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

DEFAULT_HOST = os.getenv("HOST", "127.0.0.1")
DEFAULT_PORT = os.getenv("PORT", "8000")
DEFAULT_URL = f"http://{DEFAULT_HOST}:{DEFAULT_PORT}"


async def run_client_tests(base_url: str = DEFAULT_URL) -> bool:
    """Ejecuta pruebas sobre las herramientas de consulta al microservicio."""
    mcp_endpoint = f"{base_url.rstrip('/')}/mcp"
    print(f"\nConectando al servidor MCP en {mcp_endpoint}...")

    try:
        async with streamable_http_client(mcp_endpoint) as streams:
            # Compatibilidad: algunas versiones devuelven (read, write)
            # y otras (read, write, session_id_callback_o_similar).
            read_stream, write_stream = streams[0], streams[1]

            async with ClientSession(read_stream, write_stream) as session:
                # 1. Handshake de inicializacion
                print("Realizando handshake de inicializacion...")
                init_result = await session.initialize()
                print(
                    f"Inicializado con exito: Servidor={init_result.serverInfo.name} "
                    f"(v{init_result.serverInfo.version})"
                )

                # 2. Listar herramientas disponibles
                print("\nListando herramientas disponibles en el servidor...")
                tools_response = await session.list_tools()
                print(f"Total de herramientas encontradas: {len(tools_response.tools)}")
                for tool in tools_response.tools:
                    print(f"  - {tool.name}: {tool.description}")

                print("\nEjecutando pruebas sobre las herramientas de consulta...")

                # 3. Probar consultar_usuario
                print("\n1) Probando 'consultar_usuario' (usuario_id=1)...")
                user_res = await session.call_tool("consultar_usuario", {"usuario_id": 1})
                print(f"   Resultado: {user_res.content[0].text if user_res.content else user_res}")

                # 4. Probar consultar_posts_usuario
                print("\n2) Probando 'consultar_posts_usuario' (usuario_id=1)...")
                posts_res = await session.call_tool("consultar_posts_usuario", {"usuario_id": 1})
                print(f"   Resultado: {posts_res.content[0].text if posts_res.content else posts_res}")

                print("\nTodas las pruebas finalizaron con exito!")
                return True

    except Exception as exc:
        print(f"\nError durante la ejecucion de las pruebas: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return False


def main() -> None:
    server_url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    success = asyncio.run(run_client_tests(server_url))
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
