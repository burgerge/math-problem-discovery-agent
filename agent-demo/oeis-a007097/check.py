"""用两种筛法复算有限项，分别输出主项归一化和修正后归一化。"""

from decimal import Decimal, localcontext
from math import isqrt
import json


def sieve(limit):
    prime = bytearray(b"\1") * (limit + 1)
    prime[:2] = b"\0\0"
    for p in range(2, isqrt(limit) + 1):
        if prime[p]:
            prime[p * p :: p] = b"\0" * ((limit - p * p) // p + 1)
    return prime


def recurrence(limit):
    values = [1]
    step = 0
    for value, is_prime in enumerate(sieve(limit)):
        if is_prime:
            step += 1
            if step == values[-1]:
                values.append(value)
    return values


def small_primes(limit):
    primes = []
    for value in range(2, limit + 1):
        if all(value % p for p in primes if p * p <= value):
            primes.append(value)
    return primes


def verify_rank(values, block_size=262_144):
    """用试除生成小素数，然后按区间独立重算 π(a_n)。"""
    if not values or values[0] != 1 or any(v <= u for u, v in zip(values, values[1:])):
        return False
    divisors = small_primes(isqrt(values[-1]))
    total = 0
    left = 2
    for expected, end in zip(values, values[1:]):
        last_prime = False
        while left <= end:
            right = min(left + block_size - 1, end)
            marked = bytearray(b"\1") * (right - left + 1)
            for p in divisors:
                if p * p > right:
                    break
                start = max(p * p, ((left + p - 1) // p) * p)
                if start <= right:
                    marked[start - left :: p] = b"\0" * ((right - start) // p + 1)
            total += marked.count(1)
            last_prime = bool(marked[-1])
            left = right + 1
        if not last_prime or total != expected:
            return False
    return True


def compare_normalizations(values):
    with localcontext() as context:
        context.prec = 45
        prod = Decimal(1)
        rows = []
        for n, value in enumerate(values[1:], 1):
            t = Decimal(value).ln()
            prod *= t
            if n < 5:
                continue
            ell = t.ln()
            ratio = prod / value
            correction = 1 / (2 * t) - 1 / (t * ell)
            rows.append(
                {
                    "n": n,
                    "a_n": value,
                    "R_n": f"{ratio:.14f}",
                    "R_n_over_log_log_a_n": f"{ratio / ell:.14f}",
                    "R_n_over_corrected_factor": f"{ratio / (ell * correction.exp()):.14f}",
                }
            )
        return rows


def main():
    values = recurrence(10_000_000)
    if len(values) != 12 or not verify_rank(values):
        raise RuntimeError("两种筛法未能复现前 11 步素数索引")
    result = {
        "verified_first_index": 0,
        "verified_last_index": len(values) - 1,
        "terms": values,
        "rows": compare_normalizations(values),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
