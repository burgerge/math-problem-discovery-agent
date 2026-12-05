"""复跑 A007097 修正项的证明、反馈和两次独立审阅。"""

import argparse
from pathlib import Path

from agent_runtime import read_json
from proof_cycle import attempt_proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="本轮使用的新目录")
    parser.add_argument("--model", default="gpt-6.2-sol")
    args = parser.parse_args()
    data = Path(__file__).resolve().parent / "oeis-a007097"
    case = read_json(data / "input.json")["observation"]["candidates"][0]
    approach = (
        "使用 π(a_n)=a_{n-1} 提取商的对数递增量。"
        "以 t_n 为终点对 F(t)=log log t+1/(2t)-1/(t log t) 作泰勒展开，"
        "尝试用一个显式函数的差分控制误差尾和。请给出严格一般证明。"
    )
    args.out.mkdir(parents=True)
    result = attempt_proof(
        args.out,
        case,
        {"approach": approach},
        {"scope": "结论为渐近定理，有限数值不用于证明"},
        args.model,
        4,
    )
    print(f"{result['status']} · {args.out / 'proof-loop.json'}")
    return int(result["status"] != "model_review_passed")


if __name__ == "__main__":
    raise SystemExit(main())
