# Desvio: conferência de vocabulário da extração ampla (emancipação)

**Registro:** 27/11/2026 18:26, antes de rodar a varredura.

**Motivo.** A regra ampla R1, registrada em 04/11/2026, mantém o ato que contém "consolid" e "assentamento". Um ato que emancipe projeto de assentamento sem a palavra "consolid" ficaria fora da extração, e a afirmação de que nenhum ato de consolidação foi publicado depois de 2004 depende dela.

**Regra.** O script `extrai_dou_emancipacao.py` (sha256 b4007a118bf9fd538636a9108ddfc9376219e7cec78c511af6a3526ea9ae55c5) percorre as mesmas 298 coleções mensais da Seção 1, de 2002 a 2026, com as mesmas funções de leitura e limpeza de `extrai_dou_amplo.py`, e mantém o ato que contém "emancip" e "assentamento" e é do INCRA (categoria do ato ou menção a "colonização e reforma agrária" ou à sigla). Cada ato mantido traz a marca de já ter sido mantido ou não pela R1.

**Como se lê.** Os atos mantidos pela R3 e não pela R1 são lidos por inteiro. Se algum decidir a emancipação ou a consolidação de projeto nomeado, ele entra no conjunto de atos da hipótese sobre atos publicados como resultado deste desvio, relatado ao lado do resultado registrado. Se nenhum decidir, a afirmação de ausência depois de 2004 passa a valer também para o vocabulário de emancipação.

**O que não muda.** A regra registrada, a recuperação registrada (0,72) e o resultado da leitura exaustiva de 27/11/2026.

## Resultado (27/11/2026 18:29)

A varredura leu 2.105.173 artigos em 297 coleções e manteve 135 atos pela R3, 88 deles já mantidos pela R1 e 47 novos. Os 47 foram lidos no trecho em torno do termo e conferidos por padrão de decisão ("declarou emancipado o projeto", "fica emancipado", "emancipação do projeto"). Nenhum decide a emancipação ou a consolidação de projeto nomeado. São emancipação civil de menores nas regras de seleção de beneficiários, ações orçamentárias com "Emancipação de Projetos de Assentamento" no nome, emancipação de municípios, menções a projetos já emancipados e uma retificação de 14/11/2014 que corrige o município de uma resolução de 23/03/1999, a qual declarou emancipado o PA Sucuriú. Nos 135 atos, a fórmula de decisão só aparece em ato de 2002, já mantido pela R1. A afirmação de que nenhum ato de consolidação foi publicado depois de 2004 vale também para o vocabulário de emancipação.
