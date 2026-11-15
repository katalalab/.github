#!/usr/bin/env python3
"""Offline shell-step integration checks; this is not a GitHub Actions emulator.

Supply reviewed canonical scripts from an immutable katala-os commit. No network
requests, Actions runs, installs, hooks, or changes to the calling checkout occur.
"""

import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile


def run(argv, cwd, env):
    return subprocess.run(argv, cwd=cwd, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=60)


def shell_steps(workflow):
    # Deliberately support only the repository's simple steps layout. Fail when
    # it changes instead of silently testing a stale copy of the shell commands.
    chunks = re.split(r"^      - name: ", workflow, flags=re.MULTILINE)[1:]
    steps = {}
    for chunk in chunks:
        name = chunk.splitlines()[0]
        match = re.search(r"^        run: (.+)$", chunk, re.MULTILINE)
        if not match:
            continue
        if match[1] == "|":
            lines = []
            for line in chunk[match.end():].splitlines()[1:]:
                if line and not line.startswith("          "):
                    break
                lines.append(line[10:])
            steps[name] = "\n".join(lines)
        else:
            steps[name] = match[1]
    expected = ["Fetch the canonical gate",
                "Gate self-test (both-direction canaries)",
                "Reject real hostnames, addresses, home paths and secrets"]
    if list(steps) != expected:
        raise RuntimeError("Workflow step layout changed; review the fixture adapter")
    return list(steps.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("canonical_scripts", type=Path)
    parser.add_argument("--gate-ref", required=True,
                        help="Immutable katala-os commit used to obtain scripts")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.gate_ref):
        parser.error("--gate-ref must be a full commit SHA")
    canonical = args.canonical_scripts.resolve()
    workflow = Path(__file__).resolve().parents[1] / ".github/workflows/instance-data-gate.yml"
    fetch, selftest, scan = shell_steps(workflow.read_text())
    print(f"katala-os source commit: {args.gate_ref}", flush=True)
    for path in [workflow, canonical / "check-no-instance-data.sh",
                 canonical / "test-check-no-instance-data.sh"]:
        print(f"sha256 {path.name}: {hashlib.sha256(path.read_bytes()).hexdigest()}", flush=True)

    # Mock only the remote transport. The workflow's exact fetch shell, chmod,
    # digest, header checks, self-test and scanner commands still execute.
    transport = r'''
curl() {
  [[ "$#" = 4 && "$1" = -sSf && "$3" = -o ]] || return 99
  local file="${2##*/}"
  [[ "$2" = "https://raw.githubusercontent.com/katalalab/katala-os/${GATE_REF}/scripts/$file" ]] || return 99
  case "$FIXTURE_RESPONSE" in
    missing) echo 'fixture transport: HTTP 404, implementation ref unavailable' >&2; return 22 ;;
    html) printf '<html>not a script</html>\n' > "$4" ;;
    ok) cp "$FIXTURE_CANONICAL/$file" "$4" ;;
    *) return 99 ;;
  esac
}
'''
    with tempfile.TemporaryDirectory(prefix="instance-gate-fixture-") as tmp:
        root = Path(tmp)
        # Prevent the operator's Git configuration and hooks affecting fixtures.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   GATE_REF=args.gate_ref, FIXTURE_CANONICAL=str(canonical),
                   FIXTURE_RESPONSE="ok")
        repo = root / "caller"
        repo.mkdir()
        result = run(["git", "-c", "init.templateDir=", "init", "-q", "-b", "fixture"], repo, env)
        if result.returncode:
            raise RuntimeError(result.stdout)

        def check(label, command, want, message):
            result = run(["bash", "-e", "-c", command], repo, env)
            print(f"{label}: expected={want} actual={result.returncode}\n{result.stdout}", flush=True)
            if result.returncode != want or message not in result.stdout:
                raise AssertionError(label)
            return result.stdout

        def canary(text):
            (repo / "canary.txt").write_text(text + "\n")
            result = run(["git", "add", "canary.txt"], repo, env)
            if result.returncode:
                raise RuntimeError(result.stdout)

        safe = "docs at /Users/youruser/work; example net 100.100.100.10"
        canary(safe)
        check("canonical fetch", transport + fetch, 0, "check-no-instance-data.sh")
        check("canonical self-test", selftest, 0, "0 failed")
        check("safe caller", scan, 0, "check-no-instance-data: clean")
        token = "ghp_" + "aaaaBBBBccccDDDDeeee1234"
        canary("token " + token)
        output = check("unsafe credential", scan, 1, "[credential]")
        if token in output:
            raise AssertionError("Credential canary was echoed")
        canary("node " + "192.16" + "8.1.50")
        check("unsafe instance address", scan, 1, "[private address]")
        canary(safe)
        check("repaired caller", scan, 0, "check-no-instance-data: clean")
        env["FIXTURE_RESPONSE"] = "missing"
        check("missing implementation", transport + fetch, 22, "HTTP 404")
        env["FIXTURE_RESPONSE"] = "html"
        check("invalid fetched body", transport + fetch, 1, "gate fetch did not return a script")
        # Restore both files after the failed fetch and verify the same caller.
        env["FIXTURE_RESPONSE"] = "ok"
        check("repaired fetch", transport + fetch, 0, "check-no-instance-data.sh")
        check("scan after repaired fetch", scan, 0, "check-no-instance-data: clean")
    print("Local workflow fixtures: 10 checks passed. See self-test output for skips.")


if __name__ == "__main__":
    main()
