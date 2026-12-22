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

Armor (Flamedramon, Magnamon, Rapidmon Armor), também do guia de ABI do Karyu Endan:

| Troca | Digievoluir | Devolver |
|---|---|---|
| Rookie ↔ Armor | 2 + L/10 | 4 + L/5 |
| Champion ↔ Armor (Guardromon Gold) | 0 + L/10 | 1 + L/5 |

Uma segunda fonte ([GameFAQs](https://gamefaqs.gamespot.com/boards/268808-digimon-story-cyber-sleuth-complete-edition/78358533))
dá (L+5)/10 para Champion → Armor; usamos a menor, para nunca prometer ABI a mais.

## Nível e nível máximo (confirmado pelo Luciano + guia de nível máximo)

- O nível volta para 1 ao digievoluir **e** ao devolver. Por isso cada passo do caminho é
  "upar a espécie atual até o nível L" (custo = EXP da curva da espécie até L) e trocar.
- Nível máximo base por estágio: Baby 5, In-Training 9, Rookie 15, Champion 25, Ultimate 40, Mega 60, Ultra 80
  (vem de `max_level` de cada espécie).
- O bônus de nível máximo acumula a cada troca (`extra`), e o máximo efetivo é `min(99, base + extra)`:
  - digievoluir: `extra += floor(L/5) + GenUp[estágio atual]`, GenUp = 3, 6, 9, 12, 15, 18 (Baby..Mega)
  - devolver: `extra += floor((L+X)/10) + GenDown[estágio atual]`, GenDown = 0, 1, 1, 2, 2, 3 (In-Training..Ultra),
    X = 5 se o estágio atual é In-Training, Champion ou Mega
  - Armor (mesmo tópico do GameFAQs, já descontando a base; Flamedramon 30, Magnamon e Rapidmon 60):
    Rookie → Armor `floor(L/5) + 12`, Champion → Armor `floor(L/5) + 3`; Armor → Rookie `floor(L/10) + 2`,
    Armor → Champion `floor((L+5)/10)`
- ABI não mexe no nível máximo.

## Stats

- Stats ganhos só upando: `floor((base + crescimento * (L - 1)) / 100)` (HP vezes 10), conferido contra a
  tabela de stats no nível 99 de todas as 343 espécies (sem contar os Armor). Personalidade (+5%) e equipamentos são ignorados.
- Se a espécie atual não atinge um requisito de stat nem no nível máximo, o otimizador digievolui no nível
  exigido e mostra quanto falta treinar no DigiFarm. Pontos de treino disponíveis: `ABI/2 + 50`
  (HP custa 1 ponto a cada 10). Se não couber, a evolução é descartada.
- Opção "Evitar caminhos que pedem treino": a evolução que pediria treino é descartada, a não ser que o
  déficit seja só em stats marcados como "treino que já está nos planos" (ex.: INT numa build que vai
  treinar INT de qualquer jeito). Com stats liberados, a evolução sai no menor nível em que os outros já
  batem só upando.

## Skills

- Até 20 skills aprendidas (contando 1 ou 2 signatures) e até 6 equipadas (contando signatures).
  O otimizador avisa quando o alvo não consegue equipar todas as skills pedidas.
- Skills que não foram pedidas podem ser esquecidas, então não limitam o caminho.

## CAM

- O limite vale para os requisitos de CAM das **digievoluções** do caminho. Devolver não exige CAM.
- Se não existe caminho com o limite pedido, o limite sobe para o menor valor de CAM que torna o alvo possível.

## Ainda não modelado

- Evoluções com requisito especial (item, DNA, Mode Change): desligadas por padrão (`--allow-special`). Os itens
  (Digi-Eggs e Espíritos) não são gastos, então o caminho pode repetir a digievolução.
- Miracle Meat e outras comidas de ABI: o otimizador só conta ABI de digievolução/devolução.
