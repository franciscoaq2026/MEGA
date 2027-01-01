# Loterias Stats — Documentação completa (funcional + técnica)

> Este documento explica **o que o app faz, como usar e como foi implementado**,
> com detalhe suficiente para que outra IA (ou desenvolvedor) entenda o projeto
> inteiro sem precisar de contexto adicional.
>
> - **Produção**: https://mega-omega-blond.vercel.app
> - **Repositório**: `franciscoaq2026/MEGA`, branch `claude/megasena-stats-app-dkjydf`
> - **Stack**: React 19 + Vite 7 + Tailwind 4 + Recharts (frontend) · Python 3.11/FastAPI (backend) · SQLite local / Turso-libSQL em produção · Vercel (frontend estático + função Python)

---

## 0. Princípio de honestidade (regra de projeto)

Cada sorteio é **independente e uniformemente aleatório**. Nenhuma estatística,
estratégia ou filtro altera a probabilidade real de acerto de uma combinação
(sena = 1 em 50.063.860 para 6 dezenas; 15 acertos = 1 em 3.268.760 para 15
dezenas — sempre). O app trata estatística como **exploração de dados e
organização de jogos**, nunca como previsão — e diz isso na interface (rodapé
fixo em todas as telas, avisos nas respostas da API, e ferramentas que
*demonstram* a aleatoriedade, como o backtest e o raio-X). Qualquer análise
deste projeto deve preservar esse princípio.

A única exceção real, e o app é explícito sobre ela: **aumentar o número de
dezenas da aposta muda a probabilidade de verdade**, porque uma aposta de k
dezenas equivale a C(k, escolher) apostas simples — e custa exatamente isso.
É o que a aba Fábrica → Fechamento calcula, com a garantia verificada por
força bruta antes de exibir.

### Loterias suportadas

| | Aposta | Sorteia | Faixas | Prêmio principal | Ganhar algo | Preço |
| --- | --- | --- | --- | --- | --- | --- |
| **Mega-Sena** (`mega`) | 6 a 20 de 60 | 6 | 6/5/4 | 1 em 50.063.860 | 1 em 2.298 | R$ 6,00 |
| **Lotofácil** (`lofa`) | 15 a 20 de 25 | 15 | 15/14/13/12/11 | 1 em 3.268.760 | 1 em 9 | R$ 3,50 |

Todo o backend é parametrizado por `backend/app/lotteries.py`; nada assume
"6 de 60". A Lotomania foi removida do app (era `loto`): ficava em último lugar
nas duas dimensões que importam — 1 em 11.372.635 no prêmio principal e apenas
1 em 88 para ganhar algo, com prêmio-base de R$ 500 mil.

---

## 1. Conceitos e vocabulário

| Termo | Significado no app |
| --- | --- |
| **Concurso** | Um sorteio oficial numerado (1, 2, 3, … ~2994+) |
| **Dezena** | Um número de 1 a 60 |
| **Jogo / aposta** | Um conjunto de **6 a 20 dezenas** (6 = aposta simples; 7–20 = aposta múltipla, que equivale a C(k,6) apostas simples) |
| **Quantos jogos** | Quantidade de **apostas independentes** a gerar — o usuário controla (1–20 na tela Gerar; 1–50 na Fábrica) |
| **Dezenas por jogo** | Tamanho de **cada** aposta (6–20) |
| **Jogo manual** | Aposta digitada pelo usuário (origem `manual`) |
| **Jogo do app** | Aposta gerada por alguma ferramenta do site (origem `app`, com o nome da estratégia) |
| **Bolão** | Jogos de um bolão (origem `bolao`), agrupados pelo nome dentro do concurso, com as cotas do usuário (`cotas` de `cotas_total`). Ficam fora do comparativo você × app |
| **Fechamento** | Conjunto de vários jogos derivados de 7–20 dezenas escolhidas (ver §6.3) |

### Esclarecimento importante (fonte comum de confusão)

- O gerador **gera exatamente o número de apostas** definido em "Quantos
  jogos". Se o usuário pede 2, saem 2 cartões; cada cartão tem as bolas verdes
  = as dezenas daquela aposta.
- As **etiquetas cinzas** sob cada jogo gerado (ex.: `soma 167 · P 3 · primos 1
  · moldura 5 · seq 2 · rep 2`) **não são números da aposta** — são
  *estatísticas descritivas* daquele jogo (soma das dezenas, quantidade de
  pares, de primos, etc.), úteis para conferir os filtros.
- O **Fechamento** é a única ferramenta que gera "vários jogos de uma vez" por
  natureza: o usuário escolhe 7–20 dezenas e o app monta o **conjunto** de
  apostas que cobre essas dezenas com garantia matemática. Isso é o
  comportamento esperado de um fechamento/desdobramento, não um bug.

---

## 2. Estrutura do repositório

```
MEGA/
├── vercel.json               # build do frontend + função Python + rewrites /api/*
├── requirements.txt          # deps da função Python no Vercel (inclui libsql)
├── api/
│   └── index.py              # entrypoint Vercel: expõe o app FastAPI (ASGI)
├── backend/
│   ├── requirements.txt      # deps de desenvolvimento local
│   ├── requirements-dev.txt  # + pytest
│   ├── seed_turso.py         # script opcional: popular o Turso a partir da máquina local
│   ├── .env.example          # TURSO_DATABASE_URL / TURSO_AUTH_TOKEN
│   ├── data/
│   │   └── seed_megasena.json  # histórico embutido: 2.994 concursos com datas
│   ├── app/
│   │   ├── main.py           # FastAPI, CORS, lifespan(init_db), monta rotas com e sem /api
│   │   ├── db.py             # camada de banco DUAL: SQLite local OU Turso (libsql)
│   │   ├── fetcher.py        # resultados: espelhos GitHub (servidor) + Caixa → guidi (seed_turso)
│   │   ├── csv_utils.py      # parser de CSV (importação manual)
│   │   ├── stats.py          # estatísticas básicas + raio-X
│   │   ├── analysis.py       # métricas avançadas, faixas históricas, termômetro
│   │   ├── generator.py      # estratégias, filtros avançados, odds, fechamentos, anti-rateio
│   │   ├── checker.py        # conferência de apostas + backtest
│   │   └── routers/
│   │       ├── draws.py      # /status /draws /sync /import-csv
│   │       ├── stats.py      # /stats/*
│   │       └── games.py      # /generate /generate-advanced /odds /score /wheel /check /backtest
│   └── tests/                # 25 testes (pytest): api, stats, generator, checker, factory
└── frontend/
    └── src/
        ├── App.jsx           # rotas (HashRouter; Estatísticas com React.lazy)
        ├── pages/            # Dashboard, Sorteios, Estatisticas, GerarJogos, Fabrica, MeusJogos
        ├── components/       # Layout, Ball, Card, Volante, Disclaimer, MetricBadges
        └── lib/
            ├── api.js        # fetch wrapper (/api)
            ├── bets.js       # apostas do usuário no localStorage + export/import JSON
            └── format.js     # datas, moeda e números em pt-BR
```

---

## 3. Dados: fontes, cache e a questão do bloqueio por IP

### 3.1 O problema central

A API oficial da Caixa (`servicebus2.caixa.gov.br/portaldeloterias/api/megasena`)
recusa requisições do Vercel, e o fallback `api.guidi.dev.br` passou a aceitar
**só IPs do Brasil** (12/07/2026). As duas funcionam do navegador do usuário
(IP residencial brasileiro), mas **não do servidor**. Isso guiou o design.

### 3.2 As fontes (fetcher.py)

1. **Espelhos no GitHub** — a fonte do servidor. Arquivos JSON com o
   histórico completo, atualizados todo dia por GitHub Actions a partir da
   própria API da Caixa; `raw.githubusercontent.com` responde de qualquer
   lugar. Mega: `eitchtee/loterias.json` (`data/mega-sena.json`, ~01:00 UTC).
   Lotofácil: o mesmo repositório (`data/lotofacil.json`) e, completando,
   `rjaugusto/lotofacil-dados` (`historico.json`, ~12:00 UTC). Conferidos em
   23/10/2026: idênticos ao seed em todos os concursos em comum, sem buracos.
   `fetch_espelhos()` baixa todos, junta e **descarta concurso em que dois
   espelhos divergem** (melhor faltar do que gravar errado). Cache de 2 min,
   porque o `/sync` roda em lotes. (O `maickon/free-apiloterias`, usado antes,
   parou em 09/04/2026.)
2. **O navegador do usuário** — o frescor: ao abrir o app (em segundo plano,
   no máximo a cada 20 min por loteria) e no botão "Sincronizar", o frontend
   busca os concursos novos **direto da Caixa/guidi** e envia os payloads
   brutos para `POST /api/import-payloads`, que valida com o mesmo
   `parse_payload()` e grava. Traz o resultado minutos após o sorteio e a data
   e o prêmio do próximo concurso. **Exige login**: gravar resultado sem
   sessão permitiria a qualquer um sobrescrever o oficial.
3. **`Fetcher` (Caixa → guidi)** — usado só pelo `seed_turso.py`, rodado da
   máquina do usuário.

`parse_payload()` normaliza todas para
`{concurso:int, data:"YYYY-MM-DD", dezenas:[ints ordenados], proximo:{...}}`.

### 3.3 Histórico embutido (seed)

`backend/data/seed_megasena.json`: **2.994 concursos reais com data**
(montado a partir do `_todos.json` do maickon). Usos:

- **Desenvolvimento local**: `init_db()` auto-carrega o seed se o banco estiver
  vazio (desligável com `MEGASENA_AUTOSEED=0`, usado nos testes).
- **Produção**: o endpoint `/sync` usa o seed como fonte instantânea do volume
  histórico (sem rede) e completa com os espelhos o que for **mais novo**.

### 3.4 Sincronização (`POST /api/sync?max_batch=200` e `GET /api/cron/sync`)

Incremental e em lotes (o frontend chama em loop até `remaining == 0`, exibindo
progresso — isso respeita o `maxDuration` da função serverless):

1. junta os candidatos: seed embutido + espelhos (no concurso em comum, vale o
   seed);
2. separa os que o banco **não tem ou tem sem data** (`concursos_com_data()`)
   — nunca sobrescreve um resultado já gravado, como o oficial que o navegador
   trouxe da Caixa;
3. grava até `max_batch` e retorna
   `{source, latest_remote, added, remaining, total_local, errors, proximo}`.

O mesmo roda **todo dia às 09:00 UTC** pelo Cron Jobs da Vercel
(`vercel.json` → `GET /api/cron/sync`, as duas loterias, até ~45 s). Com a
variável `CRON_SECRET` no projeto, só a chamada da Vercel
(`Authorization: Bearer <segredo>`) passa; sem ela o endpoint fica aberto, o
que é seguro — ele só acrescenta o que falta, vindo de fontes fixas.

### 3.5 Plano C — CSV manual (`POST /api/import-csv`)

Aceita `concurso, data, dezena1..dezenaN` (separador `,` ou `;`, com/sem
cabeçalho, datas `dd/mm/aaaa` ou ISO; linhas inválidas são reportadas e
puladas). `N` é o número de dezenas que a loteria de destino sorteia — 6 na
Mega, 15 na Lotofácil — e o arquivo é validado contra ela: linhas curtas ou
com dezenas fora do volante são recusadas, e um cabeçalho que descreva outra
quantidade de dezenas rejeita o arquivo inteiro antes de importar qualquer
linha. Colunas extras depois das dezenas (ganhadores, rateio, cidade…) são
ignoradas, para a planilha oficial da Caixa continuar entrando. O upload é
limitado a 4 MB.

### 3.6 Banco de dados dual (db.py)

- **Local**: SQLite em `backend/data/megasena.db` (ou `MEGASENA_DB_PATH`).
- **Produção**: **Turso/libSQL** (SQLite remoto persistente) quando
  `TURSO_DATABASE_URL` está definida — necessário porque o disco das funções
  do Vercel é efêmero. Cliente `libsql`, conexão por requisição.
- A camada usa **apenas o subconjunto comum da DB-API** (placeholders `?`,
  `cursor.description`, `execute/commit`) para os dois drivers funcionarem
  com o mesmo código. Schema:

```sql
CREATE TABLE draws (concurso INTEGER PRIMARY KEY, data TEXT NOT NULL,
                    d1..d6 INTEGER NOT NULL);          -- dezenas ordenadas
CREATE TABLE meta  (key TEXT PRIMARY KEY, value TEXT); -- ex.: 'proximo' (JSON)
```

- `/api/status` expõe `db_backend: "turso" | "sqlite"` para diagnóstico.

### 3.7 Apostas do usuário — localStorage (frontend/lib/bets.js)

As apostas **não ficam no banco do servidor**: ficam no `localStorage` do
navegador (chave `megasena.bets.v1`), com **exportar/importar backup JSON**.
Motivos: privacidade, zero dependência de auth, e imunidade a redeploys.
Schema de cada aposta:

```json
{ "id": "uuid", "concurso": 2995, "origem": "manual" | "app" | "bolao",
  "estrategia": null | "aleatorio" | "frequencia" | "atrasados" | "balanceado"
              | "avancado" | "fechamento-completa" | "fechamento-reduzida",
  "dezenas": [4, 17, 23, 38, 45, 59], "criado_em": "ISO-8601",
  "bolao": null | "Bolão do trabalho", "cotas": null | 2, "cotas_total": null | 10 }
```

A conferência é **stateless**: o frontend manda as apostas para `/api/check` e
recebe acertos/faixa — o servidor não guarda nada do usuário.

---

## 4. Telas (frontend) e fluxos de uso

Navegação: **Início · Sorteios · Estatísticas · Gerar jogos · Fábrica · Meus jogos**
(SPA com HashRouter — URLs `/#/rota` — para dispensar rewrites de servidor).

### 4.1 Início (Dashboard)
Último sorteio (bolas), próximo concurso (número, data, prêmio estimado, vindo
do payload da fonte), atalhos, e estado de erro amigável se o backend não sobe.

### 4.2 Sorteios
Lista paginada dos concursos em cache (cards com bolas verdes), botão
**Sincronizar sorteios** (loop de lotes com progresso "baixados X, faltam Y") e
**Importar CSV**. A mesma sincronização (`lib/sincronizar.js`) roda em segundo
plano ao abrir cada loteria e avisa as telas abertas (`sorteios-atualizados`).

### 4.3 Estatísticas (carregada sob demanda — React.lazy, por causa do Recharts)
- **Frequência por número** (barras, 60 números) com janelas: todos/100/50/25/10
  e linha de referência do esperado; chips dos 10 mais/menos sorteados.
- **Mapa de calor 1–60** (intensidade = frequência na janela).
- **Atraso atual por número** (barras + referência do atraso esperado ≈ 9).
- **Pares × ímpares**: distribuição observada vs. **teórica** (hipergeométrica
  C(30,k)·C(30,6−k)/C(60,6)) — barra + linha com legenda.
- **Soma das dezenas**: histograma em faixas, média observada vs. teórica (183).
- **Duplas que mais saem juntas** (co-ocorrência, com o valor esperado ao acaso).
- **Raio-X de um sorteio**: para um concurso N, mostra o ranking de frequência
  e o atraso de cada dezena sorteada **na véspera** (usa só `draws[:idx]`), e
  quantas dezenas os "6 mais quentes"/"6 mais atrasados" teriam acertado.
  Ferramenta educacional: demonstra que "dava para prever" é ilusão retrospectiva.

### 4.4 Gerar jogos (estratégias clássicas)
Controles: estratégia (4 cards), **Quantos jogos (1–20)**, **Dezenas por jogo
(6–20)**, toggle anti-rateio. Painel lateral de **probabilidades reais**
(sena/quina/quadra "1 em N" exatos para o tamanho escolhido; custo equivalente
em apostas simples com preço editável). Botão **"Qual estratégia usar?"**
(§6.5.3) e card de **backtest** (§6.5). Cada jogo
gerado tem botão **"Salvar este jogo"** → vira "jogo do app" no concurso
indicado.

### 4.5 Fábrica de números (3 abas)
1. **Gerador avançado**: gera **exatamente N jogos** (campo "Quantos jogos",
   1–50) que passam em TODOS os filtros ativos: faixas de soma, pares, primos,
   moldura, baixas, repetidas do último sorteio; máximo de consecutivos;
   dezenas fixas (sempre entram) e excluídas (nunca entram); anti-rateio.
   Cada filtro mostra a **faixa típica histórica (p10–p90)** como default.
   Badges cinzas em cada jogo = métricas descritivas (não são dezenas).
2. **Fechamento/desdobramento**: volante para escolher 7–20 dezenas;
   - *Roda completa* (≤11 dezenas): todas as C(k,6) apostas — garantias exatas
     (se H das suas saírem, você tem um jogo com H acertos);
   - *Reduzido* (≤15 dezenas): subconjunto bem menor que garante **quadra** ou
     **quina** SE as 6 sorteadas estiverem entre as escolhidas; a garantia é
     **verificada por força bruta** antes de responder (campo
     `garantia_verificada`).
3. **Termômetro**: avalia qualquer jogo (6–20 dezenas) com **nota 0–100 de
   tipicidade** + detalhamento por critério vs. faixa típica. Explicitamente
   rotulado: mede tipicidade, **não** chance de ganhar.

### 4.6 Meus jogos
- Volante para digitar o **jogo manual** ou os jogos de um **bolão** — simples
  ou múltipla (Mega 6–20, Lotofácil 15–20 dezenas) — e vincular a um concurso
  (default = próximo a fechar; vale qualquer número, ex.: a Mega da Virada).
- **Colar vários jogos** de uma vez, um por linha (aceita o formato do
  comprovante: "Jogo 1: 04 11 23 35 42 58").
- **Bolão**: nome (único no concurso) e cotas opcionais; os jogos aparecem
  agrupados, com custo das apostas, prêmios somados do bolão e a sua parte
  pelas cotas (em R$ nas faixas de valor fixo da Lotofácil; nas de rateio, a
  fração).
- **Aposta múltipla**: a conferência conta os prêmios de todas as simples
  contidas nela — C(acertos, t)·C(k − acertos, escolher − t) na faixa de t
  acertos (7 dezenas com 6 acertos = 1 sena + 6 quinas).
- Lista **agrupada por concurso**, com duas colunas: *Meu jogo (manual)* ×
  *Jogo do app* — o cenário "2 geradas + 1 manual no mesmo concurso" aparece
  como um card do concurso com 1 aposta na coluna manual e 2 na coluna app.
- **Conferência automática** (`/api/check`): bolas coincidentes destacadas em
  âmbar, badge "X acerto(s)" e faixa (QUADRA/QUINA/SENA) quando ≥4.
- **Painel comparativo você × app**: média de acertos de cada lado, vitórias
  por concurso e empates ("só por curiosidade — tende ao empate").
- **Exportar/Importar backup** (JSON).

---

## 5. API (todos os endpoints)

Prefixo `/api` (as rotas também respondem sem prefixo, pois algumas plataformas
removem o `/api` ao rotear). Erro padrão FastAPI: `{"detail": "mensagem"}`.

| Método e rota | Função |
| --- | --- |
| `GET /api/health` | ping: versão + hora do servidor |
| `GET /api/status` | `{total_draws, ultimo_local, proximo, db_backend}` |
| `GET /api/draws?limit&offset` | lista paginada (desc) |
| `GET /api/draws/{n}` | um concurso |
| `POST /api/sync?max_batch=200` | sincronização incremental: seed + espelhos (ver §3.4) |
| `GET /api/cron/sync` | a mesma, para as duas loterias — chamada pelo Cron Jobs da Vercel |
| `POST /api/import-csv` | multipart CSV (plano C) — **exige login** |
| `POST /api/import-payloads` | `{payloads:[<json bruto Caixa/guidi>]}` — enviados pelo navegador do usuário (§3.2 item 2) — **exige login** |
| `GET /api/stats/frequency?window=0\|10\|25\|50\|100` | frequência + hot/cold |
| `GET /api/stats/delay` | atraso atual por número + top 10 |
| `GET /api/stats/parity` | pares×ímpares observado vs. teórico |
| `GET /api/stats/sums` | histograma de soma + médias |
| `GET /api/stats/pairs?limit` | duplas mais frequentes |
| `GET /api/stats/xray/{n}` | raio-X do concurso n (véspera) |
| `GET /api/strategies` | nomes/descrições das estratégias |
| `POST /api/generate` | `{estrategia, jogos≤20, dezenas 6–20, anti_rateio, espalhar}` → jogos + `sobreposicao` |
| `GET /api/odds?dezenas&preco_simples` | probabilidades exatas + custo |
| `GET /api/analysis/ranges` | faixas típicas (p10–p90) de cada indicador |
| `POST /api/generate-advanced` | `{jogos≤50, dezenas, filtros{...}, incluir[], excluir[], anti_rateio}` |
| `POST /api/score` | termômetro: `{dezenas[6–20]}` → nota + critérios |
| `POST /api/wheel` | fechamento: `{dezenas[7–20], tipo: completa\|reduzida, garantia: 4\|5}` |
| `GET /api/acertos-esperados?dezenas` | régua: distribuição de acertos de uma aposta de N dezenas |
| `GET /api/odds/carteira?jogos&espalhar` | chance acumulada de N bilhetes; `espalhar` muda "levar algo" |
| `GET /api/odds/orcamento?valor&pessoas` | comparador de mesmo orçamento: jogos espalhados × soltos × aposta com mais dezenas × bolão |
| `GET /api/recomendacao?jogos` | botão "Qual estratégia usar?": estratégia pelo teste concurso a concurso + Espalhar, custo e chance (§6.5.3) |
| `POST /api/check` | conferência: `{apostas:[{concurso, dezenas}]}` → acertos, faixa e `avaliacao` |
| `POST /api/backtest?ultimos&jogos&espalhar` | simulação honesta das 4 estratégias: `ultimos` concursos (a tela usa 50/100/200), `jogos` 1–5 por concurso |

---

## 6. Algoritmos (como foi implementado)

### 6.1 Estratégias clássicas (generator.py)
- **aleatorio**: `random.sample(1..60, k)` — baseline sem viés.
- **frequencia**: amostragem ponderada sem reposição; peso = contagem histórica
  da dezena + 1 (suavização).
- **atrasados**: idem, peso = atraso atual + 1.
- **balanceado**: rejection sampling (até 400 tentativas): metade do jogo vem
  dos 30 mais frequentes, metade dos 30 menos; aceita se pares ∈ [k/2−1,
  k/2+2] e soma ∈ 30,5·k ± 7·k; senão devolve o candidato de soma mais próxima.
- Jogos repetidos dentro de um mesmo pedido são evitados.

### 6.2 Anti-rateio (`padrao_popular`)
Detecta combinações que **muita gente joga** (não muda probabilidade de
ganhar; reduz divisão do prêmio): todas ≤31 (datas de aniversário), progressão
aritmética, ≥4 consecutivos, todas na mesma coluna do volante, sena já sorteada
no passado. Com o toggle ligado, o gerador re-sorteia até sair combinação
"impopular"; com ele desligado, os motivos aparecem como aviso no jogo.

### 6.3 Fechamentos (`roda_completa`, `fechamento_reduzido`)
- **Roda completa**: todas as C(k,6) combinações das k dezenas (limitada a
  k≤11 → ≤462 jogos). Garantia exata por construção.
- **Reduzido**: problema de *set cover* — cobrir todos os C(k,6) resultados
  possíveis (dentro das k dezenas) com apostas que compartilhem ≥`garantia`
  dezenas com qualquer um deles. Heurística **gulosa** escolhendo sempre a
  aposta que cobre mais alvos restantes, com coberturas pré-computadas como
  **bitmasks** (inteiros Python; `bit_count()`) para velocidade — k=15/quadra
  em ~6s. Ao final, a garantia é **re-verificada por força bruta** e o campo
  `garantia_verificada` só vem `true` se a cobertura for total. Limites: k≤15
  (reduzido), garantia ∈ {4,5}.

### 6.4 Probabilidades (`odds`)
Distribuição hipergeométrica exata: para um jogo de k dezenas,
`P(m acertos) = C(6,m)·C(54,k−m)/C(60,k)`. Valores de referência validados em
teste: sena 6 dezenas = 1/50.063.860; quadra = 1/2.332; 20 dezenas → sena
1/1.292 (C(20,6)=38.760 combinações).

### 6.5 Backtest honesto (checker.py)
Para cada um dos últimos N concursos (a tela oferece 50, 100 e 200; a API
aceita 10–500): gera de 1 a 5 jogos de cada estratégia pelo mesmo `gerar()` do
botão Gerar (com ou sem Espalhar), usando **somente** os sorteios anteriores
àquele concurso (sem vazamento de futuro), com RNG semeado pelo número do
concurso (reprodutível), e conta acertos. Com 1 jogo o resultado é idêntico
ao do backtest antigo, que sorteava o jogo direto pela estratégia.

Além da média de acertos por jogo, conta o que importa para quem joga alguns
bilhetes por concurso: **concursos com pelo menos um prêmio**, jogos por faixa
e quanto voltou nas faixas de valor fixo (Lotofácil 11–13; as de rateio não
têm valor no histórico). A **régua do acaso** (`acaso`) dá a faixa de 95% de
cada métrica para jogos ao acaso — binomial exata para concursos com prêmio,
com a chance de "levar algo" de `odds_carteira` — nesta janela e nas de 50,
100 e 200, que a tela usa para explicar por que 200 é a mais confiável e por
que, na Mega, prêmio não serve para comparar (com 3 jogos, o normal em 200
concursos é de 0 a 2 quadras).

`simular()` guarda os acertos de cada jogo e `resumir()` monta o resultado.
Os jogos de um concurso não dependem da janela, e o gerador monta os jogos um
depois do outro (os 3 primeiros de um lote de 5 são o lote de 3); por isso a
rota guarda uma simulação por loteria/Espalhar e responde dela, na hora,
qualquer janela e lote menores, até entrar concurso novo. O resumo do
histórico (contagens, atrasos, combinações já sorteadas) é mantido concurso a
concurso e passado pronto ao `gerar()`. A primeira simulação de 200 concursos
× 5 jogos da Lotofácil leva ~11 s; a da Mega, ~2 s. Esperado pelo acaso:
`escolher · sorteadas / total` — **0,6 acertos/jogo** na Mega (6·6/60) e
**9,0** na Lotofácil (15·15/25). O resultado empírico de todas as estratégias
flutua em torno disso, demonstrando a ausência de poder preditivo. Medido nos
últimos 1.000 concursos da Lotofácil: aleatório 9,07 · frequência 9,03 ·
atrasados 9,01 · balanceado 9,04, com 10,4% a 11,3% dos jogos chegando aos 11
acertos da faixa mínima (o teórico é 10,6%).

### 6.5.1 Régua de acertos (`distribuicao_acertos`, `avaliar_acertos`)
A mesma hipergeométrica de §6.4 lida ao contrário: em vez de "qual a chance da
faixa X", responde **"quantos acertos esperar"** — o que permite julgar um
resultado já saído.

    esperado = k · sorteadas / total
    var      = k · p · (1−p) · (total−k)/(total−1),  p = sorteadas/total

Na Lotofácil simples: 9,00 ± 1,22 acertos, moda 9, e só 10,59% dos jogos (1 em
9) chegam aos 11 que pagam. O veredito de `avaliar_acertos` usa 1 desvio-padrão
como régua — 8 a 10 acertos é *dentro do esperado*, 11+ é *acima*, ≤7 é
*abaixo* — e vem embutido em cada linha de `POST /api/check`, com as caudas
estritas (quantos % dos jogos possíveis fariam menos e mais acertos). É o que
impede a leitura errada de que "9 de 15" foi um bom jogo: é exatamente a média
de qualquer combinação.

### 6.5.2 Sobreposição entre bilhetes (`piso_sobreposicao`, `resumo_sobreposicao`)
Com 2 bilhetes de k dezenas, a distribuição CONJUNTA dos acertos depende só de
quantas dezenas eles compartilham — quais dezenas são é irrelevante. Isso
encerra a pergunta "qual estratégia acerta mais com vários jogos": nenhuma. O
que existe é sobreposição, e ela tem piso por casa dos pombos:

    piso = max(0, 2k − total)

Mega: 0 (dois jogos podem ser disjuntos). Lotofácil: **5** — dois jogos de 15
dezenas em 25 não podem dividir menos que isso. Por enumeração exata dos
3.268.760 sorteios, 2 bilhetes de 15 dezenas:

| sobreposição | premiar em ≥1 | melhor bilhete | soma dos acertos | retorno fixo |
|---|---|---|---|---|
| 5 ou 6 (piso) | 21,178% | 9,88 | 18,00 | R$ 1,80 |
| 9 (típico sem espalhar) | 20,184% | 9,68 | 18,00 | R$ 1,80 |
| 15 (bilhetes iguais) | 10,589% | 9,00 | 18,00 | R$ 1,80 |

Sobreposição 5 e 6 dão exatamente a mesma chance (15733/74290) — não é
arredondamento. O retorno médio e a soma dos acertos não se movem em nenhum
caso: espalhar redistribui, não aumenta. `gerar(espalhar=True)` usa o piso como
alvo de parada (mirar em "zero repetidas" nunca terminava na Lotofácil) e
`/generate` devolve a sobreposição obtida contra o piso.

### 6.5.3 Chance de levar algo com N bilhetes (`odds_carteira`)
`1-(1-p)^N` é a conta de bilhetes independentes. Ela vale **exatamente** para o
prêmio principal (dois bilhetes distintos nunca o ganham juntos), mas para
"levar algum prêmio" é apenas uma referência — não é piso nem teto. O valor real
depende de como os bilhetes se sobrepõem:

- **Teto**: `min(1, N·p)`, pela união. Atingido quando nenhum par pode premiar
  no mesmo sorteio, isto é, sobreposição ≤ `limiar_sobreposicao` (§6.5.2).
- **Lote concreto** (`chance_lote`): inclusão-exclusão `S1 − S2 + S3 − …`, em
  que só entram grupos de bilhetes em que todo par passa do limiar. Sem par
  acima do limiar, `P = N·p` (método `exato`). Até 3 bilhetes a série é exata;
  com mais, pelas desigualdades de Bonferroni `S1 − S2 + S3` fica a menos de
  `S3` da verdade, e é usada quando isso é desprezível — o caso da Mega, em
  que premiar junto é raro (erro < 0,02 ponto até 200 bilhetes; método
  `combinatorio`). Onde premiar junto é comum (Lotofácil com 4+ bilhetes), a
  série não converge rápido: simulação de 60 mil sorteios (`simulado`,
  ±0,4 ponto). Validada contra a enumeração completa (loteria pequena e
  Lotofácil com 2–3 bilhetes: erro ~1e-16).
- **Mega**: até ~30 bilhetes espalhados nenhum par passa do limiar e
  `P = N·p`; acima disso entra a conta combinatória. Antes era simulação, cujo
  ruído (±0,05 ponto) superava o efeito do Espalhar na Mega — com 40 e 50
  bilhetes o painel mostrava o Espalhar reduzindo a chance.
- **Lotofácil**: a zona gratuita só é alcançável com 2 bilhetes. Com 3+, o piso
  de sobreposição já a ultrapassa, e não há fórmula fechada — os valores vêm
  medidos por enumeração exata dos 3.268.760 sorteios (`carteira_espalhada`,
  média de 12 conjuntos gerados por N):

| Bilhetes | Soltos `1-(1-p)^N` | Espalhados (enumerado) |
|---|---|---|
| 2 | 20,06% | 21,18% (= 2p, o teto) |
| 5 | 42,86% | 48,69% |
| 12 | 73,90% | 82,98% |
| 20 | 89,34% | 96,43% |

No **Aleatório**, depois de escolher o candidato que menos repete dezenas, o
gerador troca dezenas do jogo novo enquanto isso baixar a chance de ele premiar
junto com um anterior (`_refinar`). Só o jogo novo muda, então os 3 primeiros
de um lote de 5 seguem sendo o lote de 3 (o backtest depende disso). Ganho na
Lotofácil sobre o Espalhar antigo: 47,1% → 48,7% com 5 jogos, 74,5% → 76,2% com
10. Na Mega quase não há o que ganhar: já se estava perto do teto `N·p`. As
outras estratégias não trocam dezenas, para não desmanchar a própria regra; a
prévia e a tabela valem para o Aleatório.

`/odds/carteira` é a **prévia** do painel (jogos ao acaso, pela quantidade).
O `/generate` devolve `carteira` calculada sobre os **jogos gerados**
(`lote: true`), com ou sem Espalhar, porque a chance depende de quanto os
bilhetes se repetem — e isso muda com a estratégia: Atrasados na Lotofácil,
sem Espalhar, repete as mesmas dezenas atrasadas e fica ~4 pontos abaixo da
prévia com 6 jogos. A tela mostra os dois números e avisa a diferença.

O retorno médio é idêntico nos dois modos: espalhar redistribui, não aumenta.
O que muda é a regularidade — menos concursos sem prêmio e menos concursos
com muitos prêmios juntos, com a mesma média. Por isso a tela não diz qual
opção é "melhor": o quadro do Espalhar mostra, para a quantidade digitada,
em quantos concursos de cada 100 ficaria sem prêmio com e sem Espalhar
("tanto faz" abaixo de 1 de diferença — sempre na Mega; na Lotofácil o efeito
máximo é com ~10 jogos: 33 contra 24).

### 6.5.3.1 Comparador de mesmo orçamento (`generator.comparar_orcamento`)
Primeiro quadro da aba **Probabilidades**: o usuário digita quanto quer gastar
(e quantas pessoas teria um bolão) e vê o **mesmo dinheiro** jogado de quatro
jeitos, com a chance de ganhar algum prêmio e a do prêmio principal de cada
um. A explicação de cada número fica sempre aberta na tela ("Como funciona");
os textos vêm do backend (`como`), junto com o método usado.

Passo a passo da conta:

1. `n = valor // preço` — quantas apostas simples o dinheiro compra (o troco
   vira `sobra`).
2. **Jogos simples espalhados**: `odds_carteira(n, espalhar=True)` (§6.5.3).
3. **Jogos simples ao acaso**: `1 − (1 − p)^n`, p = chance de um jogo simples.
4. **Uma aposta com mais dezenas**: o maior k com `C(k, escolher) ≤ n`; chance
   exata pela hipergeométrica de `odds(k)` (§6.4).
5. **Bolão de P pessoas**: o grupo compra `P · n` jogos espalhados; a chance é
   a do grupo e cada prêmio é dividido por P (o custo mostrado é a cota).
6. **Prêmio principal**: `combinações cobertas / C(total, sorteadas)` — igual
   para todo formato de mesmo custo.

`melhor_ganhar_algo` aponta, entre os jeitos de jogar sozinho, o de maior
chance de ganhar algo (o bolão fica de fora: é outro volume de dinheiro).
O retorno médio por real é idêntico em todas as linhas; o que muda é a
frequência dos prêmios. Referência (testada):

| Gasto | Aposta múltipla | Ganhar algo | Jogos simples espalhados | Ganhar algo |
| --- | --- | --- | --- | --- |
| Lotofácil R$ 56 | 16 dezenas | 22,16% | 16 jogos | 91,78% |
| Mega R$ 42 | 7 dezenas | 1 em 1.014 | 7 jogos | 1 em 328 |

### 6.5.3 Recomendação de estratégia (`stats.sinais_concurso_a_concurso`, `generator.recomendacao`)
O botão **"Qual estratégia usar?"** (Gerar jogos) mostra, para a quantidade de
jogos digitada: estratégia, Espalhar, anti-rateio, custo e chance de ganhar
algo. Só a estratégia depende do histórico; o resto são as contas fixas de
`odds_carteira` (Espalhar "faz diferença" a partir de meio ponto percentual).

A estratégia sai de um teste **concurso a concurso, sem olhar o futuro**: para
cada concurso (do 101º em diante), o sinal de cada estratégia é calculado só
com os anteriores — vezes que cada dezena saiu (Frequência) e concursos sem
sair (Atrasados) — e soma-se o sinal, menos a média, das dezenas que saíram.
Num sorteio honesto essa soma tem média zero e variância
`sorteadas · var · (total − sorteadas)/(total − 1)` (tirar dezenas sem repetir),
seja qual for o passado; somando os concursos, `z = soma / raiz(variância)`
segue a normal padrão. Níveis: z ≥ 3 "claro", ≥ 1,96 "fraco", ≤ −1,96
"contrário". `acertos_jogo` traduz em acertos: a média do jogo montado, em cada
concurso, com as `escolher` dezenas de sinal mais alto até ali.

Regra: recomenda a estratégia cujo sinal tem z ≥ 1,96 **e** cujo jogo acertou
mais que o acaso **além da margem de 95%** (`acima_do_acaso`; a de z maior, se
as duas passam); senão, Aleatório puro. Antes bastava passar do acaso por
qualquer valor, e um empate (Mega: 0,603 contra 0,600 ± 0,025) virava
recomendação da Frequência.
Balanceado não tem sinal por dezena para testar. A rota guarda o teste por
loteria até entrar concurso novo, então a recomendação acompanha cada sorteio.

Histórico até o concurso 3867 da Lotofácil / 3099 da Mega (dezembro de 2026):

| | z Frequência | jogo com as mais sorteadas | z Atrasados | jogo com as mais atrasadas | Recomenda |
| --- | --- | --- | --- | --- | --- |
| Lotofácil | 3,33 (claro) | 9,031 (acaso 9,000 ± 0,039) | 2,02 (fraco) | 8,996 | Aleatório |
| Mega | 2,88 (fraco) | 0,603 (acaso 0,600 ± 0,025) | −1,31 | 0,580 | Aleatório |

O sinal da Frequência aparece nos dois, mas vale no máximo centésimos de acerto
por jogo (em sorteio físico, pequenas diferenças entre as bolas bastam para
isso) e não se distingue do acaso no jogo montado. Em 60 históricos
sintéticos honestos, o z de cada sinal tem média ~0 e desvio ~1 (testado).

### 6.5.4 Qui-quadrado das frequências (`stats.chi_square_frequencias`)
Cada concurso tira `sorteadas` dezenas **sem repetir**, então a contagem de
uma dezena varia `n·p·(1−p)` (p = sorteadas/total), e não `n·p` como no
qui-quadrado de Pearson (bola devolvida ao globo); como as contagens somam
sempre `n·sorteadas`, a soma é multiplicada por `(total−1)/total`:

    χ² = Σ (contagem − n·p)² / (n·p·(1−p)) · (total−1)/total,   gl = total − 1

Com a fórmula de Pearson, um histórico 100% aleatório da Lotofácil dava χ²
médio de 10 (e não 24) e o teste praticamente nunca acusava desvio; na Mega,
53 em vez de 59. Corrigido: Lotofácil χ² = 56,9 (p = 0,0002) e Mega
χ² = 89,0 (p = 0,007) no histórico até 26/10/2026.

### 6.6 Métricas e termômetro (analysis.py)
- **Métricas por jogo**: soma, pares/ímpares, primos, fibonacci, múltiplos de
  3, moldura/miolo (volante 6×10: moldura = 1ª/última linha ou coluna),
  quadrantes, baixas (≤30)/altas, maior sequência consecutiva, terminações
  distintas, repetidas do concurso anterior.
- **Faixas históricas**: para cada indicador, distribuição sobre todo o
  histórico → min/max, média, desvio, percentis p05/p10/p90/p95. A faixa
  p10–p90 é a "faixa típica" usada como default dos filtros.
- **Score (0–100)**: média dos critérios; cada critério vale 100 se o valor cai
  na faixa típica, senão perde 35 pontos por desvio-padrão de distância.
  Classificações: ≥85 "muito dentro do padrão", ≥65 "dentro", ≥45 "um pouco
  fora", <45 "bem atípico". É uma medida de **tipicidade**, não de chance.

### 6.7 Raio-X (stats.py :: xray)
Corta o histórico em `draws[:idx]` (estritamente antes do concurso analisado),
recalcula frequência e atraso naquele instante, e reporta o ranking de cada
dezena sorteada + interseção com os "6 mais quentes" e "6 mais atrasados" da
véspera (tipicamente 0–1 de 6 — o esperado ao acaso é 0,6).

---

## 7. Deploy (Vercel + Turso)

- `vercel.json`: `buildCommand` compila o frontend (`frontend/dist` como
  `outputDirectory`); `functions` declara `api/index.py` com `maxDuration: 60`
  e `includeFiles: backend/data/**` (o seed vai junto da função); `rewrites`
  mandam `/api/(.*)` para a função.
- `api/index.py` insere `backend/` no `sys.path`, importa o `app` FastAPI e
  roda `init_db()` por cold start (idempotente).
- **Variáveis de ambiente na Vercel**: `TURSO_DATABASE_URL` e
  `TURSO_AUTH_TOKEN` (sem elas o backend cai para SQLite em disco efêmero —
  os dados somem entre invocações; o status denuncia via `db_backend`).
- Primeira carga de dados: automática ao abrir o site (ou botão
  **Sincronizar**), com seed embutido + espelhos GitHub; o cron diário mantém
  em dia. Opcional: `backend/seed_turso.py` rodado da máquina do usuário (IP
  residencial alcança a Caixa).
- Variável opcional `CRON_SECRET`: restringe o `/api/cron/sync` à Vercel.
- Cada push na branch dispara redeploy automático.

## 8. Rodando localmente e testes

```bash
# backend (porta 8000) — auto-carrega o seed de 2.994 concursos
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload

# frontend (porta 5173, proxy /api -> 8000)
cd frontend && npm install && npm run dev

# testes (25)
cd backend && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest
```

Variáveis úteis: `MEGASENA_DB_PATH` (caminho do SQLite), `MEGASENA_AUTOSEED=0`
(desliga a carga automática do seed), `TURSO_DATABASE_URL`/`TURSO_AUTH_TOKEN`
(ativam o backend Turso).

## 9. Limitações conhecidas e decisões de design

1. **Frescor dos dados**: o servidor depende dos espelhos (atualizados uma
   vez por dia) e do cron diário; o resultado de minutos atrás só entra
   quando alguém logado abre o site (fase navegador→Caixa). Se um espelho
   parar, o outro e o navegador seguram; se a Caixa bloquear também o CORS
   do navegador, restam os espelhos e `seed_turso.py`/CSV manual.
2. **Apostas no localStorage**: não sincronizam entre aparelhos (mitigação:
   exportar/importar backup). Escolha deliberada para evitar auth/banco de
   dados de usuário.
3. **HashRouter** (`/#/rota`): dispensa configuração de rewrites SPA em
   qualquer host, ao custo estético da URL.
4. **Fechamento reduzido é heurístico** (guloso): não é o mínimo teórico de
   jogos, mas a garantia anunciada é sempre verificada por força bruta antes
   de responder.
5. **Limites de tamanho** (k≤11 completa, k≤15 reduzido, lotes de 200 no sync)
   existem para caber no `maxDuration` de 60s da função serverless.
6. **Datas ausentes**: se algum concurso entrar sem data (fontes antigas), o
   sync re-busca automaticamente esses concursos para completar.

## 10. Histórico de commits (resumo da evolução)

1. `a9ed186` scaffold monorepo (FastAPI + React/Vite/Tailwind)
2. `f4bc83a` config inicial de deploy multi-service (depois substituída)
3. `ca74b7b` fontes de dados + cache SQLite + sync incremental + CSV
4. `00e443b` estatísticas + gráficos + raio-X (correção do HashRouter)
5. `9513d63` geração (4 estratégias) + odds + anti-rateio
6. `f970976` meus jogos (manual×app), conferência, comparativo, backtest, 20 dezenas
7. `d51a2d2` polimento de UI/performance + README
8. `aa754e5` deploy single-project no Vercel + Turso como banco de produção
9. `56b6b91` maxDuration 60s
10. `60be73c` histórico embutido como fallback do sync
11. `b7522fa` fonte maickon (GitHub) com 2.994 concursos datados
12. `8eb347e` **Fábrica de números** (gerador avançado, fechamento, termômetro)
