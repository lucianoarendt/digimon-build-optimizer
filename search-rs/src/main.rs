//! Núcleo do A* do digimon-build-optimizer.
//!
//! Lê um "problema" em JSON da entrada padrão e escreve a solução em JSON na saída.
//! Não sabe nada de nenhum jogo: o Python pré-calcula, por aresta e por nível, quanto de
//! ABI e de bônus de nível máximo cada troca dá, quanto treino exige, e as skills aprendidas.
//!
//! Estado: (espécie, skills aprendidas, ABI, bônus de nível máximo). Cada troca volta o
//! Digimon ao nível 1, então um movimento é "upar a espécie até L e trocar". Custo = EXP + step_cost.
//! Heurística: custo exato do problema relaxado sem nível máximo, sobre (espécie, skills, ABI),
//! calculado por camadas de ABI (`relaxed_layers`). `DBO_OLD_H=1` usa o Dijkstra reverso antigo e
//! `DBO_CHECK_H=1` calcula os dois e avisa no stderr se diferirem (para conferir mudanças).
//! No modo batalhas, `simplify` troca o caminho por um com as mesmas batalhas e menos espécies
//! diferentes (`DBO_NO_SIMPLIFY=1` desliga, para comparar).

mod simplify;

use serde::{Deserialize, Serialize};
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};
use std::io::Read;
use std::time::Instant;

const INF: u64 = u64::MAX / 4;


#[derive(Clone, Deserialize)]
struct Edge {
    to: usize,
    evo: bool,
    min_level: usize,
    abi_req: usize,
    /// pontos de treino exigidos se digievoluir no nível L (índice = L)
    train: Vec<u32>,
    abi_gain: Vec<u16>,
    extra_gain: Vec<u16>,
}

#[derive(Deserialize)]
struct Species {
    /// EXP acumulada até o nível L (índice = L, posição 0 sem uso)
    exp: Vec<u64>,
    base_max: usize,
    /// skills-alvo aprendidas até o nível L (índice = L)
    mask_at: Vec<u32>,
    /// níveis em que alguma skill-alvo é aprendida
    skill_levels: Vec<usize>,
    edges: Vec<Edge>,
}

#[derive(Deserialize)]
struct Problem {
    species: Vec<Species>,
    target: usize,
    full: u32,
    target_abi: usize,
    abi_max: usize,
    max_extra: usize,
    level_cap: usize,
    step_cost: u64,
    weight: f64,
    starts: Vec<(usize, usize)>,
    training_points: Vec<u32>,
    max_expansions: u64,
    /// upar o alvo no final não custa nada (ele vai ao nível máximo de qualquer jeito)
    #[serde(default)]
    free_target: bool,
    /// Tamanho da faixa de ABI na heurística: 1 = exata (cara de calcular, quase não expande),
    /// 0 = ignora ABI (barata, expande mais). Valores no meio equilibram os dois.
    #[serde(default = "default_bucket")]
    abi_bucket: usize,
    /// Quanto vale 1 batalha no custo (modo batalhas). > 0 = entre os caminhos com o mínimo de
    /// batalhas, preferir o que passa por menos espécies diferentes. 0 = não mexe.
    #[serde(default)]
    battle_unit: u64,
}

fn default_bucket() -> usize {
    1
}

#[derive(Serialize)]
struct Move {
    species: usize,
    level: usize,
    to: Option<usize>,
    action: &'static str,
}

#[derive(Serialize)]
struct Output {
    found: bool,
    cost: u64,
    moves: Vec<Move>,
    expansions: u64,
    heuristic_ms: u128,
    search_ms: u128,
    h_start: u64,
    /// tempo gasto procurando o caminho com menos espécies diferentes (não entra em search_ms)
    simplify_ms: u128,
}

fn levels_for(sp: &Species, cap: usize, extra_min: Option<usize>) -> Vec<usize> {
    let mut v: Vec<usize> = Vec::with_capacity(32);
    v.push(1);
    v.push(cap);
    let mut l = 5;
    while l <= cap {
        v.push(l);
        l += 5;
    }
    for &l in &sp.skill_levels {
        if l <= cap {
            v.push(l);
        }
    }
    if let Some(l) = extra_min {
        if l <= cap {
            v.push(l);
        }
    }
    v.sort_unstable();
    v.dedup();
    v
}

/// Uma opção de "upar a espécie de origem até o nível L e trocar por esta aresta", já filtrada:
/// só fica o nível que nenhum outro nível da mesma aresta domina (mesmas skills, EXP menor ou
/// igual, ganho de ABI maior ou igual, treino menor ou igual).
struct Opt {
    from: usize,
    to: usize,
    cost: u64,
    mask: u32,
    gain: usize,
    abi_req: usize,
    train: u32,
    evo: bool,
}

/// Opções reversas por espécie de destino.
fn reverse_options(p: &Problem, use_mask: bool) -> Vec<Vec<Opt>> {
    let mut rev: Vec<Vec<Opt>> = (0..p.species.len()).map(|_| Vec::new()).collect();
    for o in options(p, use_mask) {
        rev[o.to].push(o);
    }
    rev
}

/// Todas as opções não dominadas, aresta por aresta.
fn options(p: &Problem, use_mask: bool) -> Vec<Opt> {
    let cap = p.level_cap;
    let mut all: Vec<Opt> = Vec::new();
    for (s, sp) in p.species.iter().enumerate() {
        let lv = levels_for(sp, cap, None);
        for e in &sp.edges {
            let mut cand: Vec<Opt> = Vec::new();
            for &l in lv.iter().chain(std::iter::once(&e.min_level)) {
                if l < e.min_level || l > cap {
                    continue;
                }
                cand.push(Opt {
                    from: s,
                    to: e.to,
                    cost: sp.exp[l] + p.step_cost,
                    mask: if use_mask { sp.mask_at[l] } else { 0 },
                    gain: e.abi_gain[l] as usize,
                    abi_req: if e.evo { e.abi_req } else { 0 },
                    train: if e.evo { e.train[l] } else { 0 },
                    evo: e.evo,
                });
            }
            let mut keep: Vec<Opt> = Vec::new();
            for (i, o) in cand.iter().enumerate() {
                let dominated = cand.iter().enumerate().any(|(j, q)| {
                    j != i
                        && q.mask == o.mask
                        && q.cost <= o.cost
                        && q.gain >= o.gain
                        && q.train <= o.train
                        && (q.cost, Reverse(q.gain), q.train, j) < (o.cost, Reverse(o.gain), o.train, i)
                });
                if !dominated {
                    keep.push(Opt { ..*o });
                }
            }
            all.extend(keep);
        }
    }
    all
}

/// Heurística: custo mínimo até o objetivo no problema relaxado sem nível máximo, sobre
/// (espécie, skills, faixa de ABI). Com faixas de tamanho `bw` (1 = exato), cada faixa é tratada
/// pelo seu ABI mais alto, o que só deixa o relaxado mais otimista: continua admissível.
/// `bw == 0` ignora ABI; `use_mask == false` ignora as skills. Devolve (dist, nº de máscaras, nº de faixas).
fn relaxed(p: &Problem, bw: usize, use_mask: bool) -> (Vec<u64>, usize, usize) {
    let n = p.species.len();
    let full = if use_mask { p.full } else { 0 };
    let nmask = (full as usize) + 1;
    let am = p.abi_max;
    let nb = if bw == 0 { 1 } else { am / bw + 1 };
    let top = |b: usize| if bw == 0 { am } else { (b * bw + bw - 1).min(am) };
    let bucket = |a: usize| if bw == 0 { 0 } else { a.min(am) / bw };
    let idx = |s: usize, m: usize, b: usize| (s * nmask + m) * nb + b;
    let mut dist = vec![INF; n * nmask * nb];
    let mut heap = BinaryHeap::new();
    let cap = p.level_cap;
    let rev = reverse_options(p, use_mask);

    // objetivo: estar na alvo com ABI suficiente e upar até completar as skills
    let t = p.target;
    let tsp = &p.species[t];
    let lt = levels_for(tsp, cap, None);
    for m in 0..nmask {
        let mut best = INF;
        for &l in &lt {
            let ma = if use_mask { tsp.mask_at[l] } else { 0 };
            if (m as u32 | ma) == full {
                best = best.min(if p.free_target { 0 } else { tsp.exp[l] });
                break;
            }
        }
        if best == INF {
            continue;
        }
        for b in 0..nb {
            if bw == 0 || top(b) >= p.target_abi {
                dist[idx(t, m, b)] = best;
                heap.push(Reverse((best, t, m, b)));
            }
        }
    }

    let tp = &p.training_points;
    while let Some(Reverse((c, t2, m2, b2))) = heap.pop() {
        if c > dist[idx(t2, m2, b2)] {
            continue;
        }
        for o in &rev[t2] {
            let mo = o.mask as usize;
            if mo & !m2 != 0 {
                continue; // aprenderia skill que o estado de destino não tem
            }
            let nc = c + o.cost;
            let g = o.gain;
            // faixas de origem b com faixa seguinte == b2
            let (lo, hi) = if bw == 0 {
                (0, 0)
            } else if bw == 1 {
                // ABI exato: só a == b2 - g, ou qualquer a que estoure o teto
                if b2 < am {
                    if b2 < g {
                        continue;
                    }
                    (b2 - g, b2 - g)
                } else {
                    (am.saturating_sub(g), am)
                }
            } else {
                (b2.saturating_sub(g / bw + 2), b2)
            };
            let base = m2 & !mo;
            let free = m2 & mo;
            for b in lo..=hi {
                if bw > 1 && bucket(top(b) + g) != b2 {
                    continue;
                }
                if bw != 0 && o.evo && (top(b) < o.abi_req || o.train > tp[top(b)]) {
                    continue;
                }
                // m | mo == m2: m = (m2 sem mo) + qualquer parte de mo
                let mut sub = free;
                loop {
                    let k = idx(o.from, base | sub, b);
                    if nc < dist[k] {
                        dist[k] = nc;
                        heap.push(Reverse((nc, o.from, base | sub, b)));
                    }
                    if sub == 0 {
                        break;
                    }
                    sub = (sub - 1) & free;
                }
            }
        }
    }
    (dist, nmask, nb)
}


/// Mesma heurística exata de `relaxed(p, 1, true)`, calculada por camadas de ABI.
/// O ABI nunca diminui, então o custo com ABI `a` só depende das camadas acima de `a`
/// (mais as trocas que não dão ABI, resolvidas com um Dijkstra pequeno dentro da camada).
/// Sem a fila gigante do Dijkstra sobre todos os estados: dezenas de vezes mais rápido.
/// Layout: dist[(a * n + s) * nmask + m].
fn relaxed_layers(p: &Problem) -> (Vec<u64>, usize) {
    let n = p.species.len();
    let full = p.full;
    let nmask = (full as usize) + 1;
    let am = p.abi_max;
    let ls = n * nmask; // tamanho de uma camada
    let mut dist = vec![INF; ls * (am + 1)];
    let opts = options(p, true);
    let mut fwd: Vec<Vec<usize>> = vec![Vec::new(); n];
    let mut rev_zero: Vec<Vec<usize>> = vec![Vec::new(); n];
    let mut rev_all: Vec<Vec<usize>> = vec![Vec::new(); n];
    for (i, o) in opts.iter().enumerate() {
        fwd[o.from].push(i);
        rev_all[o.to].push(i);
        if o.gain == 0 {
            rev_zero[o.to].push(i);
        }
    }
    let tp = &p.training_points;
    let ok = |o: &Opt, a: usize| !o.evo || (a >= o.abi_req && o.train <= tp[a]);

    // custo final na alvo, por máscara
    let t = p.target;
    let tsp = &p.species[t];
    let mut goal = vec![INF; nmask];
    for (m, gm) in goal.iter_mut().enumerate() {
        for &l in &levels_for(tsp, p.level_cap, None) {
            if (m as u32 | tsp.mask_at[l]) == full {
                *gm = if p.free_target { 0 } else { tsp.exp[l] };
                break;
            }
        }
    }

    let mut heap: BinaryHeap<Reverse<(u64, u32)>> = BinaryHeap::new();
    for a in (0..=am).rev() {
        let (lower, upper) = dist.split_at_mut((a + 1) * ls);
        let layer = &mut lower[a * ls..];
        if a >= p.target_abi {
            layer[t * nmask..(t + 1) * nmask].copy_from_slice(&goal);
        }
        if a < am {
            // trocas que sobem o ABI: puxa das camadas de cima (já prontas)
            for s in 0..n {
                for &oi in &fwd[s] {
                    let o = &opts[oi];
                    if o.gain == 0 || !ok(o, a) {
                        continue;
                    }
                    let a2 = (a + o.gain).min(am);
                    let up = &upper[(a2 - a - 1) * ls + o.to * nmask..];
                    let row = &mut layer[s * nmask..(s + 1) * nmask];
                    for (m, v) in row.iter_mut().enumerate() {
                        let d = up[m | o.mask as usize];
                        if d < INF && d + o.cost < *v {
                            *v = d + o.cost;
                        }
                    }
                }
            }
        }
        // trocas dentro da camada (sem ganho de ABI; no teto, todas): Dijkstra reverso
        let rev = if a == am { &rev_all } else { &rev_zero };
        heap.clear();
        for (k, &v) in layer.iter().enumerate() {
            if v < INF && !rev[k / nmask].is_empty() {
                heap.push(Reverse((v, k as u32)));
            }
        }
        while let Some(Reverse((c, k))) = heap.pop() {
            let k = k as usize;
            if c > layer[k] {
                continue;
            }
            let (t2, m2) = (k / nmask, k % nmask);
            for &oi in &rev[t2] {
                let o = &opts[oi];
                let mo = o.mask as usize;
                if mo & !m2 != 0 || !ok(o, a) {
                    continue;
                }
                let nc = c + o.cost;
                let base = m2 & !mo;
                let free = m2 & mo;
                let mut sub = free;
                loop {
                    let k2 = o.from * nmask + (base | sub);
                    if nc < layer[k2] {
                        layer[k2] = nc;
                        heap.push(Reverse((nc, k2 as u32)));
                    }
                    if sub == 0 {
                        break;
                    }
                    sub = (sub - 1) & free;
                }
            }
        }
    }
    (dist, ls)
}

/// abi_cost[d] = custo mínimo para ganhar d de ABI olhando só o ABI (mochila sem limite).
fn abi_costs(p: &Problem) -> Vec<u64> {
    let top = p.target_abi.max(1);
    let mut best = vec![INF; top + 1];
    for sp in &p.species {
        for e in &sp.edges {
            for l in 1..=p.level_cap {
                let g = (e.abi_gain[l] as usize).min(top);
                let c = sp.exp[l] + p.step_cost;
                for k in 1..=g {
                    if c < best[k] {
                        best[k] = c;
                    }
                }
            }
        }
    }
    let mut cost = vec![INF; top + 1];
    cost[0] = 0;
    for d in 1..=top {
        for k in 1..=top {
            if best[k] < INF {
                let r = cost[d.saturating_sub(k)];
                if r < INF && best[k] + r < cost[d] {
                    cost[d] = best[k] + r;
                }
            }
        }
    }
    cost
}

struct Node {
    parent: u32,
    species: u16,
    level: u8,
    to: u16,
    action: u8, // 0 início, 1 evolve, 2 devolve, 3 finish
}

/// Heurística pronta para consulta: custo mínimo restante de (espécie, skills, ABI).
struct Heuristic {
    h: Vec<u64>,
    layers: bool,
    bw: usize,
    nmask: usize,
    /// nº de faixas de ABI (versão antiga) e tamanho de uma camada (`relaxed_layers`)
    nb: usize,
    ls: usize,
    acost: Vec<u64>,
    abi_max: usize,
    target_abi: usize,
}

impl Heuristic {
    fn new(p: &Problem) -> Self {
        let bw = p.abi_bucket;
        if std::env::var("DBO_CHECK_H").is_ok() {
            let (d1, ls) = relaxed_layers(p);
            let (d0, nm, nb0) = relaxed(p, 1, true);
            let mut bad = 0;
            for s in 0..p.species.len() { for m in 0..nm { for a in 0..nb0 {
                if d0[(s * nm + m) * nb0 + a] != d1[a * ls + s * nm + m] { bad += 1; }
            }}}
            eprintln!("CHECK diferenças: {bad} de {}", d0.len());
        }
        let layers = bw == 1 && std::env::var("DBO_OLD_H").is_err();
        let (h, nb, ls) = if layers {
            let (d, ls) = relaxed_layers(p);
            (d, 0, ls)
        } else {
            let (d, _, nb) = relaxed(p, bw, true);
            (d, nb, 0)
        };
        let acost = abi_costs(p);
        Heuristic { h, layers, bw, nmask: p.full as usize + 1, nb, ls, acost, abi_max: p.abi_max, target_abi: p.target_abi }
    }

    fn get(&self, s: usize, m: usize, a: usize) -> u64 {
        let v = if self.layers {
            self.h[a.min(self.abi_max) * self.ls + s * self.nmask + m]
        } else {
            let b = if self.bw == 0 { 0 } else { a.min(self.abi_max) / self.bw };
            self.h[(s * self.nmask + m) * self.nb + b]
        };
        if v >= INF {
            return INF;
        }
        let ab = if a < self.target_abi { self.acost[self.target_abi - a] } else { 0 };
        v.max(ab)
    }
}

struct Solution {
    found: bool,
    cost: u64,
    moves: Vec<Move>,
    expansions: u64,
    h_start: u64,
}

fn astar(p: &Problem, heur: &Heuristic) -> Solution {
    let am = p.abi_max;
    let hv = |s: usize, m: usize, a: usize| heur.get(s, m, a);
    let goal = usize::MAX;

    let mut nodes: Vec<Node> = Vec::new();
    // Pareto por (espécie, máscara): (abi, extra, g)
    let mut pareto: HashMap<(usize, u32), Vec<(usize, usize, u64)>> = HashMap::new(); // expandidos
    let mut best: HashMap<(usize, u32, usize, usize), u64> = HashMap::new();
    // heap: (f, -g para desempate, nó, espécie, máscara, abi, extra)
    let mut heap: BinaryHeap<Reverse<(u64, Reverse<u64>, u32, usize, u32, usize, usize)>> = BinaryHeap::new();

    let push = |nodes: &mut Vec<Node>,
                    best: &mut HashMap<(usize, u32, usize, usize), u64>,
                    heap: &mut BinaryHeap<Reverse<(u64, Reverse<u64>, u32, usize, u32, usize, usize)>>,
                    g: u64,
                    s: usize,
                    m: u32,
                    a: usize,
                    x: usize,
                    node: Node| {
        let hh = if s == goal { 0 } else { hv(s, m as usize, a) };
        if hh >= INF {
            return;
        }
        // na fila: só descarta duplicata exata pior; a dominância completa é checada ao expandir
        let key = (s, m, a, x);
        match best.get(&key) {
            Some(&bg) if bg <= g => return,
            _ => {
                best.insert(key, g);
            }
        }
        let id = nodes.len() as u32;
        nodes.push(node);
        let f = g + ((hh as f64) * p.weight) as u64;
        heap.push(Reverse((f, Reverse(g), id, s, m, a, x)));
    };

    let h_start = p
        .starts
        .iter()
        .map(|&(s, a)| hv(s, 0, a))
        .min()
        .unwrap_or(INF);
    for &(s, a) in &p.starts {
        push(&mut nodes, &mut best, &mut heap, 0, s, 0, a.min(am), 0,
             Node { parent: u32::MAX, species: s as u16, level: 0, to: 0, action: 0 });
    }

    let mut expansions: u64 = 0;
    let mut found: Option<(u32, u64)> = None;
    while let Some(Reverse((_f, Reverse(g), id, s, m, a, x))) = heap.pop() {
        if s == goal {
            found = Some((id, g));
            break;
        }
        if best.get(&(s, m, a, x)).map_or(false, |&bg| bg < g) {
            continue; // achou caminho melhor para o mesmo estado
        }
        {
            let lst = pareto.entry((s, m)).or_default();
            if lst.iter().any(|&(pa, px, pg)| pa >= a && px >= x && pg <= g) {
                continue; // dominado por um estado já expandido
            }
            lst.retain(|&(pa, px, pg)| !(a >= pa && x >= px && g <= pg));
            lst.push((a, x, g));
        }
        expansions += 1;
        if expansions > p.max_expansions {
            break;
        }
        let sp = &p.species[s];
        let cap = (sp.base_max + x).min(p.level_cap);
        let lv = levels_for(sp, cap, None);

        if s == p.target && a >= p.target_abi {
            for &l in &lv {
                if (m | sp.mask_at[l]) == p.full {
                    let fin = if p.free_target { 0 } else { sp.exp[l] };
                    push(&mut nodes, &mut best, &mut heap, g + fin, goal, p.full, 0, 0,
                         Node { parent: id, species: s as u16, level: l as u8, to: 0, action: 3 });
                    break;
                }
            }
        }
        for e in &sp.edges {
            if e.evo && (a < e.abi_req || e.min_level > cap) {
                continue;
            }
            let mut ls = lv.clone();
            if e.evo && !ls.contains(&e.min_level) {
                ls.push(e.min_level);
            }
            for &l in &ls {
                if l < e.min_level {
                    continue;
                }
                if e.evo && e.train[l] > p.training_points[a] {
                    continue;
                }
                let na = (a + e.abi_gain[l] as usize).min(am);
                let nx = (x + e.extra_gain[l] as usize).min(p.max_extra);
                push(&mut nodes, &mut best, &mut heap, g + sp.exp[l] + p.step_cost, e.to, m | sp.mask_at[l], na, nx,
                     Node { parent: id, species: s as u16, level: l as u8, to: e.to as u16,
                            action: if e.evo { 1 } else { 2 } });
            }
        }
    }

    let mut moves = Vec::new();
    let mut cost = 0;
    if let Some((mut id, g)) = found {
        cost = g;
        while id != u32::MAX {
            let n = &nodes[id as usize];
            if n.action != 0 {
                moves.push(Move {
                    species: n.species as usize,
                    level: n.level as usize,
                    to: if n.action == 3 { None } else { Some(n.to as usize) },
                    action: match n.action { 1 => "evolve", 2 => "devolve", _ => "finish" },
                });
            }
            id = n.parent;
        }
        moves.reverse();
    }
    Solution { found: found.is_some(), cost, moves, expansions, h_start }
}

/// O mesmo problema só com as espécies de `keep` (índices trocados para a posição em `keep`).
fn restrict(p: &Problem, keep: &[usize]) -> Problem {
    let index: HashMap<usize, usize> = keep.iter().enumerate().map(|(new, &old)| (old, new)).collect();
    let species = keep
        .iter()
        .map(|&old| {
            let sp = &p.species[old];
            let edges = sp.edges.iter().filter_map(|e| index.get(&e.to).map(|&to| Edge { to, ..e.clone() })).collect();
            Species {
                exp: sp.exp.clone(),
                base_max: sp.base_max,
                mask_at: sp.mask_at.clone(),
                skill_levels: sp.skill_levels.clone(),
                edges,
            }
        })
        .collect();
    Problem {
        species,
        target: index[&p.target],
        starts: p.starts.iter().filter_map(|&(s, a)| index.get(&s).map(|&s| (s, a))).collect(),
        training_points: p.training_points.clone(),
        ..*p
    }
}

/// Troca a solução por outra com as mesmas batalhas e menos espécies diferentes, se achar uma.
/// `simplify` só escolhe as espécies; o caminho sai do A* restrito a elas, que volta a minimizar
/// batalhas, depois trocas, depois EXP.
fn prefer_fewer_species(p: &Problem, heur: &Heuristic, sol: Solution) -> Solution {
    let battles = sol.cost / p.battle_unit;
    let mut visited: Vec<usize> = sol.moves.iter().map(|m| m.species).collect();
    visited.sort_unstable();
    visited.dedup();
    let Some(keep) = simplify::fewer_species(p, |s, m, a| heur.get(s, m, a), battles, visited.len()) else {
        return sol;
    };
    let small = restrict(p, &keep);
    let mut new = astar(&small, &Heuristic::new(&small));
    if !new.found || new.cost / p.battle_unit > battles {
        return sol; // não deveria acontecer; na dúvida, fica o caminho original
    }
    for m in &mut new.moves {
        m.species = keep[m.species];
        m.to = m.to.map(|t| keep[t]);
    }
    Solution { expansions: sol.expansions + new.expansions, h_start: sol.h_start, ..new }
}

fn main() {
    let mut input = String::new();
    std::io::stdin().read_to_string(&mut input).expect("stdin");
    let p: Problem = serde_json::from_str(&input).expect("problema inválido");

    let t0 = Instant::now();
    let heur = Heuristic::new(&p);
    let heuristic_ms = t0.elapsed().as_millis();
    let t1 = Instant::now();
    let mut sol = astar(&p, &heur);
    let search_ms = t1.elapsed().as_millis();
    let t2 = Instant::now();
    if sol.found && p.battle_unit > 0 && std::env::var("DBO_NO_SIMPLIFY").is_err() {
        sol = prefer_fewer_species(&p, &heur, sol);
    }
    let out = Output {
        found: sol.found,
        cost: sol.cost,
        moves: sol.moves,
        expansions: sol.expansions,
        heuristic_ms,
        search_ms,
        h_start: sol.h_start,
        simplify_ms: t2.elapsed().as_millis(),
    };
    println!("{}", serde_json::to_string(&out).unwrap());
}
