"""构建并独立复验 WOWII 343 的一般定理。"""

import argparse
from hashlib import sha256
import os
from pathlib import Path
from shutil import copyfile

from agent_runtime import read_json, write_json
from formal_retry import BEGIN, END, compile_lean, repair
from lean_check import inspect_axioms

DEMO = Path(__file__).resolve().parent
THEOREM = "Wowii343Full.wowii343"
VERIFIER = "Wowii343Full.checked_statement"
FOUNDATIONS = ("Wowii343", "Wowii343Root", "Wowii343Components", "Wowii343Count")
MATHLIB = "0df444a360eaa60ab8c11dca51a86af692955474"


def project_libraries(project):
    local = project / ".lake/build/lib/lean"
    packages = project / ".lake/packages"
    if not (local / "FormalConjecturesForMathlib").is_dir() or not packages.is_dir():
        raise ValueError("需要已构建 Formal Conjectures 数学定义和 Mathlib 缓存的项目")
    manifest = read_json(project / "lake-manifest.json")
    if not any(p["name"] == "mathlib" and p["rev"] == MATHLIB for p in manifest["packages"]):
        raise ValueError("Mathlib 版本与第 343 题的构建记录不一致")
    return [local] + [
        path / ".lake/build/lib/lean"
        for path in sorted(packages.iterdir())
        if (path / ".lake/build/lib/lean").is_dir()
    ]


def verify_general(output, lean, project, model=None, repair_rounds=0):
    libraries = project_libraries(project)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, [output, *libraries])))
    modules = []

    def build(source):
        ok, log = compile_lean(lean, source, env)
        (output / f"{source.stem}.log").write_text(log, encoding="utf-8")
        if not ok:
            raise ValueError(f"Lean 构建失败，详见 {source.with_suffix('.log')}")
        modules.append(source)
        return log

    for name in FOUNDATIONS:
        source = (
            DEMO / f"{name}.lean" if name == "Wowii343" else DEMO / "lean-general" / f"{name}.lean"
        )
        build(Path(copyfile(source, output / source.name)))
    general = DEMO / "lean-general" / "Wowii343General.lean"
    target = output / general.name
    accepted = None
    if repair_rounds:
        seed_dir = output / "seed"
        seed_dir.mkdir()
        head, tail = general.read_text(encoding="utf-8").split(BEGIN + "\n", 1)
        seed = seed_dir / general.name
        seed.write_text(
            head
            + BEGIN
            + "\n  exact domination_at_most_half_plus_components G hT hn hdegree\n"
            + END
            + tail.split(END, 1)[1],
            encoding="utf-8",
        )
        history = output / "repair"
        result = repair(seed, history, lean, [output, *libraries], THEOREM, model, repair_rounds)
        accepted = read_json(history / "formal-retry.json")
        if result:
            raise ValueError(f"Lean 修订预算用尽，详见 {history / 'formal-retry.json'}")
        general = history / accepted["rounds"][-1]["source"]
    source = general.read_text(encoding="utf-8")
    audit = f"\n#print axioms {THEOREM}\n"
    if audit.strip() not in source:
        source += audit
    target.write_text(source, encoding="utf-8")
    axioms = inspect_axioms(build(target), [THEOREM])[THEOREM]
    verifier = DEMO / "lean-general" / "Wowii343Verify.lean"
    checked = inspect_axioms(build(Path(copyfile(verifier, output / verifier.name))), [VERIFIER])
    report = {
        "status": "kernel_verified_general",
        "theorem": THEOREM,
        "axioms": axioms,
        "signature_check": checked,
        "mathlib_revision": MATHLIB,
        "source_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in modules},
        "repair": accepted,
    }
    write_json(output / "general-lean-check.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--lean-project", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--repair-rounds", type=int, default=0)
    args = parser.parse_args()
    if not 0 <= args.repair_rounds <= 8:
        parser.error("修订轮数需要为 0 至 8")
    report = verify_general(
        args.out, args.lean.resolve(), args.lean_project.resolve(), args.model, args.repair_rounds
    )
    print(f"{report['status']} · {report['theorem']}", flush=True)


if __name__ == "__main__":
    main()
