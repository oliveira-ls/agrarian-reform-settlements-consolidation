# Registros por hash do Artigo 3

Cada linha registra, com data, o SHA-256 de um registro feito antes de uma etapa da análise. O conteúdo fica com o líder do artigo e é publicado com o artigo. Qualquer pessoa pode conferir depois que o arquivo publicado gera o mesmo hash, o que mostra que ele já existia na data do commit.

| Data | Registro | Arquivo | SHA-256 |
| --- | --- | --- | --- |
| 05/11/2026 | Portão 6 do protocolo 2.1: o que se fixou na parte exploratória (penalização de H2, nós dos splines de H2 e H3, setor puro, modelo auxiliar da água e cargas da medida composta), antes de abrir a parte confirmatória | `registro_portao6.json` | `a6283d27c8e688a002fbb05b8231f092bec3c5983ba14707c7fbeb40695115ae` |
| 05/11/2026 | Texto do mesmo registro, com as regras de avaliação e os limites declarados | `registro_portao6.md` | `732b27fdae1fdaddbeb791311956f9e6df1c22112e389309b5b84dcf08e6dbb5` |
| 04/11/2026 | Portão 2: regra da extração ampla do XML do DOU, antes da varredura | `analise/dou/regra_extracao_ampla.md` | `2e0e58df99cc7f6950a243876d3c5034dd884dcfccd6dde99727935649ed5c3d` |
| 04/11/2026 | Script da mesma extração | `scripts/analysis/artigo_03/dou/extrai_dou_amplo.py` | `6790cdce367acf47daa4308ea5c5cdf6637ffd436fefff6b144b0e6a5b2fab99` |
| 04/11/2026 | Portão 2: amostra estratificada de 300 atos para leitura humana, antes do sorteio | `analise/dou/desvio_amostra_estratificada.md` | `72c9341d91ccd47181338f2c965a9b18f23de566fb3e9c0371d2f4d90dc9ed0b` |
| 04/11/2026 | Script do mesmo sorteio, com a máscara de CPF, RG, Siape e matrícula | `scripts/analysis/artigo_03/dou/sorteia_leitura.py` | `556b3ed6c2261addd42299f5ced4f74676519cb8698a71403f04eb0c50455112` |
| 04/11/2026 | Portão 2: leitura de todos os candidatos por agente local com auditoria humana, versão final do dia, com as decisões datadas, todas antes de qualquer resposta humana | `analise/dou/desvio_leitura_agente.md` | `02ef8a4d86095033077ed09010dd6bfa967335c58836325cf7b5b92c712db283` |
| 04/11/2026 | Script da leitura pelo agente, antes do piloto | `scripts/analysis/artigo_03/dou/leitura_agente.py` | `72bba9a0525cc9a3002e7b68adac376de08a58ddda947430ebed73d52a0b3a68` |
| 04/11/2026 | Portão 2: regra estreita de busca, antes de qualquer resposta humana e da aplicação aos candidatos | `analise/dou/regra_estreita.md` | `7771c7664ad820bff23896f7280c842e9f1b8a5f64afdf9454e863c0b6ca7f36` |
| 04/11/2026 | Script da regra estreita | `scripts/analysis/artigo_03/dou/regra_estreita.py` | `f365f1eedddea665b5568d18cdad6127a674e957ed2c8917b4890c0bc42a3d6c` |
| 04/11/2026 | Manifesto do portão 2 no momento dos registros, com os 16 arquivos da pasta de trabalho | `analise/dou/MANIFESTO.sha256` | `a75e8d52e220cc8d25e2f092c98d2450079ad4a6fc6a5cafc60a33257e91fda4` |
| 27/11/2026 | Portão 2: desvio para investigação exaustiva dos 44 atos de referência mantidos e sem ligação, antes de gerar qualquer candidato (seção final do registro) | `analise/dou/ligacao.md` | `57b116a853f3743a6781fc23edc863217b42aeb2ac7f29664d0ad14692801eb1` |
| 27/11/2026 | Portão 2: varredura do vocabulário de emancipação, antes de rodar | `analise/dou/desvio_vocabulario_emancipacao.md` | `49f79871d75920cfc0fec8195b7829349e613cc9b2422a0806b7293f57de0c97` |
| 27/11/2026 | Análise exploratória da visibilidade da saída no cadastro, antes do cálculo | `analise/dou/exploratoria_mecanismo_visibilidade.md` | `694518c23b53c6485bb7ea5500de9f13d268ad8840b53ce072efb4d296911442` |
| 27/11/2026 | Auditoria cega dos falsos negativos do modelo, antes de cada sorteio, com o resultado das duas amostras | `analise/dou/auditoria_falso_negativo.md` | `54bdb40bcf9a04176c02db4a5bc881b9294538480300a8a962534bd367aaada6` |
| 28/11/2026 | Auditoria cega dos falsos positivos do modelo, antes do sorteio, com o resultado | `analise/dou/auditoria_falso_positivo.md` | `b37f6bb0c1832d83503e1956fa54c750091b2e1fd54ec7b7138174e6566f00a8` |
| 28/11/2026 | Análise exploratória do desfecho material, antes do cálculo | `analise/dou/exploratoria_desfecho_material.md` | `eaa25643cb2a716072ca6386bd73bc612b68f0336d0629ecd5837aa7ccf4bd88` |
| 28/11/2026 | Análise exploratória da incerteza do afastamento não publicado, antes do cálculo, com o complemento da medida 1 | `analise/dou/exploratoria_incerteza_afastamento.md` | `759d595351ee3777ba9ac175139bd3d9ad221c47804f3f8089420c3dfab5e9c4` |
