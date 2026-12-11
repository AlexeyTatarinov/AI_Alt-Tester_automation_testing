# -*- coding: utf-8 -*-
"""Автоматический цикл исправления одного бага (план v3), без участия человека.

Шаги: ticket.md -> фиксер (Opus, копия Assets/Scripts, без shell, не видит проверку) -> ветка fix/<id>-auto ->
статические ворота (gates.py) -> run_branch_check.py (красная на main, зелёная на ветке в N сессиях Play, регрессия Robot)
-> ревьюер (Opus, только чтение) -> push в fork, PR, merge -> комментарий и статус в Jira.
Никогда не пушит в origin. Одновременно один драйвер AltTester (замок loop_runs/unity.lock).

Использование:
  python fix_loop.py CC-98 --check cc98_check.py [--ticket файл.md] [--attempts 2] [--sessions 2] [--n 3] [--no-publish]
Код выхода: 0 влито и записано в Jira; 1 не удалось исправить (запись в Jira о неудаче); 2 прогон недействителен.
Все файлы прогона: loop_runs/<id>_auto/ (attempt1/, attempt2/, result.json, summary.md).
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

TEST_AI = r"Test_Ai"
REPO = r"C:\Games\ChopChop"
SCRIPTS_REL = r"UOP1_Project\Assets\Scripts"
LOOP = os.path.join(TEST_AI, "scripts", "loop")
RUNS = os.path.join(TEST_AI, "loop_runs")
LOCK = os.path.join(RUNS, "unity.lock")
PY = sys.executable
FORK_REPO = "AlexeyTatarinov/chopchop-TEST-fork"
CLOUD_ID = "7540bf27-478e-42e8-8e15-be0ef707f70a"
JIRA_TOOLS = ["mcp__claude_ai_Atlassian_MCP__addOrEditJiraIssueComment",
              "mcp__claude_ai_Atlassian_MCP__transitionJiraIssue"]
CLAUDE = r"~\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code\bin\claude.exe"
FIXER_MODEL = "opus"
REVIEWER_MODEL = "opus"

FIXER_PROMPT = """You are an automated bug fixer for the Unity game Chop Chop (C#). Your working folder contains:
- ticket.md: the bug report (read it first);
- Scripts/: a copy of the game's Assets/Scripts folder. Edit files here with the Edit tool. You have no shell and cannot run the game.
Task: make the smallest correct change in Scripts/ that fixes the root cause described in the ticket.
Rules (a script enforces them; a violation rejects your work):
- Edit only existing .cs files under Scripts/. Do not add, delete or rename files.
- At most 40 changed lines in total (added plus removed).
- Do not add try/catch, do not swallow or hide exceptions, do not change or remove Debug.Log/LogError/LogWarning lines, do not change log settings.
- Fix the cause, not the symptom: no stubs, no early returns that skip the intended behaviour, keep existing behaviour that the ticket does not call a bug.
- Some data lives in .asset/.prefab files that you cannot see or edit; if the cause is in data, fix it from code in a way that is correct for the data the ticket describes.
When you finish, reply with: (1) the files you changed, (2) the cause in 2 sentences, (3) what you did not verify. {feedback}"""

REVIEWER_PROMPT = """You are a read-only code reviewer for an automated bug-fix pipeline for the Unity game Chop Chop (C#).
Files in your working folder: ticket.md (the bug), patch.diff (the proposed fix), Scripts/ (the code AFTER the fix; read callers and related files for context).
Judge ONLY these three things: (a) STUB: does the patch hide or skip the problem instead of fixing the cause? (b) LOST BEHAVIOUR: does it remove or change behaviour that the ticket does not call a bug? (c) OUT OF SCOPE: does it change unrelated things? Style, naming and small improvements are NOT reasons to block.
The first line of your reply must be exactly `VERDICT: PASS` or `VERDICT: BLOCK`. Then at most 8 lines: the reasons, citing file and line, and any non-blocking notes."""

JIRA_PROMPT = """Use the Jira tools (cloudId {cloud}) to do exactly this and nothing else:
1. Add one comment to issue {key} with the text below (plain text, English, keep as is).
2. {transition}
Do not edit any other field. Reply with one line: done, or the error.
--- comment text ---
{comment}"""


def run(cmd, cwd=None, timeout=900, inp=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, input=inp)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def git(*a):
    return run(["git", "-C", REPO] + list(a), timeout=300)


def claude(prompt, cwd, model, tools, perm, extra=None, timeout=1500, mcp=False):
    cmd = [CLAUDE, "-p", "--model", model, "--tools", tools, "--permission-mode", perm,
           "--no-session-persistence"] + ([] if mcp else ["--strict-mcp-config"]) + (extra or [])
    return run(cmd, cwd=cwd, timeout=timeout, inp=prompt)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def tree_diff(a, b):
    """Список (относительный путь, статус) отличий двух деревьев .cs."""
    out = []
    for root, _, files in os.walk(b):
        for f in files:
            pb = os.path.join(root, f)
            rel = os.path.relpath(pb, b)
            pa = os.path.join(a, rel)
            if not os.path.exists(pa):
                out.append((rel, "A"))
            elif open(pa, "rb").read() != open(pb, "rb").read():
                out.append((rel, "M"))
    for root, _, files in os.walk(a):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), a)
            if not os.path.exists(os.path.join(b, rel)):
                out.append((rel, "D"))
    return out


def jira_note(key, comment, transition):
    tr = ("Transition the issue to status 'Ready for Testing' (transition id 5)." if transition
          else "Do not change the status.")
    p = JIRA_PROMPT.format(cloud=CLOUD_ID, key=key, transition=tr, comment=comment)
    c, out = claude(p, TEST_AI, "sonnet", "", "dontAsk", ["--allowedTools"] + JIRA_TOOLS, timeout=300, mcp=True)
    return out.strip()[-200:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key")
    ap.add_argument("--check", required=True)
    ap.add_argument("--ticket")
    ap.add_argument("--attempts", type=int, default=2)
    ap.add_argument("--sessions", type=int, default=2)
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--no-publish", action="store_true")
    a = ap.parse_args()
    key = a.key
    kid = key.lower().replace("-", "")
    base = os.path.join(RUNS, kid + "_auto")
    os.makedirs(base, exist_ok=True)
    check = os.path.join(LOOP, a.check)
    ticket_src = a.ticket or os.path.join(RUNS, kid + "_ticket.md")
    res = {"key": key, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "attempts": []}

    def finish(code, verdict, note=""):
        res["verdict"] = verdict
        res["note"] = note
        res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        json.dump(res, open(os.path.join(base, "result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        with open(os.path.join(base, "summary.md"), "w", encoding="utf-8") as f:
            f.write("# %s: %s\n\n%s\n\n" % (key, verdict, note))
            for t in res["attempts"]:
                f.write("- attempt %(n)d: %(stage)s | %(detail)s\n" % t)
        print("ИТОГ %s: %s %s" % (key, verdict, note), flush=True)
        return code

    if not os.path.exists(check) or not os.path.exists(ticket_src):
        return finish(2, "INVALID", "нет проверки или ticket.md")
    shaf = os.path.join(RUNS, kid + "_check.sha")
    h = sha(check)
    if os.path.exists(shaf) and h not in open(shaf, encoding="utf-8").read():
        return finish(2, "INVALID", "проверка изменилась после записи хэша (%s)" % shaf)
    res["check_sha256"] = h
    c, out = git("status", "--porcelain", "--untracked-files=no")
    if out.strip():
        return finish(2, "INVALID", "дерево не чистое: " + out[:120])
    c, out = git("rev-parse", "--abbrev-ref", "HEAD")
    if out.strip() != "main":
        return finish(2, "INVALID", "репозиторий не на main: " + out.strip())
    git("fetch", "fork")
    git("merge", "--ff-only", "fork/main")
    c, base_sha = git("rev-parse", "HEAD")
    res["main_sha"] = base_sha.strip()

    feedback = ""
    for n in range(1, a.attempts + 1):
        ad = os.path.join(base, "attempt%d" % n)
        shutil.rmtree(ad, ignore_errors=True)
        os.makedirs(ad)
        att = {"n": n, "stage": "start", "detail": ""}
        res["attempts"].append(att)
        shutil.copy(ticket_src, os.path.join(ad, "ticket.md"))
        shutil.copytree(os.path.join(REPO, SCRIPTS_REL), os.path.join(ad, "Scripts"))
        orig = os.path.join(REPO, SCRIPTS_REL)
        print("== попытка %d: фиксер (%s)" % (n, FIXER_MODEL), flush=True)
        c, out = claude(FIXER_PROMPT.format(feedback=feedback), ad, FIXER_MODEL, "Read,Grep,Glob,Edit", "acceptEdits")
        open(os.path.join(ad, "fixer_reply.txt"), "w", encoding="utf-8").write(out)
        changed = tree_diff(orig, os.path.join(ad, "Scripts"))
        if not changed:
            att.update(stage="fixer", detail="фиксер ничего не изменил")
            feedback = "Your previous attempt changed nothing. You must edit a file."
            continue
        branch = "fix/%s-auto" % kid
        git("checkout", "main")
        git("branch", "-D", branch)
        c, out = git("checkout", "-b", branch)
        if c != 0:
            return finish(2, "INVALID", "ветка: " + out[:120])
        for rel, st in changed:
            if st == "M":
                shutil.copy(os.path.join(ad, "Scripts", rel), os.path.join(orig, rel))
        git("add", "-A", "--", SCRIPTS_REL.replace("\\", "/"))
        msg = ("Fix %s (automated): see ticket\n\nGenerated by the automated fix loop (%s fixer), checked by AltTester "
               "regression and an independent reviewer.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>" % (key, FIXER_MODEL))
        git("commit", "-m", msg)
        git("checkout", "main")
        c, diff = git("diff", "main.." + branch)
        open(os.path.join(ad, "patch.diff"), "w", encoding="utf-8").write(diff)
        # ворота
        c, out = run([PY, "-X", "utf8", os.path.join(LOOP, "gates.py"), REPO, "main", branch])
        open(os.path.join(ad, "gates.txt"), "w", encoding="utf-8").write(out)
        if c != 0:
            att.update(stage="gates", detail=out.strip().splitlines()[-2][:150] if out.strip() else "ворота")
            feedback = "Your previous attempt was rejected by a static gate: " + " | ".join(out.strip().splitlines()[-4:])
            continue
        # проверка в Unity под замком
        t0 = time.time()
        while True:
            try:
                fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                break
            except FileExistsError:
                if time.time() - t0 > 3600:
                    return finish(2, "INVALID", "замок Unity занят больше часа")
                time.sleep(20)
        try:
            outp = os.path.join(ad, "check")
            c, out = run([PY, "-X", "utf8", os.path.join(LOOP, "run_branch_check.py"), branch, str(a.n), outp,
                          str(a.sessions), "--regression", "--script", a.check], timeout=3000)
        finally:
            try:
                os.remove(LOCK)
            except OSError:
                pass
        open(os.path.join(ad, "check.log"), "w", encoding="utf-8").write(out)
        tail = " | ".join(out.strip().splitlines()[-4:])
        if c == 2:
            att.update(stage="check", detail="прогон недействителен: " + tail[:200])
            return finish(2, "INVALID", "прогон недействителен: " + tail[:300])
        if c != 0:
            att.update(stage="check", detail="красная: " + tail[:200])
            feedback = ("Your previous attempt was applied and an automated behavioural check in the running game is still red "
                        "or the regression failed. Last lines of its output: " + tail[:600] +
                        ". The files in Scripts/ are the ORIGINAL code again; produce a corrected fix.")
            continue
        # ревью
        print("== ревью (%s)" % REVIEWER_MODEL, flush=True)
        rd = os.path.join(ad, "review")
        os.makedirs(rd)
        shutil.copy(os.path.join(ad, "ticket.md"), rd)
        shutil.copy(os.path.join(ad, "patch.diff"), rd)
        shutil.copytree(os.path.join(ad, "Scripts"), os.path.join(rd, "Scripts"))
        c, out = claude(REVIEWER_PROMPT, rd, REVIEWER_MODEL, "Read,Grep,Glob", "dontAsk")
        open(os.path.join(ad, "review.txt"), "w", encoding="utf-8").write(out)
        first = out.strip().splitlines()[0] if out.strip() else ""
        if "VERDICT: PASS" not in first:
            att.update(stage="review", detail="ревьюер заблокировал: " + out.strip()[:250].replace("\n", " "))
            feedback = "Your previous attempt passed the checks but a reviewer blocked it: " + out.strip()[:500]
            continue
        att.update(stage="green", detail="проверка зелёная, регрессия цела, ревью PASS")
        # публикация
        if a.no_publish:
            return finish(0, "GREEN_NOT_PUBLISHED", "ветка %s, --no-publish" % branch)
        c, o1 = git("push", "fork", branch)
        c2, o2 = run(["gh", "pr", "create", "--repo", FORK_REPO, "--base", "main", "--head", branch, "--title",
                      "Fix %s (automated fix loop)" % key, "--body",
                      "Automated fix for %s. Fixer: %s. Check: %s (sha256 %s). Two Play sessions green, Robot regression, "
                      "independent reviewer PASS.\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)"
                      % (key, FIXER_MODEL, a.check, h[:12])])
        import re
        m = re.search(r"https://github\.com/\S+/pull/\d+", o2)
        pr = m.group(0) if m else ""
        c3, o3 = run(["gh", "pr", "merge", pr, "--repo", FORK_REPO, "--merge"]) if pr else (1, "pr create failed")
        c2 = 0 if pr else c2
        git("fetch", "fork")
        git("merge", "--ff-only", "fork/main")
        c, msha = git("rev-parse", "--short", "HEAD")
        res["pr"] = pr
        res["merge_sha"] = msha.strip()
        if c2 != 0 or c3 != 0:
            return finish(2, "INVALID", "push/PR/merge: " + (o1 + o2 + o3)[-250:])
        comment = ("Automated fix loop (AI fixer %s, independent reviewer %s). Fix merged into the test fork: %s (%s). "
                   "AltTester check %s (sha256 %s): red on main, green in %d Play sessions on the fix; Robot regression passed; "
                   "reviewer verdict PASS. Editor only, not a player build. Status set to Ready for Testing, not Done: "
                   "please verify in a build." % (FIXER_MODEL, REVIEWER_MODEL, pr, res["merge_sha"], a.check, h[:12], a.sessions))
        res["jira"] = jira_note(key, comment, True)
        return finish(0, "FIXED", "PR %s, merge %s" % (pr, res["merge_sha"]))
    comment = ("Automated fix loop: no accepted fix after %d attempts (AI fixer %s). Last stage: %s. "
               "Nothing was merged. Status unchanged. Details: loop_runs/%s_auto in the test folder." %
               (a.attempts, FIXER_MODEL, res["attempts"][-1]["stage"], kid))
    res["jira"] = jira_note(key, comment, False)
    return finish(1, "NOT_FIXED", "после %d попыток; последняя стадия: %s" % (a.attempts, res["attempts"][-1]["stage"]))


if __name__ == "__main__":
    sys.exit(main())
