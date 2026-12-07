// Visiting order: open path from a fixed start (the station) that minimises
// total walking distance. Nearest-neighbour seed + 2-opt improvement – exact
// enough for the 4–14 stops a short video can show.

export function bestOpenPath(dist: number[][], start = 0): number[] {
  const n = dist.length;
  if (n <= 2) return [...Array(n).keys()];
  // nearest neighbour
  const path = [start];
  const left = new Set([...Array(n).keys()].filter((i) => i !== start));
  while (left.size) {
    const last = path[path.length - 1];
    let best = -1;
    for (const j of left) if (best === -1 || dist[last][j] < dist[last][best]) best = j;
    path.push(best);
    left.delete(best);
  }
  const cost = (p: number[]) => p.slice(1).reduce((s, v, i) => s + dist[p[i]][v], 0);
  // 2-opt (keep index 0 fixed; end is free)
  let improved = true;
  let bestCost = cost(path);
  let cur = path;
  while (improved) {
    improved = false;
    for (let i = 1; i < n - 1; i++) {
      for (let k = i + 1; k < n; k++) {
        const cand = [...cur.slice(0, i), ...cur.slice(i, k + 1).reverse(), ...cur.slice(k + 1)];
        const c = cost(cand);
        if (c + 1e-6 < bestCost) {
          cur = cand;
          bestCost = c;
          improved = true;
        }
      }
    }
  }
  return cur;
}
