//! Núcleo do A* do digimon-build-optimizer.
//!
//! Lê um "problema" em JSON da entrada padrão e escreve a solução em JSON na saída.
//! Não sabe nada de nenhum jogo: o Python pré-calcula, por aresta e por nível, quanto de
//! ABI e de bônus de nível máximo cada troca dá, quanto treino exige, e as skills aprendidas.
//!
//! Estado: (espécie, skills aprendidas, ABI, bônus de nível máximo). Cada troca volta o
//! Digimon ao nível 1, então um movimento é "upar a espécie até L e trocar". Custo = EXP + step_cost.
//! Heurística: custo exato do problema relaxado sem nível máximo, sobre (espécie, skills, ABI),
//! calculado com Dijkstra reverso.

use serde::{Deserialize, Serialize};
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};
use std::io::Read;
use std::time::Instant;

const INF: u64 = u64::MAX / 4;


#[derive(Deserialize)]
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

/// Heurística: custo mínimo até o objetivo no problema relaxado sem nível máximo, sobre
/// (espécie, skills, faixa de ABI). Com faixas de tamanho `bw` (1 = exato), cada faixa é tratada
/// pelo seu ABI mais alto, o que só deixa o relaxado mais otimista: continua admissível.
/// `bw == 0` ignora ABI. Devolve (dist, número de faixas).
fn relaxed(p: &Problem, bw: usize) -> (Vec<u64>, usize) {
    let n = p.species.len();
    let nmask = (p.full as usize) + 1;
    let am = p.abi_max;
    let nb = if bw == 0 { 1 } else { am / bw + 1 };
    let top = |b: usize| if bw == 0 { am } else { (b * bw + bw - 1).min(am) };
    let bucket = |a: usize| if bw == 0 { 0 } else { a.min(am) / bw };
    let idx = |s: usize, m: usize, b: usize| (s * nmask + m) * nb + b;
    let mut dist = vec![INF; n * nmask * nb];
    let mut heap = BinaryHeap::new();
    let cap = p.level_cap;

    // arestas reversas: para cada destino, (origem, índice da aresta)
    let mut rev: Vec<Vec<(usize, usize)>> = vec![Vec::new(); n];
    for (s, sp) in p.species.iter().enumerate() {
        for (ei, e) in sp.edges.iter().enumerate() {
            rev[e.to].push((s, ei));
        }
    }
    // níveis relevantes por espécie (sem nível máximo)
    let lv: Vec<Vec<usize>> = p.species.iter().map(|sp| levels_for(sp, cap, None)).collect();

    // objetivo: estar na alvo com ABI suficiente e upar até completar as skills
    let t = p.target;
    let tsp = &p.species[t];
    for m in 0..nmask {
        let mut best = INF;
        for &l in &lv[t] {
            if (m as u32 | tsp.mask_at[l]) == p.full {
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

    while let Some(Reverse((c, t2, m2, b2))) = heap.pop() {
        if c > dist[idx(t2, m2, b2)] {
            continue;
        }
        for &(s, ei) in &rev[t2] {
            let sp = &p.species[s];
            let e = &sp.edges[ei];
            for &l in lv[s].iter().chain(std::iter::once(&e.min_level)) {
                if l < e.min_level || l > cap {
                    continue;
                }
                let mo = sp.mask_at[l] as usize;
                if mo & !m2 != 0 {
                    continue; // aprenderia skill que o estado de destino não tem
                }
                let nc = c + sp.exp[l] + p.step_cost;
                let g = e.abi_gain[l] as usize;
                // faixas de origem b com faixa seguinte == b2
                let (lo, hi) = if bw == 0 {
                    (0, 0)
                } else {
                    let lo = b2.saturating_sub(g / bw + 2);
                    (lo, b2)
                };
                let base = m2 & !mo;
                let free = m2 & mo;
                for b in lo..=hi {
                    if bw != 0 && bucket(top(b) + g) != b2 {
                        continue;
                    }
                    if bw != 0 && e.evo && (top(b) < e.abi_req || e.train[l] > p.training_points[top(b)]) {
                        continue;
                    }
                    // m | mo == m2: m = (m2 sem mo) + qualquer parte de mo
                    let mut sub = free;
                    loop {
                        let k = idx(s, base | sub, b);
                        if nc < dist[k] {
                            dist[k] = nc;
                            heap.push(Reverse((nc, s, base | sub, b)));
                        }
                        if sub == 0 {
                            break;
                        }
                        sub = (sub - 1) & free;
                    }
                }
            }
        }
    }
    (dist, nb)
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

fn main() {
    let mut input = String::new();
    std::io::stdin().read_to_string(&mut input).expect("stdin");
    let p: Problem = serde_json::from_str(&input).expect("problema inválido");

    let t0 = Instant::now();
    let bw = p.abi_bucket;
    let (h, nb) = relaxed(&p, bw);
    let acost = abi_costs(&p);
    let heuristic_ms = t0.elapsed().as_millis();
    let t1 = Instant::now();

    let nmask = (p.full as usize) + 1;
    let am = p.abi_max;
    let hv = |s: usize, m: usize, a: usize| {
        let b = if bw == 0 { 0 } else { a.min(am) / bw };
        let v = h[(s * nmask + m) * nb + b];
        if v >= INF {
            return INF;
        }
        let ab = if a < p.target_abi { acost[p.target_abi - a] } else { 0 };
        v.max(ab)
    };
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
    let out = Output {
        found: found.is_some(),
        cost,
        moves,
        expansions,
        heuristic_ms,
        search_ms: t1.elapsed().as_millis(),
        h_start,
    };
    println!("{}", serde_json::to_string(&out).unwrap());
}
