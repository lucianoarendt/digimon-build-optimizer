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
//! No modo batalhas, `simplify` troca o caminho por um com as mesmas batalhas e trocas e menos espécies
//! diferentes (`DBO_NO_SIMPLIFY=1` desliga, para comparar).

mod simplify;

use serde::{Deserialize, Serialize};
use std::cmp::Reverse;
use std::collections::{BTreeMap, BinaryHeap, HashMap};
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
    /// batalhas e de trocas, preferir o que passa por menos espécies diferentes. 0 = não mexe.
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
/// só fica o nível que nenhum outro nível da mesma aresta domina (as mesmas skills ou mais, custo menor
/// ou igual, ganho de ABI maior ou igual, treino menor ou igual).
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

/// Junta as arestas de uma espécie que têm as mesmas opções e só mudam de destino (ex.: devolver para qualquer
/// um do estágio de baixo). Devolve as opções com `to` = destino, ou `n + i` para o i-ésimo grupo de destinos.
fn group_destinations(opts: &[Opt], n: usize) -> (Vec<Opt>, Vec<Vec<usize>>) {
    type Key = (u64, u32, usize, usize, u32, bool);
    let mut edges: BTreeMap<(usize, usize, bool), Vec<Key>> = BTreeMap::new();
    for o in opts {
        edges.entry((o.from, o.to, o.evo)).or_default().push((o.cost, o.mask, o.gain, o.abi_req, o.train, o.evo));
    }
    let mut same: BTreeMap<(usize, Vec<Key>), Vec<usize>> = BTreeMap::new();
    for ((from, to, _), key) in edges {
        same.entry((from, key)).or_default().push(to);
    }
    let mut groups: Vec<Vec<usize>> = Vec::new();
    let mut index: HashMap<Vec<usize>, usize> = HashMap::new();
    let mut out = Vec::new();
    for ((from, key), dests) in same {
        let to = if dests.len() == 1 {
            dests[0]
        } else {
            n + *index.entry(dests).or_insert_with_key(|d| {
                groups.push(d.clone());
                groups.len() - 1
            })
        };
        out.extend(key.into_iter().map(|(cost, mask, gain, abi_req, train, evo)| {
            Opt { from, to, cost, mask, gain, abi_req, train, evo }
        }));
    }
    (out, groups)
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
                        && q.mask & o.mask == o.mask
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


/// Custo guardado na tabela da heurística. `INFINITE` = não chega ao alvo.
trait Cost: Copy + Ord {
    const INFINITE: Self;
    fn from_u64(v: u64) -> Self;
    /// soma que não passa de `INFINITE`
    fn plus(self, other: Self) -> Self;
}

impl Cost for u64 {
    const INFINITE: u64 = INF;
    fn from_u64(v: u64) -> u64 {
        v
    }
    fn plus(self, other: u64) -> u64 {
        (self + other).min(INF)
    }
}

impl Cost for i32 {
    const INFINITE: i32 = i32::MAX;
    fn from_u64(v: u64) -> i32 {
        v.min(i32::MAX as u64) as i32
    }
    fn plus(self, other: i32) -> i32 {
        self.saturating_add(other)
    }
}

/// Mesma heurística exata de `relaxed(p, 1, true)`, calculada por camadas de ABI.
/// O ABI nunca diminui, então o custo com ABI `a` só depende das camadas acima de `a`
/// (mais as trocas que não dão ABI, resolvidas com um Dijkstra pequeno dentro da camada).
/// Sem a fila gigante do Dijkstra sobre todos os estados: dezenas de vezes mais rápido.
/// Layout: dist[a * tamanho da camada + s * nmask + m]. Depois das `n` espécies, cada camada guarda o mínimo
/// de cada grupo de destinos (`group_destinations`), para não repetir a mesma conta por destino.
///
/// `T` é o tipo do custo: `u64` em geral; `i32` quando ele só conta batalhas e trocas
/// (`without_exp`), que o compilador soma e compara de 4 em 4.
fn relaxed_layers<T: Cost>(p: &Problem) -> (Vec<T>, usize) {
    let n = p.species.len();
    let full = p.full;
    let nmask = (full as usize) + 1;
    let am = p.abi_max;
    let opts = options(p, true);
    let (up_opts, groups) = group_destinations(&opts, n);
    let ls = (n + groups.len()) * nmask; // tamanho de uma camada
    let mut dist = vec![T::INFINITE; ls * (am + 1)];
    let mut fwd: Vec<Vec<usize>> = vec![Vec::new(); n];
    let mut rev_zero: Vec<Vec<usize>> = vec![Vec::new(); n];
    let mut rev_all: Vec<Vec<usize>> = vec![Vec::new(); n];
    for (i, o) in opts.iter().enumerate() {
        rev_all[o.to].push(i);
        if o.gain == 0 {
            rev_zero[o.to].push(i);
        }
    }
    for (i, o) in up_opts.iter().enumerate() {
        fwd[o.from].push(i);
    }
    let tp = &p.training_points;
    let ok = |o: &Opt, a: usize| !o.evo || (a >= o.abi_req && o.train <= tp[a]);

    // custo final na alvo, por máscara
    let t = p.target;
    let tsp = &p.species[t];
    let mut goal = vec![T::INFINITE; nmask];
    for (m, gm) in goal.iter_mut().enumerate() {
        for &l in &levels_for(tsp, p.level_cap, None) {
            if (m as u32 | tsp.mask_at[l]) == full {
                *gm = T::from_u64(if p.free_target { 0 } else { tsp.exp[l] });
                break;
            }
        }
    }

    let mut heap: BinaryHeap<Reverse<(T, u32)>> = BinaryHeap::new();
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
                    let o = &up_opts[oi];
                    if o.gain == 0 || !ok(o, a) {
                        continue;
                    }
                    let a2 = (a + o.gain).min(am);
                    let up = &upper[(a2 - a - 1) * ls + o.to * nmask..];
                    let row = &mut layer[s * nmask..(s + 1) * nmask];
                    let cost = T::from_u64(o.cost);
                    if o.mask == 0 {
                        for (v, &d) in row.iter_mut().zip(&up[..nmask]) {
                            *v = (*v).min(d.plus(cost));
                        }
                    } else {
                        for (m, v) in row.iter_mut().enumerate() {
                            *v = (*v).min(up[m | o.mask as usize].plus(cost));
                        }
                    }
                }
            }
        }
        // trocas dentro da camada (sem ganho de ABI; no teto, todas): Dijkstra reverso
        let rev = if a == am { &rev_all } else { &rev_zero };
        heap.clear();
        for (k, &v) in layer.iter().enumerate() {
            if v < T::INFINITE && !rev[k / nmask].is_empty() {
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
                let nc = c.plus(T::from_u64(o.cost));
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
        // camada pronta: mínimo de cada grupo de destinos
        let (rows, mins) = layer.split_at_mut(n * nmask);
        for (dests, min) in groups.iter().zip(mins.chunks_mut(nmask)) {
            for &t in dests {
                for (v, &d) in min.iter_mut().zip(&rows[t * nmask..(t + 1) * nmask]) {
                    *v = (*v).min(d);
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

enum Table {
    Wide(Vec<u64>),
    /// batalhas e trocas (ver `without_exp`): metade do tamanho e bem mais rápida de calcular
    Coarse(Vec<i32>),
}

impl Table {
    fn at(&self, i: usize) -> u64 {
        match self {
            Table::Wide(h) => h[i],
            Table::Coarse(h) => if h[i] == i32::MAX { INF } else { h[i] as u64 },
        }
    }
}

/// Heurística pronta para consulta: custo mínimo restante de (espécie, skills, ABI).
struct Heuristic {
    h: Table,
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
            let (d1, ls) = relaxed_layers::<u64>(p);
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
        // a versão por camadas já conta o custo exato do ABI; a mochila só ajuda as antigas
        let acost = if layers { Vec::new() } else { abi_costs(p) };
        Heuristic { h: Table::Wide(h), layers, bw, nmask: p.full as usize + 1, nb, ls, acost, abi_max: p.abi_max, target_abi: p.target_abi }
    }

    /// Heurística de um problema `without_exp`. Quem falta mais do que cabe em `i32` (~500 mil batalhas)
    /// vira "não chega": se a busca achar caminho mesmo assim, ele é o ótimo (um melhor não passaria por ali).
    fn coarse(p: &Problem) -> Self {
        let (h, ls) = relaxed_layers::<i32>(p);
        Heuristic {
            h: Table::Coarse(h), layers: true, bw: 1, nmask: p.full as usize + 1, nb: 0, ls, acost: Vec::new(),
            abi_max: p.abi_max, target_abi: p.target_abi,
        }
    }

    fn get(&self, s: usize, m: usize, a: usize) -> u64 {
        let v = if self.layers {
            self.h.at(a.min(self.abi_max) * self.ls + s * self.nmask + m)
        } else {
            let b = if self.bw == 0 { 0 } else { a.min(self.abi_max) / self.bw };
            self.h.at((s * self.nmask + m) * self.nb + b)
        };
        if v >= INF {
            return INF;
        }
        match self.acost.get(self.target_abi.saturating_sub(a)) {
            Some(&abi_only) => v.max(abi_only),
            None => v,
        }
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

/// Peso de 1 batalha em `without_exp`: 1 batalha vale mais que qualquer número de trocas de um caminho.
const COARSE_BATTLE: u64 = 4096;

/// O mesmo problema com o custo reduzido a batalhas e trocas (sem EXP): batalhas × `COARSE_BATTLE` + trocas.
fn without_exp(p: &Problem) -> Problem {
    let all: Vec<usize> = (0..p.species.len()).collect();
    let mut b = restrict(p, &all);
    for sp in &mut b.species {
        for e in &mut sp.exp {
            *e = *e / p.battle_unit * COARSE_BATTLE;
        }
    }
    b.step_cost = 1;
    b.battle_unit = COARSE_BATTLE;
    b
}

/// Tempos em ms para a saída: heurística, A* e escolha das espécies.
type Timing = (u128, u128, u128);

/// Caminho com o mínimo de batalhas, depois de trocas, e poucas espécies diferentes:
/// 1. A* só com batalhas e trocas (heurística pequena e rápida) acha os mínimos;
/// 2. `simplify` escolhe um conjunto pequeno de espécies que ainda permite esses mínimos;
/// 3. o A* completo (batalhas, trocas, EXP), restrito a essas espécies, dá o caminho.
/// `None` = use o A* completo sobre todas as espécies (sem solução aqui, ou nenhum conjunto achado no orçamento).
fn few_species_path(p: &Problem) -> (Option<Solution>, Timing) {
    let t0 = Instant::now();
    let coarse = without_exp(p);
    let heur = Heuristic::coarse(&coarse);
    let t_heur = t0.elapsed().as_millis();
    let t1 = Instant::now();
    let first = astar(&coarse, &heur);
    let t_astar = t1.elapsed().as_millis();
    if !first.found {
        return (None, (t_heur, t_astar, 0));
    }
    let t2 = Instant::now();
    let keep = simplify::fewer_species(&coarse, |s, m, a| heur.get(s, m, a), first.cost, first.moves.len() - 1);
    let path = keep.and_then(|keep| {
        let small = restrict(p, &keep);
        let mut sol = astar(&small, &Heuristic::new(&small));
        if !sol.found || sol.cost / p.battle_unit > first.cost / COARSE_BATTLE || sol.moves.len() > first.moves.len() {
            return None; // não deveria acontecer; na dúvida, o caminho de sempre
        }
        for m in &mut sol.moves {
            m.species = keep[m.species];
            m.to = m.to.map(|t| keep[t]);
        }
        sol.expansions += first.expansions;
        Some(sol)
    });
    (path, (t_heur, t_astar, t2.elapsed().as_millis()))
}

fn main() {
    let mut input = String::new();
    std::io::stdin().read_to_string(&mut input).expect("stdin");
    let p: Problem = serde_json::from_str(&input).expect("problema inválido");

    let simplify = p.battle_unit > 0 && std::env::var("DBO_NO_SIMPLIFY").is_err();
    let (path, (mut heuristic_ms, mut search_ms, simplify_ms)) =
        if simplify { few_species_path(&p) } else { (None, (0, 0, 0)) };
    let sol = path.unwrap_or_else(|| {
        let t0 = Instant::now();
        let heur = Heuristic::new(&p);
        heuristic_ms += t0.elapsed().as_millis();
        let t1 = Instant::now();
        let sol = astar(&p, &heur);
        search_ms += t1.elapsed().as_millis();
        sol
    });
    let out = Output {
        found: sol.found,
        cost: sol.cost,
        moves: sol.moves,
        expansions: sol.expansions,
        heuristic_ms,
        search_ms,
        h_start: sol.h_start,
        simplify_ms,
    };
    println!("{}", serde_json::to_string(&out).unwrap());
}
