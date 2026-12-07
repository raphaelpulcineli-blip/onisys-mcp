"""
Servidor MCP para a API Onisys (somente leitura).

Expõe as consultas da API como ferramentas que o Claude pode usar.
Credenciais ficam em variáveis de ambiente, nunca no código:

  ONISYS_USER      usuário da API Onisys (obrigatório; ONISYS_USUARIO também é aceito)
  ONISYS_TOKEN     token da API Onisys
  MCP_SECRET       senha que o Claude envia para acessar ESTE servidor
  PORT             porta (o serviço de hospedagem costuma definir sozinho)
"""

import os

import httpx
import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

BASE_URL = "https://api-clientes.onisys.com.br"
# A API Onisys exige os dois, como parâmetros na URL: ?usuario=...&token=...
# Sem o usuário ela responde 401 "Usuário/Token não informado".
USUARIO = (
    os.environ.get("ONISYS_USER") or os.environ.get("ONISYS_USUARIO") or ""
).strip()
TOKEN = os.environ["ONISYS_TOKEN"].strip()
MCP_SECRET = os.environ["MCP_SECRET"]

mcp = FastMCP("Onisys", host="0.0.0.0", stateless_http=True)


async def chamar_api(caminho: str, **params) -> dict | list | str:
    """Faz um GET na API Onisys, já com usuario e token."""
    query = {k: v for k, v in params.items() if v is not None and v != ""}
    if not USUARIO:
        return (
            "Configuração incompleta: defina a variável de ambiente ONISYS_USER "
            "com o usuário da API Onisys."
        )
    query["usuario"] = USUARIO
    query["token"] = TOKEN
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=60) as client:
        resp = await client.get(caminho, params=query)
    if resp.status_code >= 400:
        # Não devolve a URL, porque ela contém o token.
        return f"Erro {resp.status_code} da API Onisys: {resp.text[:1000]}"
    try:
        return resp.json()
    except ValueError:
        return resp.text


# ---------------------------------------------------------------- Formulários

@mcp.tool()
async def listar_formularios() -> dict | list | str:
    """Lista os formulários disponíveis para a empresa."""
    return await chamar_api("/formularios")


@mcp.tool()
async def ver_formulario(
    id: str,
    data_inicial: str | None = None,
    data_final: str | None = None,
) -> dict | list | str:
    """Mostra um formulário e as respostas dele num período.

    Datas no formato 'AAAA-MM-DD hh:mm:ss'. Sem datas, a API usa 1 dia.
    O período máximo é de 1 mês.
    """
    return await chamar_api(
        f"/formularios/{id}", initialDate=data_inicial, finalDate=data_final
    )


# ----------------------------------------------------------------- Motoristas

@mcp.tool()
async def motoristas_suspensos(
    data_inicio: str,
    data_fim: str,
    buscar_em_suspensao: bool = False,
    buscar_atualizacao: bool = False,
    retorna_desvios: bool = False,
) -> dict | list | str:
    """Lista motoristas suspensos num período de até 24 horas.

    Datas no formato 'AAAA-MM-DD hh:mm:ss'.
    """
    return await chamar_api(
        "/motoristas-suspensos",
        data_inicio=data_inicio,
        data_fim=data_fim,
        buscarEmSuspensao=int(buscar_em_suspensao),
        buscarAtualizacao=int(buscar_atualizacao),
        retornaDesvios=int(retorna_desvios),
    )


# -------------------------------------------------------------------- Desvios

@mcp.tool()
async def listar_desvios(
    data_hora_inicio: str,
    data_hora_fim: str,
    status: str | None = None,
    pagina: int = 1,
    itens_por_pagina: int = 1000,
    datas_brt: bool = True,
) -> dict | list | str:
    """Lista desvios num período de até 30 dias.

    Datas no formato 'AAAA-MM-DD hh:mm:ss'.
    status: ABERTO, PENDENTE, FINALIZADO ou DELETADO (vários separados por vírgula).
    Períodos acima de 24h são paginados: use 'pagina' para buscar as próximas.
    datas_brt=True devolve as datas no horário de Brasília.
    """
    return await chamar_api(
        "/desvios",
        data_hora_inicio=data_hora_inicio,
        data_hora_fim=data_hora_fim,
        status=status,
        pagina=pagina,
        itens_por_pagina=min(max(itens_por_pagina, 1), 20000),
        datas_brt=str(datas_brt).lower(),
    )


# ---------------------------------------------------------------- Elegibilidade

@mcp.tool()
async def elegibilidade_motorista(
    cpf: str,
    cnpj_transportadora: str | None = None,
    cnpj_embarcador: str | None = None,
) -> dict | list | str:
    """Verifica se o motorista está apto: suspensão, treinamentos e formulários.

    CPF com 11 dígitos ou formatado.
    """
    return await chamar_api(
        "/elegibilidade/motorista",
        cpf=cpf,
        cnpj_transportadora=cnpj_transportadora,
        cnpj_embarcador=cnpj_embarcador,
    )


@mcp.tool()
async def elegibilidade_veiculo(
    placa: str,
    cnpj_transportadora: str | None = None,
    cnpj_embarcador: str | None = None,
) -> dict | list | str:
    """Mostra a situação dos documentos do veículo pela placa."""
    return await chamar_api(
        "/elegibilidade/veiculo",
        placa=placa,
        cnpj_transportadora=cnpj_transportadora,
        cnpj_embarcador=cnpj_embarcador,
    )


@mcp.tool()
async def elegibilidade_completa(
    placa: str,
    cpf: str | None = None,
    cnpj_transportadora: str | None = None,
    cnpj_embarcador: str | None = None,
) -> dict | list | str:
    """Verifica motorista e veículo juntos, numa chamada só."""
    return await chamar_api(
        "/elegibilidade",
        placa=placa,
        cpf=cpf,
        cnpj_transportadora=cnpj_transportadora,
        cnpj_embarcador=cnpj_embarcador,
    )


# -------------------------------------------------------- Proteção do servidor

class ExigirSenha(BaseHTTPMiddleware):
    """Só aceita chamadas com 'Authorization: Bearer <MCP_SECRET>'."""

    async def dispatch(self, request, call_next):
        if request.headers.get("authorization") != f"Bearer {MCP_SECRET}":
            return JSONResponse({"erro": "não autorizado"}, status_code=401)
        return await call_next(request)


app = mcp.streamable_http_app()  # responde em /mcp
app.add_middleware(ExigirSenha)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
