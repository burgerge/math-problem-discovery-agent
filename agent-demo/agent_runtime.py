"""供研究演示复用的 Codex 结构化输出入口。"""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

CODEX_TIMEOUT = 120


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def call_codex(prompt, properties, model, *, reasoning_effort=None, timeout=CODEX_TIMEOUT):
    schema = {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }
    with TemporaryDirectory(prefix="research-codex-") as directory:
        scratch = Path(directory)
        schema_path = scratch / "decision-schema.json"
        message_path = scratch / "decision.json"
        write_json(schema_path, schema)
        command = [
            "codex",
            "exec",
            "--ignore-user-config",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--cd",
            str(scratch),
            "--output-schema",
            str(schema_path),
            "--output-last-message",
            str(message_path),
        ]
        if model:
            command.extend(["--model", model])
        if reasoning_effort:
            command.extend(["-c", f'model_reasoning_effort="{reasoning_effort}"'])
        result = subprocess.run(
            [*command, "-"],
            cwd=scratch,
            input=prompt,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=timeout,
        )
        if result.returncode:
            tail = result.stderr.strip().splitlines()[-3:]
            raise RuntimeError(f"Codex 退出码 {result.returncode}\n" + "\n".join(tail))
        answer = read_json(message_path)
    if (
        not isinstance(answer, dict)
        or answer.keys() != properties.keys()
        or any(not isinstance(value, str) or not value.strip() for value in answer.values())
    ):
        missing = [
            key
            for key in properties
            if not isinstance(answer, dict)
            or not isinstance(answer.get(key), str)
            or not answer[key].strip()
        ]
        suffix = f"（{', '.join(missing)}）" if missing else ""
        raise ValueError("Codex 输出缺少要求的非空文本字段" + suffix)
    return answer
