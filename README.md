# Arquitetura
https://excalidraw.com/#room=153fb0b0612dbc5d3f49,xat1QAM7Fgn7LVvxk0Ss6Q

# Secure Password Share

Implementação de referência para o desafio do `README` original, usando:
- Backend: `Python + FastAPI`
- Frontend: `ReactJS + Vite`
- Persistência local: `SQLite` (para desenvolvimento local)
- Arquitetura alvo de produção: `AWS Serverless`

A proposta de arquitetura está em https://excalidraw.com/#room=153fb0b0612dbc5d3f49,xat1QAM7Fgn7LVvxk0Ss6Q

## Acesso em produção

- Frontend (S3 Website):
  - `http://kaiquenoronha-secure-password-share-web-us-east-2.s3-website.us-east-2.amazonaws.com`
- API base (API Gateway):
  - `https://ot5xrpk51j.execute-api.us-east-2.amazonaws.com`
- Healthcheck:
  - `https://ot5xrpk51j.execute-api.us-east-2.amazonaws.com/health`

Exemplos rápidos:

```bash
curl https://ot5xrpk51j.execute-api.us-east-2.amazonaws.com/health
```

Criar segredo:

```bash
curl -X POST https://ot5xrpk51j.execute-api.us-east-2.amazonaws.com/api/secrets \
  -H "Content-Type: application/json" \
  -d '{"password":"MinhaSenha#2026","max_views":2,"ttl_days":1,"ttl_extra_hours":0}'
```

Visualizar segredo (substituir TOKEN):

```bash
curl https://ot5xrpk51j.execute-api.us-east-2.amazonaws.com/api/secrets/TOKEN
```

## Funcionalidades implementadas

1. Usuário pode:
- digitar uma senha manualmente, ou
- gerar senha aleatória por política de complexidade (tamanho, letras, números, símbolos).

2. Usuário define:
- quantidade máxima de visualizações (`max_views`)
- validade em tempo (`ttl_days` + `ttl_extra_hours`, com suporte a `ttl_seconds`)

3. Sistema gera URL única:
- formato: `/view/{token}`
- token com entropia alta

4. Senha expira e deixa de ser acessível:
- ao atingir limite de views
- ou ao passar o prazo de validade
- senha é removida da base nesses cenários

## Estrutura do projeto

```text
.
├── api
│   ├── app
│   │   ├── config.py
│   │   ├── logging_config.py
│   │   ├── main.py
│   │   ├── password_generator.py
│   │   ├── repository.py
│   │   ├── factories/
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── use_cases.py
│   │   └── repositories/
│   ├── tests
│   │   ├── test_api.py
│   │   ├── test_password_generator.py
│   │   ├── test_repository_routing.py
│   │   ├── test_schemas.py
│   │   └── test_security.py
│   ├── mypy.ini
│   └── requirements.txt
├── web
│   ├── src
│   │   ├── api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── styles.css
│   │   └── timeFormat.js
│   ├── tests
│   │   └── smoke.test.mjs
│   ├── index.html
│   └── package.json
├── infra
│   └── template.yaml
└── docs
    ├── architecture.md
    └── apresentacao_sistema.md
```

## Como rodar localmente

## 1) API

```bash
cd api
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows PowerShell
pip install -r requirements.txt

# Opcional: criar chave Fernet para criptografia local
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

export SECRET_ENCRYPTION_KEY="<chave-gerada>"  # Linux/macOS
# set SECRET_ENCRYPTION_KEY=<chave-gerada>      # Windows CMD
# $env:SECRET_ENCRYPTION_KEY="<chave-gerada>"  # PowerShell

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Alternância de storage:
- `STORAGE_BACKEND=sqlite` para ambiente local (usa `DATABASE_PATH`)
- `STORAGE_BACKEND=dynamodb` para AWS (usa `SECRETS_TABLE` e `AWS_REGION`)
- `SECRET_ENCRYPTION_KEY_SSM_PARAM` (AWS): nome do parâmetro SecureString no SSM com a chave Fernet

Windows PowerShell (recomendado):

```powershell
cd C:\Users\kaiqu\apply_for_jobs\api
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
$env:SECRET_ENCRYPTION_KEY="COLE_A_CHAVE_AQUI"
$env:STORAGE_BACKEND="sqlite"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Healthcheck:

```bash
curl http://localhost:8000/health
```

## 2) Web

```bash
cd web
npm install
npm run dev
```

Aplicação web:
- `http://localhost:5173`

## 3) Rodar testes da API

No diretório `api`:

```bash
pytest -q
```

Você deve ver os testes de:
- limite de visualizações
- expiração por tempo
- geração de senha conforme política

## 4) Rodar testes do Web

No diretório `web`:

```bash
npm test
```

## API (resumo)

## POST `/api/secrets`

Cria um segredo com senha manual ou gerada.

Exemplo com geração:

```json
{
  "generate": {
    "length": 16,
    "include_uppercase": true,
    "include_lowercase": true,
    "include_digits": true,
    "include_symbols": true
  },
  "max_views": 2,
  "ttl_days": 1,
  "ttl_extra_hours": 0
}
```

Exemplo com senha manual:

```json
{
  "password": "MinhaSenha#2026",
  "max_views": 2,
  "ttl_days": 1,
  "ttl_extra_hours": 0
}
```

Retorno:

```json
{
  "token": "...",
  "url": "http://localhost:5173/view/...",
  "expires_at": "2026-02-25T20:20:00+00:00",
  "max_views": 2
}
```

## GET `/api/secrets/{token}`

Consome uma visualização da senha.

Retorno:

```json
{
  "password": "...",
  "expires_at": "2026-02-25T20:20:00+00:00",
  "views_remaining": 1
}
```

Se expirado/consumido:
- `404` com `Senha indisponível ou expirada.`

## Observações de segurança

- A senha é criptografada antes de persistir.
- Em produção, usar AWS KMS + DynamoDB TTL + API Gateway + WAF + CloudWatch.
- Nunca registrar senha em logs.

## Infraestrutura AWS (SAM)

- Template: `infra/template.yaml`
- Recursos: `AWS Lambda + API Gateway HTTP API + DynamoDB (TTL)`

Criar chave no SSM (uma vez):

```bash
KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
aws ssm put-parameter \
  --name "/secure-password-share/fernet-key" \
  --type "SecureString" \
  --value "$KEY" \
  --overwrite
```

Exemplo de deploy:

```bash
sam build -t infra/template.yaml
sam deploy --guided \
  --parameter-overrides \
    AppBaseUrl=https://seu-web.exemplo.com \
    FrontendOrigin=https://seu-web.exemplo.com \
    StorageBackend=dynamodb \
    SecretsTableName=secure-password-secrets \
    EncryptionKeySsmParam=/secure-password-share/fernet-key
```

## GitHub Actions (deploy automático)

Workflows:
- `.github/workflows/api-deploy.yml` (SAM/API/Lambda/DynamoDB)
- `.github/workflows/web-deploy.yml` (React -> S3 + CloudFront)

Secrets obrigatórios no repositório:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_REGION`
- `SAM_STACK_NAME`
- `APP_BASE_URL`
- `FRONTEND_ORIGIN`
- `SECRETS_TABLE_NAME`
- `ENCRYPTION_KEY_SSM_PARAM`
- `VITE_API_BASE`
- `S3_BUCKET`
- `CLOUDFRONT_DISTRIBUTION_ID`
