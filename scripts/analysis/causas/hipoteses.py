#!/usr/bin/env python3
"""Causal hypotheses on why settlement projects do not reach what the norm foresees by the legal deadline.

One graph per hypothesis, drawn by the common method of grafos_causais.py, in this folder: roles decide the colour,
the treatment has a thick border, confounders are dashed, only arrows with a conferred source are drawn as documented.
DoWhy says, for each observation scenario, whether the effect is identifiable, and every minimal backdoor adjustment
set is listed. No data is used and nothing is estimated.

Usage: python hipoteses.py OUT_DIR
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grafos_causais  # noqa: E402

LUGAR = {"regiao": "confusão", "distancia_cidade": "confusão", "tamanho": "confusão", "ano_criacao": "confusão"}

HIPOTESES = {
    "H1": {
        "enunciado": "A entrada demorada da terra reduz a ocupação do projeto e deixa a infraestrutura não atendida",
        "tratamento": "tempo_entrada",
        "resultado": "infra_nao_atendida",
        "papeis": {"forma_obtencao": "gatilho", "tempo_entrada": "tratamento, primeira ordem", "ocupacao": "segunda ordem",
                   "infra_nao_atendida": "resultado", "lacuna_mapa": "medida", **LUGAR},
        "arestas": [("forma_obtencao", "tempo_entrada"), ("tempo_entrada", "ocupacao"), ("ocupacao", "infra_nao_atendida"),
                    ("tempo_entrada", "infra_nao_atendida"), ("lacuna_mapa", "infra_nao_atendida"),
                    ("regiao", "forma_obtencao"), ("regiao", "tempo_entrada"), ("regiao", "infra_nao_atendida"), ("regiao", "lacuna_mapa"),
                    ("ano_criacao", "forma_obtencao"), ("ano_criacao", "tempo_entrada"), ("ano_criacao", "infra_nao_atendida"),
                    ("distancia_cidade", "ocupacao"), ("distancia_cidade", "infra_nao_atendida"),
                    ("tamanho", "tempo_entrada"), ("tamanho", "infra_nao_atendida")],
        "dificeis": ["ocupacao"],
        "latentes": [],
    },
    "H2": {
        "enunciado": "A área mal regularizada atrasa a certificação e a titulação e mantém o registro fora do prazo legal",
        "tratamento": "divergencia_area",
        "resultado": "registro_fora_prazo",
        "papeis": {"divergencia_area": "tratamento, primeira ordem", "certificacao": "primeira ordem", "titulacao": "segunda ordem",
                   "registro_fora_prazo": "resultado", "regiao": "confusão", "tamanho": "confusão", "ano_criacao": "confusão"},
        "arestas": [("divergencia_area", "certificacao"), ("certificacao", "titulacao"), ("titulacao", "registro_fora_prazo"),
                    ("regiao", "divergencia_area"), ("regiao", "registro_fora_prazo"), ("tamanho", "divergencia_area"),
                    ("tamanho", "registro_fora_prazo"), ("ano_criacao", "divergencia_area"), ("ano_criacao", "registro_fora_prazo")],
        "dificeis": ["certificacao", "titulacao"],
        "latentes": [],
    },
    "H3": {
        "enunciado": "O crédito de instalação concedido às famílias viabiliza a infraestrutura do projeto",
        "tratamento": "credito_instalacao",
        "resultado": "infra_nao_atendida",
        "papeis": {"credito_instalacao": "tratamento, primeira ordem", "ocupacao": "segunda ordem", "infra_nao_atendida": "resultado", **LUGAR},
        "arestas": [("credito_instalacao", "ocupacao"), ("ocupacao", "infra_nao_atendida"), ("credito_instalacao", "infra_nao_atendida"),
                    ("regiao", "credito_instalacao"), ("regiao", "infra_nao_atendida"), ("ano_criacao", "credito_instalacao"),
                    ("ano_criacao", "infra_nao_atendida"), ("tamanho", "credito_instalacao"), ("tamanho", "infra_nao_atendida"),
                    ("distancia_cidade", "infra_nao_atendida")],
        "dificeis": ["credito_instalacao"],
        "latentes": [],
    },
    "H4": {
        "enunciado": "A infraestrutura não atendida leva ao afastamento da consolidação e mantém o registro fora do prazo legal",
        "tratamento": "infra_nao_atendida",
        "resultado": "registro_fora_prazo",
        "papeis": {"norma_consolidacao": "gatilho", "infra_nao_atendida": "tratamento, primeira ordem", "afastamento": "segunda ordem",
                   "registro_fora_prazo": "resultado", "regiao": "confusão", "ano_criacao": "confusão", "tamanho": "confusão",
                   "superintendencia": "confusão"},
        "arestas": [("norma_consolidacao", "afastamento"), ("infra_nao_atendida", "afastamento"), ("afastamento", "registro_fora_prazo"),
                    ("regiao", "infra_nao_atendida"), ("regiao", "registro_fora_prazo"), ("ano_criacao", "infra_nao_atendida"),
                    ("ano_criacao", "registro_fora_prazo"), ("tamanho", "infra_nao_atendida"), ("superintendencia", "registro_fora_prazo"),
                    ("superintendencia", "infra_nao_atendida")],
        "dificeis": [],
        "latentes": ["afastamento"],
    },
}

# Arrows with a conferred source. Every other arrow is a proposal still to be grounded.
ORIGEM = {
    ("forma_obtencao", "tempo_entrada"): "Norma: a desapropriação para reforma agrária segue procedimento judicial de rito sumário "
                                         "com contraditório especial (Lei Complementar 76/1993, art. 1º), o que as outras formas de obtenção não exigem",
    ("norma_consolidacao", "afastamento"): "Norma: a Superintendência Regional, por decisão fundamentada aprovada pela Diretoria de "
                                           "Desenvolvimento, poderá afastar a consolidação (IN Incra 106/2021, art. 7º, § 5º)",
}

ROTULO = {
    "forma_obtencao": "forma de obtenção\nda terra", "tempo_entrada": "tempo entre obter a\nterra e criar o projeto", "ocupacao": "ocupação\ndo projeto",
    "infra_nao_atendida": "infraestrutura\nnão atendida", "lacuna_mapa": "lacuna do\nmapa aberto", "regiao": "região",
    "distancia_cidade": "distância\nà cidade", "tamanho": "tamanho do\nprojeto", "ano_criacao": "ano de\ncriação",
    "divergencia_area": "divergência entre área\ndeclarada e medida", "certificacao": "certificação do\nperímetro e lotes", "titulacao": "titulação\niniciada",
    "registro_fora_prazo": "registro fora\ndo prazo legal", "credito_instalacao": "crédito de\ninstalação", "norma_consolidacao": "norma de\nconsolidação",
    "afastamento": "afastamento da\nconsolidação", "superintendencia": "superintendência\nregional",
}

ENUNCIADO = {
    "H1": "Hipótese 1 (H1). A entrada demorada da terra reduz a ocupação do projeto e deixa a infraestrutura não atendida.",
    "H2": "Hipótese 2 (H2). A área mal regularizada atrasa a certificação e a titulação e mantém o registro fora do prazo legal.",
    "H3": "Hipótese 3 (H3). O crédito de instalação concedido às famílias viabiliza a infraestrutura do projeto.",
    "H4": "Hipótese 4 (H4). A infraestrutura não atendida leva ao afastamento da consolidação e mantém o registro fora do prazo legal.",
}

CABECALHO = ("Hipóteses causais sobre por que os projetos de assentamento não cumprem o que a norma prevê no prazo legal\\l"
             "As condições do lugar entram como fatores de confusão. A judicialização entra só agregada, por não se ligar aos projetos.\\l"
             "Variáveis e setas são proposta de trabalho. Só as setas pretas, marcadas como documentadas, têm fonte normativa conferida.\\l")


if __name__ == "__main__":
    grafos_causais.executar(HIPOTESES, ORIGEM, ROTULO, ENUNCIADO, CABECALHO, Path(sys.argv[1]))
