"use strict";

const assert = require("node:assert/strict");
const {certify, checkPhysicalTransitions} = require("./certify-best-fit");

const weights = [411, 386, 376, 361, 346, 329, 311, 295, 285, 270, 257, 245, 233, 222];
const verified = certify(weights, 115914870n, 100000000n, 11, 200);
assert.equal(verified.chain.n, 507903);
checkPhysicalTransitions(verified.chain, weights.length);
console.log(JSON.stringify({
  states: verified.chain.n,
  itemTypes: verified.chain.types,
  minimumIntegerDrift: String(verified.min),
  exactLowerBound: String(verified.numerator) + "/" + String(verified.divisor),
  approximateLowerBound: Number(verified.numerator) / Number(verified.divisor)
}));
