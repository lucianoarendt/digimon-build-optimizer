//! Caminhos com menos espécies diferentes, sem gastar uma batalha nem uma troca a mais.
//!
//! O A* acha o mínimo de batalhas e, com ele, o mínimo de trocas; mas costuma haver muitos caminhos
//! empatados nos dois, e ele escolhe um sem olhar quantas espécies diferentes aparecem. Aqui
//! procuramos, entre os empatados, um conjunto pequeno de espécies que baste.
//!
//! "Espécies diferentes" depende de tudo que já foi visitado, então o estado precisa do conjunto
//! inteiro e o problema exato explode. A busca é em feixe (beam): uma camada por troca feita, só os
//! `w` rótulos mais promissores por camada, repetindo com `w` maior. Só entram rótulos que ainda
//! cabem no custo mínimo (a heurística do A* dá o mínimo que falta). Quando nenhum rótulo foi
//! cortado por largura, o conjunto é o mínimo garantido; senão é o melhor achado no orçamento.
//! Tudo é contado em expansões, não em tempo: a mesma consulta dá sempre o mesmo caminho.

use crate::{levels_for, Problem, INF};
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap, VecDeque};
use std::hash::{BuildHasherDefault, Hasher};

const WORDS: usize = 16;
/// Máximo de espécies que cabem no conjunto de bits.
const MAX_SPECIES: usize = WORDS * 64;
/// Larguras do feixe: 128, 512, 2048...
const FIRST_WIDTH: usize = 128;
const WIDTH_FACTOR: usize = 4;
/// Expansões (~20 ms de um núcleo inteiro): uma passada nova só começa se couber no que sobra, supondo que
/// ela cresce como a largura. Enquanto nenhum conjunto foi achado, vale o orçamento maior.
const BUDGET: usize = 8_000;
const BUDGET_NOTHING_FOUND: usize = 30_000;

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

/// Hash dos conjuntos: o padrão do Rust protege contra entrada maliciosa, o que aqui só custa tempo.
#[derive(Default)]
struct SetHasher(u64);

impl Hasher for SetHasher {
    fn finish(&self) -> u64 {
        self.0
    }
    fn write(&mut self, bytes: &[u8]) {
        for word in bytes.chunks(8) {
            let mut w = [0; 8];
            w[..word.len()].copy_from_slice(word);
            self.0 = (self.0.rotate_left(5) ^ u64::from_le_bytes(w)).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        }
        self.0 ^= self.0 >> 32;
    }
}

/// Conjuntos já vistos. `to_target[id][v]` = quantas espécies novas, no mínimo, entram no conjunto
/// `id` para ir de `v` até o alvo (ignorando nível, ABI e skills).
struct Sets {
    ids: HashMap<Set, u32, BuildHasherDefault<SetHasher>>,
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
        Sets { ids: HashMap::default(), sets: Vec::new(), to_target: Vec::new(), preds, stack: Vec::new() }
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

/// Estimativa de quantas espécies ainda entram, por (espécie, skills aprendidas): o menor número de visitas
/// para passar por quem ensina o que falta e chegar ao alvo, ignorando nível e ABI. Conta de novo quem já foi
/// visitado, então não é limite inferior: serve para ordenar a fila, nunca para cortar. É ela que faz a busca
/// ir atrás das skills que faltam em vez de só do alvo. Tabela única por consulta: [espécie * máscaras + skills].
fn visits_left(p: &Problem) -> Vec<u8> {
    let nmask = p.full as usize + 1;
    let mut visits = vec![u8::MAX; p.species.len() * nmask];
    let preds = Sets::new(p).preds;
    let teaches = |s: usize| (p.species[s].mask_at[p.level_cap] & p.full) as usize;
    let mut queue = VecDeque::new();
    for m in (0..nmask).filter(|m| m | teaches(p.target) == nmask - 1) {
        visits[p.target * nmask + m] = 0;
        queue.push_back((p.target, m));
    }
    while let Some((v, after)) = queue.pop_front() {
        let c = visits[v * nmask + after].saturating_add(1);
        for &u in &preds[v] {
            let learns = teaches(u);
            if learns & !after != 0 {
                continue;
            }
            // antes de `u`: as skills de `after` sem as que ele ensina, mais qualquer parte delas
            let mut sub = learns;
            loop {
                let before = after & !learns | sub;
                if c < visits[u * nmask + before] {
                    visits[u * nmask + before] = c;
                    queue.push_back((u, before));
                }
                if sub == 0 {
                    break;
                }
                sub = (sub - 1) & learns;
            }
        }
    }
    visits
}

/// Rótulo na fila de uma camada; a ordem dos campos é a ordem de prioridade.
#[derive(PartialEq, Eq, PartialOrd, Ord)]
struct Label {
    /// estimativa de espécies do caminho completo: as do conjunto + `visits_left` (nunca menos que `least`),
    /// vezes 4, menos o desempate `ways_back`
    rank: u32,
    /// mínimo de espécies diferentes do caminho completo (limite inferior)
    least: u32,
    cost_left: u64,
    spent: u64,
    species: usize,
    mask: u32,
    abi: Reverse<usize>,
    extra: Reverse<usize>,
    set: u32,
}

/// Procura um conjunto pequeno de espécies que ainda permita um caminho de custo `max_cost`, com `trades` trocas.
/// `p` já tem o custo só com batalhas e trocas; `cost_left(espécie, skills, ABI)` é a heurística do A* (`INF` = impossível).
/// Devolve as espécies do melhor conjunto, ou `None` se o orçamento acabou sem achar nenhum.
pub fn fewer_species(
    p: &Problem,
    cost_left: impl Fn(usize, usize, usize) -> u64,
    max_cost: u64,
    trades: usize,
) -> Option<Vec<usize>> {
    let n = p.species.len();
    if n > MAX_SPECIES {
        return None;
    }
    let cost_left = |s: usize, m: u32, a: usize| Some(cost_left(s, m as usize, a)).filter(|&v| v < INF);
    let visits = visits_left(p);
    let nmask = p.full as usize + 1;
    // desempate: trocas que ficam no conjunto (até 4). Com mais delas, dá para completar os passos que faltam
    // sem espécie nova.
    let ways_back = |set: &Set, s: usize| p.species[s].edges.iter().filter(|e| has(set, e.to)).take(4).count() as u32;
    // níveis que valem a pena por espécie e nível máximo: pelas mesmas batalhas, o mais alto nunca é pior
    let levels_by_cap: Vec<Vec<Vec<usize>>> = p.species.iter().map(|sp| {
        (0..=p.level_cap).map(|cap| {
            if cap < sp.base_max.min(p.level_cap) {
                return Vec::new();
            }
            let all = levels_for(sp, cap, None);
            let next = all.iter().skip(1).map(|&lv| sp.exp[lv]).chain([u64::MAX]);
            all.iter().zip(next).filter(|&(&lv, next)| sp.exp[lv] < next).map(|(&lv, _)| lv).collect()
        }).collect()
    }).collect();

    let mut sets = Sets::new(p);
    let mut best: Option<Set> = None;
    let mut limit = u32::MAX; // só interessa menos que isto
    let mut width = FIRST_WIDTH;
    let mut spent = 0;
    loop {
        let mut truncated = false;
        let before = spent;
        let mut layers: Vec<BinaryHeap<Reverse<Label>>> = (0..=trades).map(|_| BinaryHeap::new()).collect();
        // expandidos por (espécie, skills): (abi, extra, custo, conjunto)
        let mut seen: HashMap<(usize, u32), Vec<(usize, usize, u64, u32)>> = HashMap::new();
        for &(s, a) in &p.starts {
            let Some(left) = cost_left(s, 0, a).filter(|&c| c <= max_cost) else { continue };
            let set = sets.single(s, p.target);
            let least = 1 + sets.to_target[set as usize][s] as u32;
            layers[0].push(Reverse(Label {
                rank: least, least, cost_left: left, spent: 0, species: s, mask: 0, abi: Reverse(a), extra: Reverse(0), set,
            }));
        }
        for t in 0..=trades {
            let mut expanded = 0;
            // variedade: uma mesma (espécie, skills) não toma a camada inteira
            let mut per_state: HashMap<(usize, u32), usize> = HashMap::new();
            while let Some(Reverse(l)) = layers[t].pop() {
                if l.least >= limit {
                    continue;
                }
                let (s, m, a, x, g) = (l.species, l.mask, l.abi.0, l.extra.0, l.spent);
                let set = sets.sets[l.set as usize];
                let same = seen.entry((s, m)).or_default();
                if same.iter().any(|&(sa, sx, sg, ss)| {
                    sa >= a && sx >= x && sg <= g && (ss == l.set || is_subset(&sets.sets[ss as usize], &set))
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
                same.push((a, x, g, l.set));
                expanded += 1;

                let sp = &p.species[s];
                let cap = (sp.base_max + x).min(p.level_cap);
                let levels = &levels_by_cap[s][cap];
                if s == p.target && a >= p.target_abi {
                    let lv = levels_for(sp, cap, None).into_iter().find(|&lv| (m | sp.mask_at[lv]) == p.full);
                    if lv.is_some_and(|lv| p.free_target || g + sp.exp[lv] <= max_cost) {
                        limit = count(&set);
                        best = Some(set);
                        continue;
                    }
                }
                for e in &sp.edges {
                    if e.evo && (a < e.abi_req || e.min_level > cap) {
                        continue;
                    }
                    let first = levels.partition_point(|&lv| lv < e.min_level);
                    // o nível mínimo só entra se gastar menos batalhas que o próximo da lista
                    let min_level = Some(e.min_level).filter(|&lv| sp.exp[lv] < sp.exp[levels[first]]);
                    for &lv in min_level.iter().chain(&levels[first..]) {
                        if e.evo && e.train[lv] > p.training_points[a] {
                            continue;
                        }
                        let cost = g + sp.exp[lv] + p.step_cost;
                        let na = (a + e.abi_gain[lv] as usize).min(p.abi_max);
                        let nx = (x + e.extra_gain[lv] as usize).min(p.max_extra);
                        let nm = m | sp.mask_at[lv];
                        let Some(left) = cost_left(e.to, nm, na) else { continue };
                        if t == trades || cost + left > max_cost {
                            continue;
                        }
                        let ns = sets.extend(l.set, e.to);
                        let nset = &sets.sets[ns as usize];
                        let least = count(nset) + sets.to_target[ns as usize][e.to] as u32;
                        if least >= limit {
                            continue;
                        }
                        let estimate = least.max(count(nset) + visits[e.to * nmask + nm as usize] as u32);
                        layers[t + 1].push(Reverse(Label {
                            rank: 4 * estimate - ways_back(nset, e.to), least, cost_left: left, spent: cost,
                            species: e.to, mask: nm, abi: Reverse(na), extra: Reverse(nx), set: ns,
                        }));
                    }
                }
            }
            spent += expanded;
        }
        if !truncated {
            break; // nada ficou de fora: é o mínimo
        }
        let budget = if best.is_some() { BUDGET } else { BUDGET_NOTHING_FOUND };
        if spent + (spent - before) * WIDTH_FACTOR > budget {
            break;
        }
        width *= WIDTH_FACTOR;
    }
    best.map(|set| (0..n).filter(|&i| has(&set, i)).collect())
}
