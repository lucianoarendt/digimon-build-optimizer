# Regras do Cyber Sleuth CE usadas pelo otimizador

## Confirmadas pelos dados do jogo

- **Estágios**: baby (In-Training I), in_training, rookie, champion, ultimate, mega, ultra.
- **Evoluções**: `evolves_to` / `evolves_from`. Devolver = andar no sentido contrário de uma aresta.
- **Requisitos para digievoluir para X**: `requirements` de X (nível, HP, SP, ATK, DEF, INT, SPD, ABI, CAM).
  `special_requirement` marca item, quest, DNA, Mode Change etc.
- **Skills herdáveis**: cada espécie ensina a skill ao atingir o nível indicado em `skills`.
  Ex.: Lilithmon aprende Spirit Drain no nível 35.
- **EXP**: cada espécie usa uma curva (`exp_curve`); a tabela dá a EXP acumulada para os níveis 1..99.
- **Nível máximo base** da espécie: `max_level`.

## Ganho de ABI (fórmulas da comunidade, L = nível antes da troca, arredonda para baixo)

| Estágio atual | Digievoluir | Devolver |
|---|---|---|
| Baby | 0 + (L+5)/10 | não dá |
| In-Training | 1 + L/10 | 1 + L/5 |
| Rookie | 1 + (L+5)/10 | 2 + L/5 |
| Champion | 2 + L/10 | 3 + L/5 |
| Ultimate | 2 + (L+5)/10 | 4 + L/5 |
| Mega | 3 + L/10 | 5 + L/5 |
| Ultra | não dá | 6 + L/5 |

Saltos de mais de um estágio têm constantes próprias (ex.: Champion→Mega 4 + L/10, volta 9 + L/5;
Rookie→Mega 6 + L/10, volta 12 + L/5). ABI máximo: 200.

## A confirmar antes do passo 2

- [ ] O nível volta para 1 ao digievoluir **e** ao devolver?
- [ ] Como o nível máximo cresce (ex.: Lilithmon tem máximo base 60, mas outras megas ensinam skills no nível 80)?
- [ ] Há limite de skills herdáveis por Digimon?
- [ ] Stats (HP, INT, SPD...) entram como restrição ou assumimos que treino/farm resolve?
