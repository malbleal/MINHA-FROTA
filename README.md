# Minha Frota

Sistema web de controle de frota veicular para operação em unidade única: veículos, movimentações com vistoria, abastecimentos, ocorrências, manutenção, documentos e usuários, com painel de indicadores e BI gerencial.

- Repositório: https://github.com/malbleal/MINHA-FROTA
- Versão: 0.1.0
- Situação: pronto para os primeiros testes de campo

## Recursos

**Painel** — página inicial com 12 indicadores da frota, dispostos em três linhas de quatro, com carregamento automático.

**Veículos** — cadastro com placa, marca e modelo; status: disponível, reservado, em uso, manutenção e inativo.

**Motoristas** — cadastro de motoristas vinculados a usuários, com CPF e CNH; CNH vencida bloqueia a saída do veículo e o vencimento gera alerta 30 dias antes.

**Movimentações** — solicitação de veículo pelo motorista autenticado, reserva imediata, liberação pela portaria, vistoria de saída e de retorno (pneus, luzes, fluidos, avarias e tanque), anotações da portaria e encerramento; o que não encerrar até 22h fica marcado como atrasado.

**Abastecimentos** — lançamento apenas com movimentação aberta, exigindo foto do comprovante do posto.

**Ocorrências** — registro por tipo (arranhão, batida leve, batida grave e outro), com acompanhamento de status e anexos.

**Manutenção** — ordens de serviço exclusivas do perfil gestor, com itens de peça ou mão de obra (descrição e preço) e status de acompanhamento.

**Documentos** — documentos do veículo (CRLV, seguro, IPVA, licenciamento e outros) com anexos.

**BI** — painel gerencial para administrador e gestor: resumo do período, série diária, rankings por veículo, ocorrências por tipo e exportação em CSV.

**Usuários** — gestão de usuários e perfis, visível apenas ao administrador.

## Perfis de acesso

O acesso é feito por código de 8 dígitos, enviado no cabeçalho `X-Codigo-Acesso`, sem login e senha:

- **administrador** — acesso total, inclusive usuários, BI e consulta dos códigos de acesso;
- **gestor** — operação, manutenção e BI; não cadastra usuários;
- **portaria** — controle de entrada e saída e anotações nas movimentações;
- **motorista** — solicita veículo e registra abastecimentos e ocorrências.

## Tecnologias

- Python 3.12, FastAPI, Pydantic, SQLAlchemy e Alembic
- PostgreSQL (Neon) com o driver psycopg
- Front-end estático em HTML, CSS e JavaScript, servido pelo próprio backend
- pytest e TestClient nos scripts de validação

## Estrutura

    backend/
      app/api/v1/         rotas HTTP versionadas
      app/services/       regras de negócio e transações
      app/repositories/   acesso a dados
      app/models/         tabelas e enums do domínio
      app/schemas/        contratos de entrada e saída (Pydantic)
      app/core/           configuração e segurança
      app/db/             conexão e sessão
      alembic/            migrations
      armazenamento/      anexos enviados pela API (fora do git)
      codigos_acesso.py   utilitário de códigos de acesso
      validar_*.py        scripts de verificação
    frontend/             telas estáticas servidas em /
      index.html          painel (página inicial)
      login.html          acesso por código
      bi.html             BI gerencial

## Como executar

1. Requisitos: Python 3.12 ou superior e acesso a um PostgreSQL (Neon).

2. Clone o repositório e prepare o ambiente:

       git clone https://github.com/malbleal/MINHA-FROTA.git
       cd C:\MINHA-FROTA\backend
       python -m venv .venv
       .\.venv\Scripts\Activate.ps1
       pip install -r requirements.txt

3. Crie o arquivo `backend\.env` com a URL do banco e a chave secreta do projeto:

       DATABASE_URL=postgresql+psycopg://usuario:senha@host/banco
       SECRET_KEY=escolha-uma-chave-secreta

   Opcionais: ENVIRONMENT, UPLOAD_DIR, UPLOAD_MAX_BYTES (padrão 5 MB) e UPLOAD_MAX_ARQUIVOS (padrão 10).

4. Aplique as migrations do banco:

       alembic upgrade head

5. Em um banco novo, crie o primeiro administrador (a tabela de usuários não tem seed; o código gerado começa com o ano vigente):

       python -c "from app.db.session import SessionLocal; from app.models.usuario import Usuario; from app.models.enums import PerfilUsuario; from app.core.security import gerar_codigo_acesso; db = SessionLocal(); u = Usuario(nome='Administrador', perfil=PerfilUsuario.ADMINISTRADOR, codigo_acesso=gerar_codigo_acesso(), ativo=True); db.add(u); db.commit(); print('id:', u.id, '- codigo:', u.codigo_acesso)"

6. Inicie o servidor e acesse http://127.0.0.1:8000 (o painel é a página inicial):

       python -m uvicorn app.main:app --reload --port 8000

7. Para testar pelo celular na mesma rede, inicie com --host 0.0.0.0 e acesse pelo IP da máquina.

## Verificação

Scripts com pytest e TestClient, executados de `backend\`:

    python validar_cadastros.py      cadastros, perfis e permissoes
    python validar_lote_unidade.py   remocao da unidade
    python validar_bi.py             BI
    python validar_painel.py         painel
    python validar_documentos.py     documentos e anexos
    python verificar_migration.py    revisao do banco
    python codigos_acesso.py         lista e valida os codigos de acesso

O utilitário `codigos_acesso.py` também sorteia novos códigos (`--sortear`) e grava um código específico (`--definir ID CODIGO`).

---

© 2027 Mauricio Albano Leal. Todos os direitos reservados.
Minha Frota v0.1.0 · https://github.com/malbleal/MINHA-FROTA