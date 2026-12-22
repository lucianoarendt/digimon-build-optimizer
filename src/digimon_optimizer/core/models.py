"""Modelo de dados comum a todos os jogos.

Cada jogo fornece um GameData montado a partir do seu próprio JSON. O A* (passo 2)
só conhece estas classes e as regras do jogo (GameRules), nunca o formato de origem.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Species:
    id: str
    name: str
    stage: str
    max_level: int
    exp_curve: str
    memory: int
    requirements: dict[str, int]  # para digievoluir PARA esta espécie (level, abi, cam, hp...)
    special_requirement: bool  # item, quest, DNA etc. que não é numérico
    evolves_to: tuple[str, ...]
    evolves_from: tuple[str, ...]
    skills: dict[str, int] = field(default_factory=dict)  # skill id -> nível em que aprende
    base_stats: tuple[int, ...] = ()  # formato do jogo (ver regras do jogo)
    growth_type: str = ""
    signature_skills: int = 1
    attribute: str = ""  # vaccine, data, virus, free...
    type: str = ""

    @property
    def cam_required(self) -> int:
        return self.requirements.get("cam", 0)


@dataclass
class GameData:
    game: str
    title: str
    stages: list[str]
    exp_curves: dict[str, list[int]]  # EXP acumulada para atingir os níveis 1..N
    skills: dict[str, str]  # id -> nome
    species: dict[str, Species]
    growth: dict[str, list[int]] = field(default_factory=dict)
    # skill id -> tipo do ícone (neutral, fire, water, ..., heal, buff, debuff)
    skill_kinds: dict[str, str] = field(default_factory=dict)
    # Digimons que só ficam disponíveis depois de algo no jogo: nome da trava -> ids.
    # Ex.: "hackers_memory" no Cyber Sleuth CE (linha Arcadiamon, Espíritos Lendários...).
    locks: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # O que é o requisito especial de cada espécie (só para mostrar; a busca usa special_requirement).
    # id -> lista de {"kind": "hm"} | {"kind": "item", "item", "where": [{"game", "pt", "en"}]}
    #       | {"kind": "dna", "with": [ids]} | {"kind": "mode", "from": id}, todos com
    #       "sources": [{"name", "url"}] (de onde veio a informação)
    special: dict[str, list[dict]] = field(default_factory=dict)
    # Field Guide do jogo, na ordem dele: [{"no", "id", "name", "stage"}]. Pode ter entradas fora de `species`
    # (os Armor do Cyber Sleuth, stage "armor"). Vazio = o jogo não tem (a página usa as espécies).
    field_guide: list[dict] = field(default_factory=list)
    # Só para mostrar no site (a busca não usa). Support Skill e skills próprias (Special Moves):
    # support_skills: id -> {"name", "desc", "desc_pt"}; signature_moves: id -> {..., "kind", "sp"};
    # own_skills: espécie -> {"support": id, "signature": [ids]}
    support_skills: dict[str, dict] = field(default_factory=dict)
    signature_moves: dict[str, dict] = field(default_factory=dict)
    own_skills: dict[str, dict] = field(default_factory=dict)

    def locked_ids(self, locks) -> set[str]:
        return {sid for name in locks for sid in self.locks.get(name, ())}

    def without(self, ids: set[str]) -> GameData:
        """Cópia sem essas espécies: some das buscas, inclusive como destino de devolução."""
        species = {
            sid: replace(s, evolves_to=tuple(x for x in s.evolves_to if x not in ids),
                         evolves_from=tuple(x for x in s.evolves_from if x not in ids))
            for sid, s in self.species.items() if sid not in ids
        }
        return replace(self, species=species, locks={})

    def stage_index(self, stage: str) -> int:
        return self.stages.index(stage)

    def by_name(self, name: str) -> Species:
        key = name.strip().lower()
        for s in self.species.values():
            if s.name.lower() == key:
                return s
        raise KeyError(f"Digimon não encontrado: {name}")

    def skill_id(self, name: str) -> str:
        key = name.strip().lower()
        for sid, n in self.skills.items():
            if n.lower() == key:
                return sid
        raise KeyError(f"Skill não encontrada: {name}")

    def exp_to_level(self, species: Species, level: int) -> int:
        """EXP acumulada que a espécie precisa para chegar ao nível `level`."""
        return self.exp_curves[species.exp_curve][level - 1]
