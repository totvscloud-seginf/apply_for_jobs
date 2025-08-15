# Arquitetura do Sistema de Compartilhamento de Senhas Seguras

Este documento descreve a arquitetura completa do sistema, contemplando backend, frontend, banco de dados, cache, middlewares de segurança e deploy em nuvem serverless (GCP Cloud Run).

---

## 1. Visão Geral

O sistema permite que usuários criem senhas seguras e compartilhem via link temporário. As senhas podem expirar por tempo ou número de visualizações. Todas as senhas são criptografadas antes de serem armazenadas e auditadas.

- **Frontend:** Next.js + React + Tailwind CSS, container Docker, deploy no Cloud Run.
- **Backend:** FastAPI + SQLModel + Redis + Python, container Docker, deploy no Cloud Run.
- **Banco de dados:** SQLite para persistência.
- **Cache / Rate Limiter:** Redis para limitar requisições.
- **Segurança:** OWASP top 10, CSP, CORS, HTTPS redirect, headers de segurança, GZip e TrustedHosts.
- **Audit Logging:** registra IP, método, path, user-agent, status code, timestamp.

---

## 2. Backend

### 2.1 Stack e Bibliotecas

- `fastapi` → framework para APIs.
- `sqlmodel` → ORM para persistência.
- `cryptography` → Fernet para criptografia de senhas.
- `redis` + `fastapi-limiter` → rate limiting.
- `uvicorn` → servidor ASGI.
- `aiosqlite` → conexão assíncrona com SQLite.
- `python-dotenv` → variáveis de ambiente.

### 2.2 Estrutura de Rotas

| Rota                  | Método | Função                                    |
|-----------------------|--------|------------------------------------------|
| `/share/password`      | POST   | Inserir senha customizada                |
| `/share/generate`      | POST   | Gerar senha aleatória                     |
| `/share/{token}`       | POST   | Recuperar senha por token (verifica expiração e visualizações) |

### 2.3 Fluxo de uma requisição

1. Usuário envia senha ou pede geração.
2. Backend gera token seguro (`secrets.token_urlsafe(32)`).
3. Senha e token são criptografados com `Fernet`.
4. Senha e token são salvos no banco.
5. Auditoria registra a requisição.
6. Quando acessada:
   - Verifica expiração (`expire_at`) e número de visualizações (`views_left`).
   - Se permitido, retorna senha decodificada.
   - Atualiza contador ou deleta do banco.

### 2.4 Middlewares

- **AuditMiddleware** → registra logs no banco.
- **SecurityHeadersMiddleware** → CSP, HSTS, X-Frame-Options, X-XSS-Protection, Cache-Control etc.
- **CORS** → permite apenas frontend autorizado.
- **TrustedHostMiddleware**, **HTTPSRedirectMiddleware**, **GZipMiddleware**.
- **RateLimiter** → Redis + `fastapi-limiter`.

---

## 3. Frontend

### 3.1 Stack

- `React` + `Next.js` → SPA com server-side rendering.
- `Tailwind CSS` → estilização.
- Container Docker no Cloud Run.

### 3.2 Componentes Principais

#### 3.2.1 PasswordGenerator

- Gera senha aleatória ou recebe senha customizada com `/share/password` ou `/share/generate`..
- Configurações:
  - `length`, `includeSymbols`, `includeNumbers`.
  - `daysAvailable` e `maxViews`.
- Cria o link.
- Rotação de mensagens informativas.
- Copia link para clipboard e reseta formulário.

#### 3.2.2 ViewPasswordPage

- Recebe token via URL.
- Faz POST para `/share/{token}`.
- Mostra senha descriptografada e permite revelar/copiar.
- Exibe validade por dias e número de visualizações restantes.
- Indica erro se senha expirada ou link inválido.

---

## 4. Banco de Dados

- **Modelo `Password`**:
  - `id`, `password` (criptografada), `token_url` (criptografado), `expire_at`, `views_left`, `created_at`.
- **Modelo `AuditLog`**:
  - `ip` (criptografado), `method`, `path`, `user_agent`, `status_code`, `timestamp`.

---

## 5. Cache / Rate Limiter

- Redis serverless.
- Limita requisições de API por IP.
- Integrado via `fastapi-limiter`.

---

## 6. Segurança

- Todas as senhas são criptografadas no backend.
- Middlewares protegem contra XSS, CSRF, clickjacking, cache inapropriado.
- HTTPS obrigatório via Cloud Run.
- CORS limitado ao frontend autorizado.
- Tokens seguros de 32 caracteres (`secrets.token_urlsafe`).
- Auditoria completa de cada requisição.

---

## 7. Deploy / Infraestrutura

- **Serverless Cloud Run (GCP)** para frontend e backend.
- Cada container isolado com variáveis de ambiente configuradas.
- Sem VPC dedicada necessária.
- Armazenamento persistente com SQLite.
- Frontend CR Link: https://secure-password-share-205697787261.us-east4.run.app
- Backend CR Link: https://securepasswordgenerator-205697787261.us-east4.run.app

---

## 8. Topologia

![topologia](topologia.svg)