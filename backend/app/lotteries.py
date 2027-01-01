"""Registro central das loterias suportadas (arquitetura de hub).

Tudo o que é específico de cada jogo fica descrito aqui, de forma que o
restante do backend (geração, conferência, estatística, busca, fechamento)
seja parametrizado por loteria em vez de assumir "6 de 60".

- mega  → Mega-Sena: escolhe 6 de 60 (1–60), sorteia 6.
- lofa  → Lotofácil: escolhe 15 de 25 (1–25), sorteia 15; premia 15/14/13/12/11.

Chaves de configuração:

- ``cols``            colunas do volante; ``linhas`` sai de ``total // cols``.
                      Define moldura/miolo em analysis.py.
- ``preco``           preço da aposta simples (usado no custo do fechamento).
- ``avancada``        habilita Fábrica (filtros, termômetro, fechamento).
- ``max_roda_completa``/``max_reduzida``  limites de dezenas no fechamento,
                      calibrados para o número de combinações não explodir.
"""

LOTERIAS: dict[str, dict] = {
    "mega": {
        "code": "mega",
        "nome": "Mega-Sena",
        "min_num": 1,
        "max_num": 60,
        "total": 60,
        "escolher": 6,   # dezenas numa aposta simples
        "max_escolher": 20,  # limite de dezenas por aposta (fechamento)
        "sorteadas": 6,  # dezenas sorteadas
        # faixas de premiação: nº de acertos -> rótulo
        "faixas": {6: "sena", 5: "quina", 4: "quadra"},
        "fonte": "megasena",   # slug nas APIs da Caixa/guidi
        "cols": 10,            # grade 6x10
        "preco": 6.00,
        "avancada": True,      # tem "Fábrica"/termômetro calibrados
        # Faixas de valor FIXO em regulamento (a Mega não tem: tudo é rateio).
        "premios_fixos": {},
        # Como a premiação é repartida. pool_pct = fatia da arrecadação que
        # volta como prêmio; o resto é repasse social e custeio (Lei 13.756/2018).
        "rateio": {
            "pool_pct": 43.35,
            "faixas": {6: 35.0, 5: 19.0, 4: 19.0},
            "reservas": {"acumulado final 5": 22.0, "Mega da Virada": 5.0},
        },
        "max_roda_completa": 11,   # C(11,6) = 462 jogos
        "max_reduzida": 15,        # C(15,6) = 5.005 combinações a cobrir
        # Não há mais uma flag fixa dizendo que "espalhar" sempre alcança a
        # zona gratuita aqui: isso valia para N pequeno (medido até ~20), mas
        # o gerador greedy (`_qualquer_espalhado` em generator.py) passa a
        # furar essa zona a partir de N≈25–40 — o código agora CHECA a
        # sobreposição real do lote em vez de supor.
        # A partir de quantos consecutivos o jogo vira "desenho no volante"
        # (padrão popular → risco de rateio). Marcar 6 de 60 raramente encosta
        # em 4 seguidos, então 4 já é suspeito.
        "consecutivos_populares": 4,
    },
    "lofa": {
        "code": "lofa",
        "nome": "Lotofácil",
        "min_num": 1,
        "max_num": 25,
        "total": 25,
        "escolher": 15,
        "max_escolher": 20,   # a Caixa aceita de 15 a 20 dezenas
        "sorteadas": 15,
        "faixas": {15: "15 acertos", 14: "14 acertos", 13: "13 acertos",
                   12: "12 acertos", 11: "11 acertos"},
        "fonte": "lotofacil",
        "cols": 5,             # grade 5x5
        "preco": 3.50,
        "avancada": True,
        # Valores fixos em regulamento — não dependem de rateio nem de quantos
        # ganhadores houve. Equivalem a 2x, 4x e 10x o preço da aposta.
        "premios_fixos": {11: 7.00, 12: 14.00, 13: 35.00},
        "rateio": {
            "pool_pct": 43.79,
            # percentuais do que sobra DEPOIS de pagas as faixas fixas
            "faixas": {15: 62.0, 14: 13.0},
            "reservas": {"concursos de final 0": 10.0, "Lotofácil da Independência": 15.0},
        },
        "max_roda_completa": 17,   # C(17,15) = 136 jogos
        "max_reduzida": 18,        # C(18,15) = 816 combinações a cobrir
        # Chance de levar ALGUM prêmio com N bilhetes espalhados pelo gerador.
        # (estratégia Aleatório; refazer se `generator._refinar` ou `gerar` mudar)
        # Aqui a "zona gratuita" (sobreposição <= 6) só é alcançável com 2
        # bilhetes: 15+15 dezenas em 25 forçam 5 coincidências, e a partir de 3
        # bilhetes a média das sobreposições passa de 6 obrigatoriamente. Logo
        # não há fórmula fechada, e estes valores foram MEDIDOS por enumeração
        # exata dos 3.268.760 sorteios possíveis (média de 12 conjuntos gerados
        # por jogo; ver docs §6.5.3). Comparar com bilhetes soltos
        # 1-(1-p)^N: 2 -> 20,06% · 5 -> 42,86% · 12 -> 73,90% · 20 -> 89,34%.
        "carteira_espalhada": {
            2: 0.211778, 3: 0.314388, 4: 0.400654, 5: 0.486906, 6: 0.550594,
            7: 0.614113, 8: 0.671086, 9: 0.717138, 10: 0.761842, 11: 0.796180,
            12: 0.829786, 13: 0.857923, 14: 0.880037, 15: 0.901684,
            16: 0.917759, 17: 0.932736, 18: 0.945132, 19: 0.955052,
            20: 0.964260,
        },
        # Marcar 15 de 25 SEMPRE gera sequências — não cabem 15 dezenas em 25
        # sem encostar. Medido nos 3.657 concursos do seed: 4+ seguidos saem em
        # 87% dos sorteios (usar o 4 da Mega marcaria quase todo jogo), 9+ em
        # 2,2% — a mesma ordem de raridade que o 4 representa na Mega (0,2%).
        "consecutivos_populares": 9,
    },
}

DEFAULT = "mega"


def get_loteria(code: str | None) -> dict:
    """Retorna a config da loteria; cai na Mega se o código for vazio/inválido."""
    return LOTERIAS.get((code or DEFAULT).lower(), LOTERIAS[DEFAULT])


def is_valid(code: str | None) -> bool:
    return (code or "").lower() in LOTERIAS


def numbers(cfg: dict) -> list[int]:
    """Pool completo de dezenas da loteria, em ordem."""
    return list(range(cfg["min_num"], cfg["max_num"] + 1))


def linhas(cfg: dict) -> int:
    """Linhas do volante (para moldura/miolo)."""
    return -(-cfg["total"] // cfg["cols"])  # divisão para cima


def faixa_maxima(cfg: dict) -> int:
    """Nº de acertos da faixa principal (sena, 15 acertos, ...)."""
    return max(cfg["faixas"])
