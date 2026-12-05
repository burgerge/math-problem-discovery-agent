"use strict";

const assert = require("node:assert/strict");
const {certify} = require("./certify-best-fit");

const weights = [
  411, 386, 376, 361, 346, 329, 311, 295, 285,
  270, 257, 245, 233, 222, 212, 202, 192
];
const verified = certify(weights, 116020032n, 100000000n, 9, 200);
assert.equal(verified.chain.n, 4849663);
console.log(JSON.stringify({
  states: verified.chain.n,
  itemTypes: verified.chain.types,
  minimumIntegerDrift: String(verified.min),
  exactLowerBound: String(verified.numerator) + "/" + String(verified.divisor),
  approximateLowerBound: Number(verified.numerator) / Number(verified.divisor)
}));
