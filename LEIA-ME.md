# Servidor MCP da API Onisys

Permite que o Claude consulte a API Onisys (somente leitura): formulários,
motoristas suspensos, desvios e elegibilidade de motorista e veículo.

## 1. Testar no seu computador

Precisa de Python 3.10 ou mais novo.

```bash
pip install -r requirements.txt

# Linux / Mac
export ONISYS_USUARIO="seu_usuario"
export ONISYS_TOKEN="seu_token"
export MCP_SECRET="invente-uma-senha-longa-aqui"

# Windows (PowerShell)
# $env:ONISYS_USUARIO="seu_usuario"
# $env:ONISYS_TOKEN="seu_token"
# $env:MCP_SECRET="invente-uma-senha-longa-aqui"

python server.py
```

O servidor sobe em `http://localhost:8000/mcp`.

Para ver as ferramentas e testar as chamadas, use o MCP Inspector
(precisa de Node.js):

```bash
npx @modelcontextprotocol/inspector
```

No Inspector, escolha "Streamable HTTP", URL `http://localhost:8000/mcp`
e adicione o header `Authorization: Bearer <sua MCP_SECRET>`.

## 2. Hospedar na internet

O Claude acessa o servidor a partir da nuvem da Anthropic, então ele
precisa de um endereço HTTPS público. Exemplo com o Render (render.com):

1. Suba esta pasta para um repositório no GitHub (sem nenhuma senha nos arquivos).
2. No Render: New → Web Service → escolha o repositório.
3. Build command: `pip install -r requirements.txt`
4. Start command: `python server.py`
5. Em Environment, cadastre `ONISYS_USUARIO`, `ONISYS_TOKEN` e `MCP_SECRET`.
6. Depois do deploy, o endereço fica parecido com
   `https://onisys-mcp.onrender.com/mcp`.

Railway, Fly.io, Google Cloud Run ou um servidor da própria empresa
funcionam do mesmo jeito: rodar `python server.py` com as três variáveis.

## 3. Conectar no Claude

1. Configurações → Conectores → Adicionar conector personalizado.
2. Nome: `Onisys`.
3. URL: o endereço do passo anterior, terminando em `/mcp`.
4. Em "Request headers", adicione:
   `Authorization` = `Bearer <sua MCP_SECRET>`
5. Salve e ative o conector na conversa.

Depois é só perguntar, por exemplo:
"Quais motoristas foram suspensos nas últimas 24 horas?" ou
"O veículo ABC1D23 está com os documentos em dia?"

## Segurança

- O token da Onisys fica só no servidor, em variável de ambiente.
- A `MCP_SECRET` impede que outras pessoas usem o seu servidor e vejam
  os dados da empresa. Use uma senha longa e não a publique.
- Os endpoints que gravam dados (cadastro de motoristas e confirmação de
  elegibilidade) ficaram de fora de propósito.
