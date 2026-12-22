"""Traduções para português dos textos do jogo que o site mostra (o jogo não tem PT).

Usado por build_cyber_sleuth_ce_data.py. Nomes (skills, Support Skills) ficam em inglês, como no resto
do site; só as descrições são traduzidas. Abreviações de stats (ATK, DEF, INT, SPD, ACU, EVA, CRT)
ficam como no jogo.
"""
from __future__ import annotations

import re

ELEMENTOS = {"Neutral": "Neutro", "Fire": "Fogo", "Water": "Água", "Plant": "Planta", "Electric": "Elétrico",
             "Earth": "Terra", "Wind": "Vento", "Light": "Luz", "Dark": "Trevas"}

# descrição da Support Skill por id (supportSkill do baseStats)
SUPPORT_PT = {
    "1": "Aumenta o ATK em 15%.",
    "2": "Aumenta o DEF em 15%.",
    "3": "Aumenta o INT em 15%.",
    "4": "Aumenta o SPD em 15%.",
    "5": "Aumenta o ACU em 15%.",
    "6": "Aumenta o EVA em 7%.",
    "7": "Aumenta o CRT em 15%.",
    "8": "Aumenta em 15% o dano de skills Neutro.",
    "9": "Aumenta em 15% o dano de skills Fogo.",
    "10": "Aumenta em 15% o dano de skills Água.",
    "11": "Aumenta em 15% o dano de skills Planta.",
    "12": "Aumenta em 15% o dano de skills Elétrico.",
    "13": "Aumenta em 15% o dano de skills Terra.",
    "14": "Aumenta em 15% o dano de skills Vento.",
    "15": "Aumenta em 15% o dano de skills Luz.",
    "16": "Aumenta em 15% o dano de skills Trevas.",
    "17": "Impede envenenamento.",
    "18": "Impede confusão.",
    "19": "Impede paralisia.",
    "20": "Impede sono.",
    "21": "Impede atordoamento.",
    "22": "Impede Dot.",
    "23": "Impede morte instantânea.",
    "24": "10% de chance de envenenar o alvo ao atacar.",
    "25": "10% de chance de confundir o alvo ao atacar.",
    "26": "10% de chance de paralisar o alvo ao atacar.",
    "27": "10% de chance de fazer o alvo dormir ao atacar.",
    "28": "10% de chance de atordoar o alvo ao atacar.",
    "29": "10% de chance de aplicar Dot no alvo ao atacar.",
    "30": "10% de chance de matar o alvo instantaneamente ao atacar.",
    "31": "Aumenta em 10% a chance de combos acontecerem e continuarem.",
    "32": "Facilita fugir da batalha.",
    "33": "Aumenta a EXP ganha nas batalhas.",
    "34": "Aumenta o YEN ganho nas batalhas.",
    "35": "Aumenta a chance de inimigos deixarem itens.",
    "36": "Aumenta o scan em 10%.",
    "37": "Aumenta em 5% os efeitos de aumento de stats recebidos.",
    "38": "Diminui em 5% os efeitos de redução de stats recebidos.",
    "39": "Recupera 6% do HP máximo a cada turno.",
    "40": "Recupera 5% do SP máximo a cada turno.",
    "41": "Aumenta em 20% os efeitos de recuperação de HP.",
    "42": "Aumenta em 20% o dano causado, mas também aumenta em 20% o dano recebido.",
    "43": "Aumenta o ATK em 20% quando o HP fica abaixo de 50%.",
    "44": "Reduz em 15% o dano físico recebido.",
    "45": "Aumenta em 50% o dano causado aos Royal Knights.",
    "46": "Garante que você aja primeiro na batalha. (Só afeta quem tem a skill.)",
    "47": "Aumenta ACU e EVA em 5%, e CRT em 10%.",
    "48": "Aumenta o SPD em 10% e o dano de skills Fogo e Luz em 10%.",
    "49": "Aumenta o DEF em 10% e o dano de skills Água e Trevas em 10%.",
    "50": "Com HP acima de 50% do máximo, um golpe fatal deixa você com 1 de HP.",
    "51": "Reduz em 10% o dano recebido.",
    "52": "Reduz pela metade a chance de receber status anormais.",
    "53": "Aumenta ATK, DEF, INT e SPD em 5%.",
    "54": "Aumenta ATK e INT em 10%.",
    "55": "Aumenta em 10% o dano de skills Fogo e Vento.",
    "56": "Reduz em 20% o SP gasto pelas skills.",
    "57": "Aumenta EVA e CRT em 5%, e SPD em 10%.",
    "58": "Aumenta o ATK em 50% quando o HP fica abaixo de 10%.",
    "59": "Tem 10% de chance de reduzir em 75% o dano recebido.",
    "60": "Aumenta em 15% o dano contra atributos com afinidade favorável.",
    "61": "Aumenta o INT em 50% quando o HP fica abaixo de 25%.",
    "62": "Aumenta em 20% o HP e o SP recebidos por efeitos de absorção.",
    "63": "A cada turno, reduz o HP em 5% do máximo e aumenta o ATK em 5%.",
    "64": "Impede sono e tem 30% de chance de fazer o alvo dormir ao atacar.",
    "65": "30% de chance de matar o alvo instantaneamente ao atacar, se ele for abaixo de Ultimate.",
    "66": "Aumenta em 15% o dano contra alvos Mega ou acima.",
    "67": "Reduz em 10% o dano recebido de ataques físicos e o converte em SP.",
    "68": "Aumenta em 5% o dano de skills de todos os elementos.",
    "69": "Reduz em 10% o dano recebido de ataques mágicos e o converte em HP.",
    "70": "Aumenta DEF e INT em 10%.",
    "71": "Aumenta ATK e SPD em 10%.",
    "72": "Reduz em 15% o dano recebido de espécies com afinidade desfavorável.",
    "73": "Aumenta em 10% o dano de skills Luz e Trevas e em 10% os efeitos de recuperação de HP.",
    "74": "Recupera 3% do HP e do SP máximos a cada turno.",
    "75": "Aumenta ACU e EVA em 1%.",
    "76": "Aumenta SPD e EVA em 25% quando o HP fica abaixo de 25%.",
    "77": "Aumenta em 10% o dano de skills Água e Luz.",
    "78": "Aumenta em 30% o SP recebido por efeitos de absorção.",
    "79": "Aumenta o ATK em 10% e em 30% o HP recebido por efeitos de absorção.",
    "80": "Aumenta ACU e CRT em 10%.",
    "81": "Aumenta em 30% o dano causado, mas também aumenta em 30% o dano recebido.",
    "82": "Aumenta em 10% o dano de skills Vento e Luz.",
    "83": "Aumenta em 50% o dano mágico recebido, mas também aumenta o ATK em 25%.",
    "84": "Aumenta em 20% o dano físico recebido, mas também aumenta o INT em 13%.",
    "85": "Aumenta em 10% o dano de skills Elétrico e Vento.",
    "86": "Recupera 5% do HP máximo a cada turno e aumenta em 20% o HP recebido por efeitos de absorção.",
    "87": "Reduz pela metade a chance de morte instantânea e aumenta o CRT em 10%.",
    "88": "Aumenta em 25% o HP recebido por efeitos de absorção.",
    "89": "Reduz em 10% o dano recebido de confrontos desfavoráveis e o converte em SP.",
    "90": "Aumenta ATK, DEF, INT e SPD em 10%.",
    "91": "Aumenta o SPD em 20%, mas reduz o ATK em 10%.",
    "92": "Aumenta o ATK em 20%, mas reduz o SPD em 10%.",
    "93": "Aumenta em 8% o dano de skills Fogo, Vento, Planta e Terra.",
    "94": "Aumenta em 8% o dano de skills Elétrico, Água, Luz e Trevas.",
    "95": "Aumenta ATK e INT em 10%, e o dano de skills Luz em 10%.",
    "96": "Ao receber dano, 5% de chance de aumentar o ATK e diminuir o DEF em 50%.",
    "97": "Aumenta em 10% o SPD e o dano de skills Vento.",
    "98": "Aumenta em 10% o ATK e o dano de skills Terra.",
    "99": "Aumenta em 10% o dano causado.",
    "100": "Reduz em 10% o dano recebido.",
    "101": "Aumenta um pouco a EXP das batalhas e reduz em 5% o dano recebido.",
    "102": "Aumenta em 8% o ATK e a chance de combos.",
    "103": "Reduz em 10% a chance de receber status anormais e recupera 5% do HP a cada turno.",
    "104": "Aumenta em 10% o dano de skills Luz e Trevas.",
    "105": "Aumenta em 25% o HP recebido por absorção e em 10% o dano de skills Trevas.",
    "106": "Aumenta a EXP ganha nas batalhas.",
    "107": "Aumenta em 10% o ATK e o dano de skills Fogo e Trevas.",
    "108": "Diminui muito o EVA, mas também reduz em 15% o dano recebido.",
    "109": "Reduz em 15% o SP gasto pelas skills.",
    "110": "Reduz em 30% a chance de receber status anormais.",
    "111": "Aumenta em 10% o CRT e a chance de combos.",
    "112": "Aumenta em 50% o dano causado aos Royal Knights.",
    "113": "Aumenta em 5% o dano causado e diminui em 5% o dano recebido.",
    "114": "Aumenta o yen ganho nas batalhas e garante a fuga da batalha quando possível.",
    "115": "Aumenta ATK e CRT em 10%.",
    "116": "Aumenta em 20% o dano de skills Neutro, mas diminui em 10% o das outras skills.",
}

# frases das descrições das skills próprias (signature), com os números trocados por N e o elemento
# por EL; os N do português aparecem na mesma ordem do inglês
FRASES_PT = {
    "Abnormal status: N%; instant death: N%": "Status anormal: N%; morte instantânea: N%",
    "Absorbs N% damage as HP.": "Absorve N% do dano como HP.",
    "Absorbs N% of the damage as HP.": "Absorve N% do dano como HP.",
    "Accuracy of N%.": "Precisão de N%.",
    "Always hits and undoes any stat reductions.": "Sempre acerta e desfaz reduções de stats.",
    "Always hits.": "Sempre acerta.",
    "Cannot move from recoil for one turn.": "Fica um turno sem agir por causa do recuo.",
    "Causes knockback.": "Empurra o alvo para trás na ordem.",
    "Confuses target.": "Confunde o alvo.",
    "Counters any physical or magic attacks.": "Contra-ataca qualquer ataque físico ou mágico.",
    "Crystallizing attack occurs at random.": "Às vezes cristaliza o alvo.",
    "DEF-penetrating extra strong EL attack on one foe.":
        "Ataque de EL extremamente forte que ignora DEF, em um inimigo.",
    "DEF-penetrating medium EL attack on all foes.": "Ataque de EL médio que ignora DEF, em todos os inimigos.",
    "DEF-penetrating medium EL attack on one foe.": "Ataque de EL médio que ignora DEF, em um inimigo.",
    "DEF-penetrating strong EL attack on all foes.": "Ataque de EL forte que ignora DEF, em todos os inimigos.",
    "DEF-penetrating strong EL attack on one foe.": "Ataque de EL forte que ignora DEF, em um inimigo.",
    "Damage tends to fluctuate.": "O dano costuma variar.",
    "Decreases ATK by N%.": "Diminui o ATK em N%.",
    "Decreases DEF by N%.": "Diminui o DEF em N%.",
    "Decreases INT by N%.": "Diminui o INT em N%.",
    "Decreases one foe's DEF by N% and inflicts Confusion.": "Diminui o DEF de um inimigo em N% e o confunde.",
    "Fixed damage of N to all foes.": "Dano fixo de N em todos os inimigos.",
    "Fixed damage of N to one foe.": "Dano fixo de N em um inimigo.",
    "Four magic attacks, N EL damage to one foe.": "Quatro ataques mágicos, N de dano de EL em um inimigo.",
    "Has a N% chance to inflict Poison, Confusion and Paralysis on all foes.":
        "N% de chance de envenenar, confundir e paralisar todos os inimigos.",
    "Heals HP for all Battle Digimon and remove all abnormal statuses.":
        "Cura o HP de todos os Digimon em batalha e remove todos os status anormais.",
    "Heals one ally's HP and increases ATK, DEF and INT by N%.":
        "Cura o HP de um aliado e aumenta ATK, DEF e INT em N%.",
    "INT-penetrating extra strong EL attack on one foe.":
        "Ataque de EL extremamente forte que ignora INT, em um inimigo.",
    "INT-penetrating medium EL attack on all foes.": "Ataque de EL médio que ignora INT, em todos os inimigos.",
    "INT-penetrating medium EL attack on one foe.": "Ataque de EL médio que ignora INT, em um inimigo.",
    "INT-penetrating strong EL attack on one foe.": "Ataque de EL forte que ignora INT, em um inimigo.",
    "Increases ATK by N%.": "Aumenta o ATK em N%.",
    "Increases DEF by N%.": "Aumenta o DEF em N%.",
    "Increases INT by N%.": "Aumenta o INT em N%.",
    "Increases SPD by N%.": "Aumenta o SPD em N%.",
    "Increases own DEF by N%.": "Aumenta o próprio DEF em N%.",
    "Inflicts Poison.": "Envenena.",
    "Instantly kills one foe with N% accuracy.": "Mata um inimigo instantaneamente, com N% de precisão.",
    "Knocks back target.": "Empurra o alvo para trás na ordem.",
    "Magic attack, N EL damage to all and absorbs N% of the damage as HP.":
        "Ataque mágico, N de dano de EL em todos e absorve N% do dano como HP.",
    "Magic attack, N EL damage to all foes.": "Ataque mágico, N de dano de EL em todos os inimigos.",
    "Magic attack, N EL damage to one foe, N% of damage restored as HP.":
        "Ataque mágico, N de dano de EL em um inimigo, N% do dano volta como HP.",
    "Magic attack, N EL damage to one foe.": "Ataque mágico, N de dano de EL em um inimigo.",
    "N magic attacks, N EL damage to all foes.": "N ataques mágicos, N de dano de EL em todos os inimigos.",
    "N magic attacks, N EL damage to one foe.": "N ataques mágicos, N de dano de EL em um inimigo.",
    "N physical attacks, N EL damage to a foe and absorbs N% of the damage as HP.":
        "N ataques físicos, N de dano de EL em um inimigo e absorve N% do dano como HP.",
    "N physical attacks, N EL damage to a foe.": "N ataques físicos, N de dano de EL em um inimigo.",
    "N physical attacks, N EL damage to all foes.": "N ataques físicos, N de dano de EL em todos os inimigos.",
    "N physical attacks, N EL damage to all.": "N ataques físicos, N de dano de EL em todos.",
    "N physical attacks, N EL damage to one foe.": "N ataques físicos, N de dano de EL em um inimigo.",
    "N physical attacks, N EL damage to one.": "N ataques físicos, N de dano de EL em um.",
    "N% accuracy and tends to critical often.": "N% de precisão e costuma dar crítico.",
    "N% accuracy, tends to critical more often.": "N% de precisão, dá crítico com mais frequência.",
    "N% accuracy.": "N% de precisão.",
    "N% chance increasing SPD N%.": "N% de chance de aumentar o SPD em N%.",
    "N% chance of Instant Death.": "N% de chance de morte instantânea.",
    "N% chance of confusing or paralyzing.": "N% de chance de confundir ou paralisar.",
    "N% chance of confusing target.": "N% de chance de confundir o alvo.",
    "N% chance of crystallizing target.": "N% de chance de cristalizar o alvo.",
    "N% chance of dotting target.": "N% de chance de aplicar Dot no alvo.",
    "N% chance of increasing ATK by N%.": "N% de chance de aumentar o ATK em N%.",
    "N% chance of increasing DEF by N%.": "N% de chance de aumentar o DEF em N%.",
    # erro de inglês do próprio jogo (Golden Triangle)
    "N% chance of increases base stats by N%.": "N% de chance de aumentar os stats básicos em N%.",
    "N% chance of increasing INT by N%.": "N% de chance de aumentar o INT em N%.",
    "N% chance of increasing SPD by N%.": "N% de chance de aumentar o SPD em N%.",
    "N% chance of increasing base stats by N%.": "N% de chance de aumentar os stats básicos em N%.",
    "N% chance of inflicting Bug.": "N% de chance de aplicar Bug.",
    "N% chance of inflicting Crystallization.": "N% de chance de cristalizar.",
    "N% chance of inflicting Paralysis.": "N% de chance de paralisar.",
    "N% chance of inflicting poison.": "N% de chance de envenenar.",
    "N% chance of instantly killing target.": "N% de chance de matar o alvo instantaneamente.",
    "N% chance of paralyzing target.": "N% de chance de paralisar o alvo.",
    "N% chance of paralyzing.": "N% de chance de paralisar.",
    "N% chance of poisoning target.": "N% de chance de envenenar o alvo.",
    "N% chance of putting target to sleep.": "N% de chance de fazer o alvo dormir.",
    "N% chance of reducing INT by N%.": "N% de chance de reduzir o INT em N%.",
    "N% chance of reducing base stats by N%.": "N% de chance de reduzir os stats básicos em N%.",
    "N% chance of reducing target's ATK by N%.": "N% de chance de reduzir o ATK do alvo em N%.",
    "N% chance of reducing target's DEF by N%.": "N% de chance de reduzir o DEF do alvo em N%.",
    "N% chance of reducing target's INT by N%.": "N% de chance de reduzir o INT do alvo em N%.",
    "N% chance of reducing target's SPD by N%.": "N% de chance de reduzir o SPD do alvo em N%.",
    "N% chance of stunning and tends to critical.": "N% de chance de atordoar e costuma dar crítico.",
    "N% chance of stunning target.": "N% de chance de atordoar o alvo.",
    "N% chance to inflict each abnormal status.": "N% de chance de aplicar cada status anormal.",
    "N% chance to poison.": "N% de chance de envenenar.",
    "N% chance to stun.": "N% de chance de atordoar.",
    "N% of damage restored as HP.": "N% do dano volta como HP.",
    "N-N physical attacks, N EL damage to all foes.": "N a N ataques físicos, N de dano de EL em todos os inimigos.",
    "N-N physical attacks, N EL damage to one foe, with N% of damage restored as HP.":
        "N a N ataques físicos, N de dano de EL em um inimigo, e N% do dano volta como HP.",
    "N-N physical attacks, N EL damage to one foe.": "N a N ataques físicos, N de dano de EL em um inimigo.",
    "Nullifies any damage received until next turn.": "Anula todo dano recebido até o próximo turno.",
    "Nullifies damage received to all allies until next turn and prevents any abnormal statuses.":
        "Anula o dano recebido por todos os aliados até o próximo turno e impede status anormais.",
    "Nullifies damage received until next turn.": "Anula o dano recebido até o próximo turno.",
    "Nullifies target's support skills.": "Anula as Support Skills do alvo.",
    "Physical attack, N EL damage to a foe, absorbs N% as HP.":
        "Ataque físico, N de dano de EL em um inimigo, absorve N% como HP.",
    "Physical attack, N EL damage to a foe.": "Ataque físico, N de dano de EL em um inimigo.",
    "Physical attack, N EL damage to all and absorbs N% of the damage as HP.":
        "Ataque físico, N de dano de EL em todos e absorve N% do dano como HP.",
    "Physical attack, N EL damage to all foes.": "Ataque físico, N de dano de EL em todos os inimigos.",
    "Physical attack, N EL damage to all.": "Ataque físico, N de dano de EL em todos.",
    "Physical attack, N EL damage to one": "Ataque físico, N de dano de EL em um inimigo.",
    "Physical attack, N EL damage to one foe and absorbs N% of the damage as HP.":
        "Ataque físico, N de dano de EL em um inimigo e absorve N% do dano como HP.",
    "Physical attack, N EL damage to one foe, with N% of damage restored as HP.":
        "Ataque físico, N de dano de EL em um inimigo, e N% do dano volta como HP.",
    "Physical attack, N EL damage to one foe.": "Ataque físico, N de dano de EL em um inimigo.",
    "Prevents any abnormal statuses in all allies.": "Impede status anormais em todos os aliados.",
    "Receive damage equal to N% of HP from recoil.": "Recebe de recuo dano igual a N% do HP.",
    "Receive recoil damage equal to N% of HP.": "Recebe de recuo dano igual a N% do HP.",
    "Reduce HP of one foe by N%.": "Reduz o HP de um inimigo em N%.",
    "Reduces HP of all foes by N%.": "Reduz o HP de todos os inimigos em N%.",
    "Reduces all stats of one foe by N% and decreases combo rate.":
        "Reduz todos os stats de um inimigo em N% e diminui a chance de combo.",
    "Reduces one foe's HP by N%": "Reduz o HP de um inimigo em N%.",
    "Reduces one foe's HP by N%.": "Reduz o HP de um inimigo em N%.",
    "Reduces target's DEF by N%.": "Reduz o DEF do alvo em N%.",
    "Reduces target's INT by N%.": "Reduz o INT do alvo em N%.",
    "Removes all abnormal statuses.": "Remove todos os status anormais.",
    "Removes basic status debuffs.": "Remove as reduções dos stats básicos.",
    "Stuns target.": "Atordoa o alvo.",
    "Takes a stance that counters any physical or magic attacks.":
        "Fica em guarda e contra-ataca qualquer ataque físico ou mágico.",
    "Tends to critical more often": "Dá crítico com mais frequência.",
    "Tends to critical more often.": "Dá crítico com mais frequência.",
    "Tends to critical often.": "Costuma dar crítico.",
    "Two physical attacks, N EL damage to one foe.": "Dois ataques físicos, N de dano de EL em um inimigo.",
    "Undoes ACU, EVA or CRT boosts on target.": "Desfaz aumentos de ACU, EVA ou CRT do alvo.",
    "Undoes base stat boosts on target.": "Desfaz aumentos dos stats básicos do alvo.",
    "Undoes stat boosts on target.": "Desfaz aumentos de stats do alvo.",
}

_NUM = re.compile(r"\d+")
_EL = re.compile(r"\b(" + "|".join(ELEMENTOS) + r")\b", re.IGNORECASE)


def frases(texto: str) -> list[str]:
    """Separa uma descrição do jogo em frases (as quebras de linha do jogo são só para caber na tela)."""
    return [f for f in re.split(r"(?<=\.)\s+", " ".join(texto.split())) if f]


def _preenche(modelo: str, nums: list[str], els: list[str]) -> str:
    """Troca os N e EL do modelo pelos números e elementos, na ordem."""
    it_n, it_e = iter(nums), iter(els)
    return re.sub(r"\bN\b|\bEL\b", lambda m: next(it_n) if m.group() == "N" else next(it_e), modelo)


def traduz_skill(texto: str) -> tuple[str, list[str]]:
    """Traduz a descrição de uma skill frase a frase. Devolve o texto e as frases sem tradução."""
    pt, faltam = [], []
    for f in frases(texto):
        nums = _NUM.findall(f)
        els = [ELEMENTOS[e.capitalize()] for e in _EL.findall(f)]
        chave = _EL.sub("EL", _NUM.sub("N", f))
        alvo = FRASES_PT.get(chave)
        if alvo is None:
            faltam.append(chave)
            pt.append(f)
            continue
        pt.append(_preenche(alvo, nums, els))
    return " ".join(pt), faltam
