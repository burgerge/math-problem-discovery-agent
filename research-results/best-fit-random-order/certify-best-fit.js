"use strict";

const assert = require("node:assert/strict");

// 一种状态由混合双件箱的位集、单件箱和小件双件箱的最大物品编号确定。
function makeChain(k) {
  const types = 2 * k + 1;
  const key = (mask, single, pair) => ((mask * (types + 1) + single + 1) * (k + 1) + pair + 1);
  const states = [[0, -1, -1]];
  const indices = new Map([[0, 0]]);
  const edgeCount = ((2 ** k) * (2 * k + 3) - 1) * types;
  const trans = new Int32Array(edgeCount);
  const costs = new Uint8Array(edgeCount);

  function enroll(mask, single, pair) {
    const id = key(mask, single, pair);
    if (!indices.has(id)) {
      indices.set(id, states.length);
      states.push([mask, single, pair]);
    }
    return indices.get(id);
  }

  for (let s = 0; s < states.length; s++) {
    const [mask, single, pair] = states[s];
    for (let item = 0; item < types; item++) {
      let nextMask = mask;
      let nextSingle = single;
      let nextPair = pair;
      let opensBin = 0;

      if (item === 0) {
        nextSingle = single < 0 ? 0 : -1;
        opensBin = single < 0 ? 1 : 0;
      } else if (item > k) {
        const index = item - k - 1;
        if (pair >= 0 && pair <= index) {
          nextPair = -1;
        } else if (single >= 0) {
          if (single >= 1 && single <= k && single - 1 <= index) {
            nextMask |= 1 << index;
          }
          nextSingle = -1;
        } else {
          nextSingle = item;
          opensBin = 1;
        }
      } else {
        const index = item - 1;
        const eligible = mask & (-1 << index);
        if (eligible) {
          nextMask = mask ^ (eligible & -eligible);
        } else if (pair >= 0) {
          nextPair = -1;
        } else if (single >= 0) {
          if (single > k && single - k - 1 >= index) {
            nextMask |= 1 << (single - k - 1);
          }
          if (single >= 1 && single <= k) {
            nextPair = Math.max(index, single - 1);
          }
          nextSingle = -1;
        } else {
          nextSingle = item;
          opensBin = 1;
        }
      }

      const edge = s * types + item;
      trans[edge] = enroll(nextMask, nextSingle, nextPair);
      costs[edge] = opensBin;
    }
  }

  assert.equal(states.length * types, edgeCount);
  return {
    trans,
    costs,
    n: states.length,
    types,
    states,
    indices,
    key
  };
}

// 相对价值迭代，每次将空状态的势固定为零。
function approximatePotential(chain, probabilities) {
  const {n, types, trans, costs} = chain;
  let potential = new Float64Array(n);
  let nextPotential = new Float64Array(n);
  const gain = new Float64Array(n);
  for (let s = 0; s < n; s++) {
    for (let item = 0; item < types; item++) {
      gain[s] += probabilities[item] * costs[s * types + item];
    }
  }

  for (let iteration = 0; iteration < 1800; iteration++) {
    let minDrift = 1;
    let maxDrift = 0;
    for (let s = 0; s < n; s++) {
      let value = gain[s];
      for (let item = 0; item < types; item++) {
        value += probabilities[item] * potential[trans[s * types + item]];
      }
      nextPotential[s] = value;
      const drift = value - potential[s];
      minDrift = Math.min(minDrift, drift);
      maxDrift = Math.max(maxDrift, drift);
    }
    if (maxDrift - minDrift < 1e-12) break;

    const baseline = nextPotential[0];
    for (let s = 0; s < n; s++) {
      nextPotential[s] -= baseline;
    }
    [potential, nextPotential] = [nextPotential, potential];
  }
  return potential;
}

// 将论文中的几何级数尺寸变成同分母整数。
function physicalSizes(k) {
  const base = 256n, unit = base ** BigInt(k);
  const small = new Array(k), large = new Array(k);
  let tail = 0n;
  for (let i = k - 1; i >= 0; i--) {
    tail += base ** BigInt(i);
    small[i] = 2n * unit - 3n * tail;
    large[i] = 2n * unit + 6n * tail;
  }
  return {capacity: 6n * unit, load: [3n * unit, ...small, ...large]};
}

// 每一类未封箱保留载荷的下端和上端，用原尺寸核对可容纳性与 Best Fit 的选择。
function checkPhysicalTransitions(chain, k) {
  const {states, indices, key, trans, costs, types} = chain;
  const {capacity, load} = physicalSizes(k);
  const minSize = load[1];

  function encode(bins) {
    let mask = 0, singleton = -1, pair = -1;
    for (const bin of bins) {
      if (bin.length === 1) {
        assert.equal(singleton, -1);
        singleton = bin[0];
      } else if (bin[0] <= k && bin[1] <= k) {
        assert.equal(pair, -1);
        assert(bin[0] >= 1 && bin[1] >= 1);
        pair = Math.max(...bin) - 1;
      } else {
        const large = Math.max(...bin);
        const bit = 1 << (large - k - 1);
        assert(large > k && Math.min(...bin) >= 1 && Math.min(...bin) <= k);
        assert.equal(mask & bit, 0);
        mask |= bit;
      }
    }
    return indices.get(key(mask, singleton, pair));
  }

  assert(minSize * 4n > capacity);
  for (let s = 0; s < states.length; s++) {
    const [mask, singleton, pair] = states[s];
    const bins = [];
    if (singleton >= 0) bins.push({lo: [singleton], hi: [singleton]});
    if (pair >= 0) bins.push({lo: [1, pair + 1], hi: [pair + 1, pair + 1]});
    for (let i = 0; i < k; i++) {
      if (mask & (1 << i)) bins.push({lo: [1, k + 1 + i], hi: [i + 1, k + 1 + i]});
    }
    for (const bin of bins) {
      bin.min = bin.lo.reduce((a, j) => a + load[j], 0n);
      bin.max = bin.hi.reduce((a, j) => a + load[j], 0n);
      assert(bin.max + minSize <= capacity);
    }
    for (let z = 0; z < types; z++) {
      const item = load[z];
      const eligible = bins.filter(bin => bin.min + item <= capacity);
      assert(eligible.every(bin => bin.max + item <= capacity));
      const best = eligible.reduce((a, b) => a === null || b.min > a.min ? b : a, null);
      assert(eligible.every(bin => bin === best || bin.max < best.min));
      const edge = s * types + z;
      assert.equal(costs[edge], best === null ? 1 : 0);
      for (const end of ["lo", "hi"]) {
        const next = [];
        for (const bin of bins) {
          if (bin !== best) {
            next.push(bin[end]);
          } else {
            const canStayOpen = bin[end].reduce((a, j) => a + load[j], item) + minSize <= capacity;
            if (canStayOpen) next.push([...bin[end], z]);
          }
        }
        if (best === null) next.push([z]);
        assert.equal(trans[edge], encode(next));
      }
    }
  }
}

// 浮点迭代只找势函数。最终界逐状态用 BigInt 精确核验。
function certify(frequencies, targetNumerator, targetDenominator, zNumerator = 7, zDenominator = 100) {
  const sum = frequencies.reduce((a, b) => a + b, 0);
  const chain = makeChain(frequencies.length);
  const {n, types, trans, costs} = chain;
  const scale = 10000000000n;
  const rest = zDenominator - zNumerator;
  const p = [3 * zNumerator * sum, ...frequencies.map(v => 2 * rest * v), ...frequencies.map(v => rest * v)].map(BigInt);
  const denominator = BigInt(3 * zDenominator * sum);
  assert.equal(p.reduce((a, b) => a + b, 0n), denominator);
  const approximate = approximatePotential(chain, p.map(x => Number(x) / Number(denominator)));
  const h = Array.from(approximate, x => BigInt(Math.round(x * Number(scale))));
  let min = null;
  for (let s = 0; s < n; s++) {
    let drift = -denominator * h[s];
    for (let i = 0; i < types; i++) {
      const edge = s * types + i;
      drift += p[i] * (h[trans[edge]] + scale * BigInt(costs[edge]));
    }
    if (min === null || drift < min) min = drift;
  }
  const numerator = BigInt(6 * zDenominator) * min;
  const divisor = BigInt(2 * zDenominator + zNumerator) * denominator * scale;
  assert(numerator * targetDenominator > targetNumerator * divisor);
  return {chain, numerator, divisor, min};
}

module.exports = {makeChain, certify, checkPhysicalTransitions};

if (require.main === module) {
  const tiny = makeChain(1);
  assert.equal(tiny.n, 9);
  checkPhysicalTransitions(tiny, 1);

  const published = [411, 386, 376, 361, 346, 329, 311, 295, 285];
  const baseline = certify(published, 115582656n, 100000000n);
  assert.equal(baseline.chain.n, 10751);

  const candidate = [...published, 270, 257];
  const result = certify(candidate, 115749n, 100000n);
  assert.equal(result.chain.n, 51199);
  checkPhysicalTransitions(result.chain, candidate.length);

  for (const [name, checked] of [["论文基线", baseline], ["十一层构造", result]]) {
    console.log(name, JSON.stringify({
      states: checked.chain.n,
      itemTypes: checked.chain.types,
      minimumIntegerDrift: String(checked.min),
      exactLowerBound: String(checked.numerator) + "/" + String(checked.divisor),
      approximateLowerBound: Number(checked.numerator) / Number(checked.divisor)
    }));
  }
}
