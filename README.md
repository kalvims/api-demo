# API Demo — Viagens a serviço (Portal da Transparência)

Pipeline de dados completo e conteinerizado: extrai **viagens a serviço** do Governo
Federal da [API do Portal da Transparência](https://api.portaldatransparencia.gov.br/swagger-ui/index.html),
armazena em **PostgreSQL** e expõe os dados por uma **API REST** documentada com Swagger.

```
┌──────────────────────────┐    GET /api-de-dados/viagens*
│  Portal da Transparência │◄───────────────────────┐
│  (chave-api-dados)       │                        │
└──────────────────────────┘                        │
                                         ┌──────────┴───────────┐
                                         │  serviço COLETOR     │
                                         │  APScheduler, upsert  │
                                         └──────────┬───────────┘
                                                    │ grava/atualiza
                                         ┌──────────▼───────────┐
┌─────────────┐   HTTP/JSON              │     PostgreSQL       │
│  consumidor │◄────────────────┐        └──────────┬───────────┘
└─────────────┘                 │                   │ lê
                      ┌─────────┴────────────┐      │
                      │  serviço API (REST)  │◄─────┘
                      │  FastAPI + Swagger   │
                      └──────────────────────┘
```

São **dois serviços independentes**, cada um em seu container: o coletor escreve, a API
só lê. A API não depende da disponibilidade nem do limite de requisições da fonte de
origem, e uma falha na coleta não afeta a consulta.

## Índice

- [O que foi implementado](#o-que-foi-implementado)
- [Como executar](#como-executar)
- [Como acessar os dados remotamente](#como-acessar-os-dados-remotamente)
- [Arquitetura](#arquitetura)
- [Modelo de dados](#modelo-de-dados)
- [O serviço coletor](#o-serviço-coletor)
- [Migrations](#migrations)
- [Testes e qualidade](#testes-e-qualidade)
- [Decisões técnicas](#decisões-técnicas)
- [Limitações conhecidas](#limitações-conhecidas)

## O que foi implementado

| Requisito da atividade | Onde está |
|---|---|
| Extração via API pública com GET, parâmetros dinâmicos e autenticação por chave | [`infrastructure/http/portal_transparencia/`](src/api_demo/infrastructure/http/portal_transparencia/) — chave no header `chave-api-dados`, datas/órgão/página como parâmetros |
| Armazenamento em banco relacional | PostgreSQL 16 + SQLAlchemy 2.0 — [`infrastructure/database/models.py`](src/api_demo/infrastructure/database/models.py) |
| API RESTful para consultar os dados | FastAPI — [`presentation/`](src/api_demo/presentation/) |
| Documentação (Swagger) | Swagger UI em `/docs`, ReDoc em `/redoc`, OpenAPI em `/openapi.json` |
| Conteinerização com API + banco | [`docker-compose.yml`](docker-compose.yml) — `db`, `migrate`, `api`, `collector` |
| Versionamento e README | Este repositório |

Os **três endpoints** de *Viagens a serviço* da API de origem são consumidos:

| Endpoint da origem | Uso neste projeto |
|---|---|
| `GET /api-de-dados/viagens` | rotina agendada do coletor (por órgão + janela de datas, paginado) |
| `GET /api-de-dados/viagens/{id}` | `collector por-id <id>` — (re)importa uma viagem específica |
| `GET /api-de-dados/viagens-por-cpf` | `collector por-cpf <cpf>` — importa as viagens de um beneficiário |

## Como executar

### Pré-requisitos

- Docker e Docker Compose v2 (`docker compose version`)
- Uma chave da API do Portal da Transparência — gratuita, por e-mail:
  https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email

Não é necessário ter Python instalado: tudo roda em container.

### Passo a passo

```bash
# 1. configuração
cp .env.example .env
#    edite .env e preencha PORTAL_API_KEY=<sua chave>

# 2. sobe banco, aplica migrations, sobe API e coletor
make up          # equivale a: docker compose up -d --build

# 3. acompanhe a primeira coleta (roda já no boot do coletor)
docker compose logs -f collector
```

```
coletor iniciado | intervalo=60min | órgãos=26000,36000 | janela=30 dias | max_páginas=5
executando coleta inicial antes de entrar no ciclo agendado
coleta finalizada: status=sucesso recebidos=150 inseridos=150 atualizados=0 em 1.9s
```

Pronto: **Swagger UI em http://localhost:8000/docs**.

| Comando | O que faz |
|---|---|
| `make up` | sobe tudo (build incluído) |
| `make logs` | acompanha os logs dos serviços |
| `make ps` | estado dos containers |
| `make coletar` | executa uma coleta sob demanda, sem esperar o agendamento |
| `make test` | roda a suíte de testes no container |
| `make down` | para os serviços, preservando os dados |
| `make clean` | para os serviços e **apaga** o volume do banco |
| `make psql` | abre um `psql` no banco |
| `make help` | lista todos os alvos |

## Como acessar os dados remotamente

A API sobe em `http://localhost:8000` (porta configurável por `API_PORT`).

- **Swagger UI:** http://localhost:8000/docs — navegável, com *Try it out*
- **ReDoc:** http://localhost:8000/redoc
- **OpenAPI:** http://localhost:8000/openapi.json — importável no Postman
  (*Import → Link*) ou no Insomnia

### Endpoints

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/v1/viagens` | lista paginada, com filtros combináveis |
| `GET` | `/api/v1/viagens/{id_externo}` | detalha uma viagem (404 se não estiver na base) |
| `GET` | `/api/v1/orgaos` | órgãos presentes na base |
| `GET` | `/api/v1/estatisticas` | totais, médias, período coberto e ranking por órgão |
| `GET` | `/api/v1/coletas` | histórico de execuções do coletor |
| `GET` | `/health` | saúde do serviço e do banco (usado pelo healthcheck do Docker) |

Filtros de `/api/v1/viagens`: `orgao_siafi`, `ano`, `situacao`, `beneficiario`,
`cpf`, `data_inicio_de`, `data_inicio_ate`, `valor_total_min`, `ordenar_por`,
`decrescente`, `pagina`, `tamanho`.

### Exemplos

```bash
# viagens do MEC acima de R$ 5.000, das mais caras para as mais baratas
curl "http://localhost:8000/api/v1/viagens?orgao_siafi=26000&valor_total_min=5000&ordenar_por=valor_total"

# busca por parte do nome do beneficiário, 5 por página
curl "http://localhost:8000/api/v1/viagens?beneficiario=silva&tamanho=5"

# detalhe de uma viagem
curl "http://localhost:8000/api/v1/viagens/213793244"

# indicadores consolidados
curl "http://localhost:8000/api/v1/estatisticas"
```

Resposta de `/api/v1/viagens` (envelope paginado; o nome do beneficiário foi
substituído no exemplo):

```json
{
  "itens": [
    {
      "id_externo": 213523175,
      "pcdp": "0000000000022748512",
      "ano": 2026,
      "situacao": "Realizada",
      "tipo_viagem": "Nacional",
      "beneficiario_nome": "NOME DO BENEFICIARIO",
      "beneficiario_cpf": "***.456.789-**",
      "cargo_descricao": "PROFESSOR DO MAGISTERIO SUPERIOR",
      "motivo": "Visita técnica de monitoramento in loco",
      "orgao": { "codigo_siafi": "26000", "sigla": "MEC", "descricao_poder": "Executivo" },
      "unidade_gestora_nome": "MEC/SESU",
      "data_inicio_afastamento": "2026-11-03",
      "data_fim_afastamento": "2026-11-09",
      "duracao_dias": 7,
      "valor_diarias": "2498.90",
      "valor_passagens": "7767.71",
      "valor_total": "10266.61"
    }
  ],
  "total": 75,
  "pagina": 1,
  "tamanho": 20,
  "total_paginas": 4
}
```

Erros seguem um corpo único — `{"detail": "..."}` — com o status adequado:
`404` para recurso ausente, `422` para parâmetro inválido, `502` para falha da
fonte de origem.

### Acesso direto ao banco

O compose expõe o PostgreSQL em `localhost:5432` (ajustável por
`POSTGRES_EXTERNAL_PORT`) para inspeção com `psql`/DBeaver:

```bash
make psql
```

## Arquitetura

Arquitetura em camadas no espírito da *Clean Architecture*: as dependências apontam
sempre para dentro, e o domínio não conhece FastAPI, SQLAlchemy nem HTTP.

```
src/api_demo/
├── domain/                     ← não importa nada de framework
│   ├── entities/               Viagem, Orgao, ColetaExecucao (dataclasses)
│   ├── ports/                  interfaces: repositórios, gateway, Unit of Work
│   └── exceptions.py           erros de negócio
│
├── application/
│   └── use_cases/              orquestração: SincronizarViagens, ListarViagens, ...
│
├── infrastructure/             ← implementa os ports
│   ├── config/                 Settings (pydantic-settings)
│   ├── database/               models, mappers, repositórios, Unit of Work
│   ├── http/portal_transparencia/   cliente HTTP, parsers, mappers, gateway
│   └── logging/
│
├── presentation/               ← entrada HTTP
│   ├── routers/                endpoints FastAPI
│   ├── schemas/                contratos de entrada/saída (Pydantic)
│   ├── dependencies.py         injeção de dependências
│   └── main.py                 montagem da aplicação
│
├── collector/                  ← entrada do serviço coletor
│   ├── scheduler.py            APScheduler
│   └── cli.py                  comandos sob demanda
│
└── container.py                composition root: o único lugar que amarra tudo
```

**O que a separação compra, na prática:** o caso de uso de coleta é testado contra um
gateway falso, sem rede ([`tests/fakes.py`](tests/fakes.py)); os repositórios são
testados contra SQLite, sem Docker; e trocar PostgreSQL por outro banco, ou o Portal
da Transparência por outra fonte, significa escrever uma nova implementação de port —
nenhuma linha de caso de uso muda.

Os dois serviços compartilham **a mesma imagem Docker** e o mesmo código; o que muda é
o comando de entrada (`uvicorn ...` versus `python -m api_demo.collector.cli agendar`).
Uma build, um artefato, sem divergência entre ambientes.

## Modelo de dados

Modelo em estrela simples — um fato e uma dimensão, mais uma tabela de auditoria:

```
┌───────────────────────┐
│ orgaos                │   dimensão
├───────────────────────┤
│ id              PK    │
│ codigo_siafi    UNIQUE│◄──┐ deduplicação pelo código SIAFI
│ nome, sigla, cnpj     │   │
│ descricao_poder       │   │
└───────────────────────┘   │
                            │ orgao_id / orgao_pagamento_id (FK)
┌───────────────────────────┴──────────────────────────────┐
│ viagens                                                  │   fato
├──────────────────────────────────────────────────────────┤
│ id                        PK                             │
│ id_externo                UNIQUE  ← chave natural (upsert)│
│ pcdp, num_pcdp, ano, situacao, tipo_viagem, motivo        │
│ urgencia_viagem, justificativa_urgente                    │
│ beneficiario_nome, beneficiario_cpf                       │
│ cargo_descricao, funcao_descricao                         │
│ unidade_gestora_codigo, unidade_gestora_nome              │
│ data_inicio_afastamento, data_fim_afastamento             │
│ valor_diarias, valor_passagens, valor_devolucao,          │
│ valor_restituicao, valor_taxa_agenciamento, valor_multa,  │
│ valor_total               NUMERIC(15,2)                   │
│ payload_bruto             JSONB   ← resposta original      │
│ coletado_em, criado_em, atualizado_em                     │
└──────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────┐
│ coleta_execucoes                            │   auditoria do pipeline
├────────────────────────────────────────────┤
│ id PK | status | iniciado_em | finalizado_em│
│ orgaos_consultados JSONB | data_ida_de/ate  │
│ paginas_lidas | registros_recebidos         │
│ registros_inseridos | registros_atualizados │
│ mensagem_erro                               │
└────────────────────────────────────────────┘
```

Decisões relevantes:

- **`viagens.id_externo` é `UNIQUE`.** É o `id` atribuído pela origem e serve de chave
  natural: cada coleta faz *upsert* por ele, então reexecutar a rotina atualiza os
  registros em vez de duplicá-los. Verificado em teste e na prática — a segunda coleta
  dos mesmos 150 registros resultou em `0 inseridos, 150 atualizados`.
- **`orgaos` normalizada.** O nome do órgão vem repetido em cada viagem; separar evita
  redundância, dá uma lista de órgãos de graça e permite agregar por `orgao_id`.
- **Valores em `NUMERIC(15,2)`, nunca `float`.** Dinheiro não admite erro de ponto
  flutuante; no Python, `Decimal` de ponta a ponta.
- **`payload_bruto` em `JSONB`.** Guarda a resposta original de cada viagem, o que
  permite reprocessar ou extrair um campo novo sem recoletar nada.
- **Índices** nos campos usados em filtro e ordenação (`ano`, `situacao`,
  `beneficiario_nome`, `beneficiario_cpf`, `valor_total`, `data_inicio_afastamento`)
  e um composto `(orgao_id, ano)`.
- **`CHECK` de consistência:** `data_fim_afastamento >= data_inicio_afastamento`.
- **Datas como `DATE`, timestamps como `TIMESTAMPTZ`.**

## O serviço coletor

Container de longa duração com APScheduler. Executa uma coleta no boot (para a base já
subir populada) e depois a cada `COLLECTOR_INTERVAL_MINUTES`.

Para cada órgão configurado, pagina a API de origem até a primeira resposta vazia ou
até `COLLECTOR_MAX_PAGINAS`. **Cada página é gravada em sua própria transação**: se a
origem falhar no meio, o que já veio permanece. Falha em um órgão não interrompe os
demais — a execução termina com status `parcial` e a mensagem de erro registrada em
`coleta_execucoes`.

### Configuração (`.env`)

| Variável | Padrão | Descrição |
|---|---|---|
| `PORTAL_API_KEY` | — | **obrigatória**, chave da API de origem |
| `COLLECTOR_ORGAOS` | `26000,36000` | códigos SIAFI a coletar, separados por vírgula |
| `COLLECTOR_JANELA_DIAS` | `30` | janela de datas; **máximo 30** (ver limitações) |
| `COLLECTOR_MAX_PAGINAS` | `5` | teto de páginas por órgão (15 registros por página) |
| `COLLECTOR_INTERVAL_MINUTES` | `60` | intervalo entre execuções |
| `COLLECTOR_RUN_ON_STARTUP` | `true` | coletar imediatamente ao subir o container |
| `PORTAL_REQUEST_DELAY_SECONDS` | `0.2` | pausa entre requisições (a origem limita ~400/min) |

Códigos SIAFI de órgãos podem ser consultados no endpoint `/api-de-dados/orgaos-siafi`
da API de origem. `26000` é o Ministério da Educação; `36000`, o da Saúde.

### Comandos sob demanda

```bash
make coletar                       # uma coleta por período, sem esperar o agendamento
make coletar-id id=213793244       # (re)importa uma viagem pelo id da origem
make coletar-cpf cpf=12345678900   # importa as viagens de um beneficiário
```

### Resiliência

- *Backoff* exponencial com até 4 tentativas em timeout, erro de rede, `429` e `5xx`
  ([`client.py`](src/api_demo/infrastructure/http/portal_transparencia/client.py)).
- `401`/`403` (chave recusada) **não** são retentados: encerram o coletor para que o
  orquestrador sinalize o erro de configuração, em vez de insistir em vão.
- Um registro inconsistente na origem é descartado com log, sem abortar a página.
- `max_instances=1` e `coalesce=True` no agendador: nunca duas coletas simultâneas.

## Migrations

O schema é versionado com **Alembic**, não criado por `create_all`. Um serviço
efêmero (`migrate`) aplica as migrations e sai; `api` e `collector` só sobem depois
que ele termina com sucesso (`depends_on: service_completed_successfully`), então
nenhum dos dois concorre pelo schema.

```bash
make migrate                              # aplica as pendentes
make revision m="adiciona campo x"        # gera por autogenerate
docker compose run --rm migrate alembic downgrade -1
docker compose run --rm migrate alembic current
```

## Testes e qualidade

```bash
make test     # pytest no container
make lint     # ruff check
make fmt      # ruff format
```

**71 testes**, sem necessidade de rede ou de PostgreSQL: SQLite em memória para os
repositórios e um gateway falso para a fonte de origem.

| Arquivo | Cobre |
|---|---|
| [`test_parsers.py`](tests/unit/test_parsers.py) | conversão de datas (ISO e pt-BR) e de valores (`1.234,56`, `R$ …`, nulos) |
| [`test_mappers_origem.py`](tests/unit/test_mappers_origem.py) | `ViagemDTO` → entidade, inclusive blocos ausentes |
| [`test_entidades.py`](tests/unit/test_entidades.py) | regras de domínio e cálculo da janela de coleta |
| [`test_sincronizar_viagens.py`](tests/unit/test_sincronizar_viagens.py) | paginação, idempotência, teto de páginas, falha parcial, chave inválida, auditoria |
| [`test_repositorio_viagem.py`](tests/unit/test_repositorio_viagem.py) | filtros, ordenação, paginação, agregações, rollback sem commit |
| [`test_api.py`](tests/integration/test_api.py) | endpoints de ponta a ponta, contrato OpenAPI, 404/422 |

## Decisões técnicas

| Decisão | Por quê |
|---|---|
| **Dois serviços separados** | A consulta não deve depender da disponibilidade nem do *rate limit* da origem. Também permite escalar e reiniciar cada um por conta própria. |
| **Uma imagem para os dois** | Mesmo código, comandos diferentes: uma build, um artefato, zero divergência. |
| **SQLAlchemy síncrono** | A carga é modesta e o ganho de `async` aqui seria marginal; o código fica mais simples de ler e de testar. FastAPI executa rotas síncronas em *threadpool*. |
| **Unit of Work** | A coleta precisa gravar viagens, órgãos e o registro de auditoria de forma coerente. Um `with` que termina sem `commit()` faz rollback — nada é persistido por acidente. |
| **`ordenar_por` por lista branca** | O parâmetro chega do cliente e vira coluna de `ORDER BY`; só valores conhecidos são aceitos, e um valor fora da lista devolve `422`. |
| **API somente leitura** | Escrita é responsabilidade do coletor. Sem endpoint de escrita, não há como corromper a base pela porta HTTP. |
| **Serviço `migrate` dedicado** | Evita a corrida de dois containers aplicando migrations ao mesmo tempo no boot. |
| **`payload_bruto` persistido** | Um campo novo pode ser extraído depois sem recoletar o histórico. |
| **Container não roda como root** | Usuário `app` sem privilégios na imagem. |

## Limitações conhecidas

- **Janela máxima de 30 dias.** A API de origem recusa, com HTTP 400
  (`"O período deve ser de no máximo 1 mês."`), qualquer um dos dois intervalos (ida e
  retorno) maior que um mês. Por isso ida e retorno usam a mesma faixa. Uma viagem que
  parte dentro da janela e retorna depois dela entra numa execução seguinte, conforme a
  janela desliza — o upsert torna isso seguro.
- **Teto de páginas.** Com o padrão de 5 páginas, cada execução traz até 75 registros
  por órgão; a janela de 30 dias costuma ter mais. O log avisa quando o teto é
  atingido (`atingiu o teto de N páginas`). Aumente `COLLECTOR_MAX_PAGINAS` para uma
  carga histórica completa.
- **CPF mascarado na origem.** A API devolve `***.456.789-**`, então o filtro `cpf` da
  listagem é por fragmento. Já o comando `collector por-cpf` exige o CPF completo
  (11 dígitos), como a API de origem pede.
- **Sem autenticação na API de consulta.** Os dados são públicos e o escopo é uma
  demonstração. Em produção entraria uma camada de autenticação e *rate limiting*.
- **A porta do PostgreSQL é exposta** no compose para facilitar a inspeção local.
  Em produção, não.

## Licença

MIT.
