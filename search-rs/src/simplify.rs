//! Caminhos com menos espécies diferentes, sem gastar uma batalha a mais.
//!
//! O A* acha o mínimo de batalhas `B`, mas costuma haver muitos caminhos empatados em `B`, e ele
//! escolhe um sem olhar quantas espécies diferentes aparecem. Aqui procuramos, entre os que gastam
//! no máximo `B` batalhas, um conjunto pequeno de espécies que baste.
//!
//! "Espécies diferentes" depende de tudo que já foi visitado, então o estado precisa do conjunto
//! inteiro e o problema exato explode. A busca é em feixe (beam): uma camada por batalha gasta, só os
//! `w` rótulos mais promissores por camada, repetindo com `w` maior. Só entram rótulos que ainda
//! cabem em `B` (a heurística do A* dá o mínimo de batalhas que falta). Quando nenhum rótulo foi
//! cortado por largura, o conjunto é o mínimo garantido; senão é o melhor achado no orçamento.
//! Tudo é contado em expansões, não em tempo: a mesma consulta dá sempre o mesmo caminho.

use crate::{levels_for, Problem, INF};
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap, VecDeque};

const WORDS: usize = 16;
/// Máximo de espécies que cabem no conjunto de bits.
const MAX_SPECIES: usize = WORDS * 64;
/// Larguras do feixe: 64, 256, 1024...
const FIRST_WIDTH: usize = 64;
const WIDTH_FACTOR: usize = 4;
/// Total de expansões (~100 ms de um núcleo inteiro no pior caso). Uma passada nova só começa se couber
/// no que sobra, supondo que ela cresce como a largura.
const BUDGET: usize = 30_000;

type Set = [u64; WORDS];

fn has(s: &Set, i: usize) -> bool {
    s[i >> 6] >> (i & 63) & 1 == 1
}

fn with(mut s: Set, i: usize) -> Set {
    s[i >> 6] |= 1 << (i & 63);
    s
}

fn is_subset(a: &Set, b: &Set) -> bool {
    a.iter().zip(b).all(|(x, y)| x & !y == 0)
}

fn count(s: &Set) -> u32 {
    s.iter().map(|w| w.count_ones()).sum()
}

/// Conjuntos já vistos. `to_target[id][v]` = quantas espécies novas, no mínimo, entram no conjunto
/// `id` para ir de `v` até o alvo (ignorando nível, ABI e skills).
struct Sets {
    ids: HashMap<Set, u32>,
    sets: Vec<Set>,
    to_target: Vec<Vec<u8>>,
    /// quem tem troca direta para cada espécie
    preds: Vec<Vec<usize>>,
    stack: Vec<usize>,
}

impl Sets {
    fn new(p: &Problem) -> Self {
        let mut preds: Vec<Vec<usize>> = vec![Vec::new(); p.species.len()];
        for (i, sp) in p.species.iter().enumerate() {
            for e in &sp.edges {
                preds[e.to].push(i);
            }
        }
        for v in &mut preds {
            v.sort_unstable();
            v.dedup();
        }
        Sets { ids: HashMap::new(), sets: Vec::new(), to_target: Vec::new(), preds, stack: Vec::new() }
    }

    fn insert(&mut self, set: Set, dist: Vec<u8>) -> u32 {
        let id = self.sets.len() as u32;
        self.ids.insert(set, id);
        self.sets.push(set);
        self.to_target.push(dist);
        id
    }

    /// Conjunto com uma espécie só: distâncias por busca em largura 0-1 a partir do alvo.
    fn single(&mut self, s: usize, target: usize) -> u32 {
        let set = with([0; WORDS], s);
        if let Some(&id) = self.ids.get(&set) {
            return id;
        }
        let mut dist = vec![u8::MAX; self.preds.len()];
        dist[target] = 0;
        let mut queue = VecDeque::from([target]);
        while let Some(v) = queue.pop_front() {
            let c = dist[v].saturating_add(!has(&set, v) as u8);
            for &u in &self.preds[v] {
                if c < dist[u] {
                    dist[u] = c;
                    if c == dist[v] { queue.push_front(u) } else { queue.push_back(u) }
                }
            }
        }
        self.insert(set, dist)
    }

    /// Conjunto `id` mais a espécie `s`. Só refaz as distâncias que melhoram por `s` já estar dentro.
    fn extend(&mut self, id: u32, s: usize) -> u32 {
        let old = &self.sets[id as usize];
        if has(old, s) {
            return id;
        }
        let set = with(*old, s);
        if let Some(&known) = self.ids.get(&set) {
            return known;
        }
        let mut dist = self.to_target[id as usize].clone();
        self.stack.push(s);
        while let Some(v) = self.stack.pop() {
            let c = dist[v].saturating_add(!has(&set, v) as u8);
            for &u in &self.preds[v] {
                if c < dist[u] {
                    dist[u] = c;
                    self.stack.push(u);
                }
            }
        }
        self.insert(set, dist)
    }
}

/// Rótulo na fila de uma camada; a ordem dos campos é a ordem de prioridade.
#[derive(PartialEq, Eq, PartialOrd, Ord)]
struct Label {
    /// `least` + skills que faltam e que nenhuma espécie do conjunto ensina
    rank: u32,
    /// mínimo de espécies diferentes do caminho completo (limite inferior)
    least: u32,
    battles_left: u64,
    species: usize,
    mask: u32,
    abi: Reverse<usize>,
    extra: Reverse<usize>,
    set: u32,
}

/// Procura um conjunto com menos de `current` espécies que ainda permita um caminho de `max_battles`
/// batalhas. `cost_left(espécie, skills, ABI)` é a heurística do A* (custo, não batalhas).
/// Devolve as espécies do melhor conjunto, ou `None` se nenhum menor foi achado.
pub fn fewer_species(
    p: &Problem,
    cost_left: impl Fn(usize, usize, usize) -> u64,
    max_battles: u64,
    current: usize,
) -> Option<Vec<usize>> {
    let n = p.species.len();
    if n > MAX_SPECIES {
        return None;
    }
    let unit = p.battle_unit;
    let battles_left = |s: usize, m: u32, a: usize| match cost_left(s, m as usize, a) {
        v if v >= INF => None,
        v => Some(v / unit),
    };
    // quem ensina cada skill pedida
    let teachers: Vec<(u32, Set)> = (0..u32::BITS)
        .map(|k| 1u32 << k)
        .filter(|bit| p.full & bit != 0)
        .map(|bit| {
            let who = (0..n).filter(|&i| p.species[i].mask_at[p.level_cap] & bit != 0);
            (bit, who.fold([0; WORDS], with))
        })
        .collect();
    let untaught = |m: u32, set: &Set| {
        teachers.iter().filter(|(bit, t)| m & bit == 0 && t.iter().zip(set).all(|(x, y)| x & y == 0)).count() as u32
    };

    let mut sets = Sets::new(p);
    let mut best: Option<Set> = None;
    let mut limit = current as u32; // só interessa menos que isto
    let mut width = FIRST_WIDTH;
    let mut spent = 0;
    loop {
        let mut truncated = false;
        let before = spent;
        let mut layers: Vec<BinaryHeap<Reverse<Label>>> = (0..=max_battles).map(|_| BinaryHeap::new()).collect();
        // expandidos por (espécie, skills): (abi, extra, conjunto). As camadas vão em ordem de
        // batalhas, então quem já está aqui nunca gastou mais.
        let mut seen: HashMap<(usize, u32), Vec<(usize, usize, u32)>> = HashMap::new();
        for &(s, a) in &p.starts {
            let Some(left) = battles_left(s, 0, a).filter(|&b| b <= max_battles) else { continue };
            let set = sets.single(s, p.target);
            let least = 1 + sets.to_target[set as usize][s] as u32;
            layers[0].push(Reverse(Label {
                rank: least, least, battles_left: left, species: s, mask: 0, abi: Reverse(a), extra: Reverse(0), set,
            }));
        }
        for g in 0..=max_battles {
            let mut expanded = 0;
            // variedade: uma mesma (espécie, skills) não toma a camada inteira
            let mut per_state: HashMap<(usize, u32), usize> = HashMap::new();
            while let Some(Reverse(l)) = layers[g as usize].pop() {
                if l.least >= limit {
                    continue;
                }
                let (s, m, a, x) = (l.species, l.mask, l.abi.0, l.extra.0);
                let set = sets.sets[l.set as usize];
                let same = seen.entry((s, m)).or_default();
                if same.iter().any(|&(sa, sx, ss)| {
                    sa >= a && sx >= x && (ss == l.set || is_subset(&sets.sets[ss as usize], &set))
                }) {
                    continue;
                }
                if expanded >= width {
                    truncated = true;
                    break;
                }
                let used = per_state.entry((s, m)).or_default();
                if *used > width / 4 {
                    truncated = true;
                    continue;
                }
                *used += 1;
                same.push((a, x, l.set));
                expanded += 1;

                let sp = &p.species[s];
                let cap = (sp.base_max + x).min(p.level_cap);
                let levels = levels_for(sp, cap, None);
                if s == p.target && a >= p.target_abi {
                    if let Some(&lv) = levels.iter().find(|&&lv| (m | sp.mask_at[lv]) == p.full) {
                        let finish = if p.free_target { 0 } else { sp.exp[lv] / unit };
                        if g + finish <= max_battles {
                            limit = count(&set);
                            best = Some(set);
                            continue;
                        }
                    }
                }
                for e in &sp.edges {
                    if e.evo && (a < e.abi_req || e.min_level > cap) {
                        continue;
                    }
                    let extra_level = Some(e.min_level).filter(|lv| !levels.contains(lv));
                    let mut options = levels.clone();
                    if let Some(lv) = extra_level {
                        options.push(lv);
                        options.sort_unstable();
                    }
                    for (i, &lv) in options.iter().enumerate() {
                        if lv < e.min_level || (e.evo && e.train[lv] > p.training_points[a]) {
                            continue;
                        }
                        let b = sp.exp[lv] / unit;
                        // pelas mesmas batalhas, o nível mais alto nunca é pior
                        if options.get(i + 1).is_some_and(|&next| sp.exp[next] / unit == b) {
                            continue;
                        }
                        let na = (a + e.abi_gain[lv] as usize).min(p.abi_max);
                        let nx = (x + e.extra_gain[lv] as usize).min(p.max_extra);
                        let nm = m | sp.mask_at[lv];
                        let Some(left) = battles_left(e.to, nm, na) else { continue };
                        if g + b + left > max_battles {
                            continue;
                        }
                        let ns = sets.extend(l.set, e.to);
                        let nset = &sets.sets[ns as usize];
                        let least = count(nset) + sets.to_target[ns as usize][e.to] as u32;
                        if least >= limit {
                            continue;
                        }
                        layers[(g + b) as usize].push(Reverse(Label {
                            rank: least + untaught(nm, nset), least, battles_left: left, species: e.to, mask: nm,
                            abi: Reverse(na), extra: Reverse(nx), set: ns,
                        }));
                    }
                }
            }
            spent += expanded;
        }
        if !truncated {
            break; // nada ficou de fora: é o mínimo
        }
        if spent + (spent - before) * WIDTH_FACTOR > BUDGET {
            break;
        }
        width *= WIDTH_FACTOR;
    }
    best.map(|set| (0..n).filter(|&i| has(&set, i)).collect())
}
