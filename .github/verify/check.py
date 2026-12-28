"""Course 1 progress checklist.

Checks the state of the repository on GitHub (main, tags, the bot PR, the
ruleset) against the final assignment, writes a checklist to the run summary,
and exits non-zero until every automated item passes.

Needs: a full clone (fetch-depth 0), the gh CLI, GH_TOKEN, GITHUB_REPOSITORY.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "")
OWNER = REPO.split("/")[0] if REPO else ""
MAIN = "origin/" + os.environ.get("DEFAULT_BRANCH", "main")
TEAMMATE_BRANCH = "origin/feature/pricing-update"
BOT_BRANCH = "bot/add-shipping-rules"
ANSWER_HEADINGS = ["4.2", "5.2", "5.4"]


def run(*cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def gh_json(*args: str):
    result = run("gh", *args)
    if result.returncode != 0:
        return None
    return json.loads(result.stdout or "null")


def show(path: str) -> str | None:
    result = run("git", "show", f"{MAIN}:{path}")
    return result.stdout if result.returncode == 0 else None


# Each check returns (passed, detail).

def check_conflict():
    if run("git", "rev-parse", "--verify", "-q", TEAMMATE_BRANCH).returncode != 0:
        return False, "`feature/pricing-update` not found — run **Actions ▸ Course setup** (unit 1.2)."
    if run("git", "merge-base", "--is-ancestor", TEAMMATE_BRANCH, MAIN).returncode != 0:
        return False, "`feature/pricing-update` isn't merged into `main` yet (unit 3.3)."
    markers = run("git", "grep", "-n", "-E", "^(<<<<<<<|>>>>>>>)( |$)", MAIN, "--", ".", ":!.github")
    if markers.stdout.strip():
        first = markers.stdout.strip().splitlines()[0].split(":", 1)[1]
        return False, f"Conflict markers are still in `main`: `{first}`"
    return True, "Merged into `main`, no conflict markers left."


def check_pricing_valid():
    text = show("pricing.txt")
    if text is None:
        return False, "`pricing.txt` is missing from `main`."
    sys.path.insert(0, str(Path.cwd()))
    from shop.catalog import load_catalog  # stdlib only

    tmp = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "pricing.txt"
    tmp.write_text(text)
    try:
        catalog = load_catalog(tmp)
    except Exception as exc:  # noqa: BLE001 — any parse error is the learner's signal
        return False, f"The app can't read `pricing.txt` on `main`: {exc}"
    return True, f"The app reads it: {len(catalog.products)} products."


def check_review():
    prs = gh_json("pr", "list", "--repo", REPO, "--head", BOT_BRANCH, "--state", "all", "--json", "number")
    if not prs:
        return False, "Bot PR not found — run **Actions ▸ Course setup** (unit 1.2)."
    number = prs[0]["number"]
    comments = gh_json("api", f"repos/{REPO}/pulls/{number}/comments", "--paginate") or []
    mine = [c for c in comments if c.get("user", {}).get("login") == OWNER]
    if len(mine) < 2:
        return False, f"{len(mine)} of 2 inline comments on the bot PR (#{number}) (unit 3.1)."
    return True, f"{len(mine)} inline comments on PR #{number}."


def check_ruleset():
    branch = MAIN.split("/", 1)[1]
    rules = gh_json("api", f"repos/{REPO}/rules/branches/{branch}")
    if rules is None:
        return False, "Couldn't read the rules for `main`."
    if not any(rule.get("type") == "pull_request" for rule in rules):
        return False, "No active ruleset requiring a pull request on `main` (unit 4.2)."
    return True, "A ruleset requires a pull request before merging into `main`."


def check_tag_and_release():
    kind = run("git", "cat-file", "-t", "v1.0.0").stdout.strip()
    if not kind:
        return False, "Tag `v1.0.0` not found — did you push it? (unit 4.1)"
    if kind != "tag":
        return False, "`v1.0.0` is a lightweight tag — recreate it with `git tag -a` (unit 4.1)."
    if run("gh", "release", "view", "v1.0.0", "--repo", REPO).returncode != 0:
        return False, "Annotated tag found, but no Release published from it (unit 4.1)."
    return True, "Annotated tag `v1.0.0` with a published Release."


def check_answers():
    text = show("ANSWERS.md")
    if text is None:
        return False, "`ANSWERS.md` is missing from `main`."
    sections = re.split(r"(?m)^## ", text)[1:]
    missing = []
    for heading in ANSWER_HEADINGS:
        body = next((s.split("\n", 1)[1] for s in sections if s.startswith(heading) and "\n" in s), "")
        body = re.sub(r"<!--.*?-->", "", body, flags=re.S).strip()
        if not body:
            missing.append(heading)
    if missing:
        return False, "No answer yet under: " + ", ".join(missing) + ". (Answers count once they're in `main`.)"
    return True, "An answer under every heading."


CHECKS = [
    ("Conflict resolved and merged", check_conflict),
    ("`pricing.txt` is valid", check_pricing_valid),
    ("Code review of the bot PR", check_review),
    ("`main` is protected", check_ruleset),
    ("Tag and Release `v1.0.0`", check_tag_and_release),
    ("`ANSWERS.md` filled in", check_answers),
]


def main() -> int:
    lines = ["## Course 1 progress", "", "| | Item | Details |", "| --- | --- | --- |"]
    passed_all = True
    for name, check in CHECKS:
        try:
            passed, detail = check()
        except Exception as exc:  # noqa: BLE001 — report, don't crash the checklist
            passed, detail = False, f"Check error: {exc}"
        passed_all &= passed
        lines.append(f"| {'✅' if passed else '⬜'} | {name} | {detail} |")
    lines.append("| ➖ | Recovery with reflog | Not checked automatically — your reflog lives only on your machine. |")
    lines.append("")
    lines.append("All automated items done. 🎉" if passed_all else "This check stays red until every item above is done.")

    report = "\n".join(lines)
    print(report)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(report + "\n")
    return 0 if passed_all else 1


if __name__ == "__main__":
    sys.exit(main())
