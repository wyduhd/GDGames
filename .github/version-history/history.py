"""Preview the README version index. Only --publish writes to origin."""
import argparse
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import quote, urlsplit

START = "<!-- versions:start -->"
END = "<!-- versions:end -->"
BOT = "41898282+github-actions[bot]@users.noreply.github.com"
SYNC = "chore: 同步 README 版本记录"
EMPTY = "首个版本将在接入提交进入默认分支后生成。\n"
ZONE = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
NOTES = ROOT / "notes.json"


def repository_id(url):
    """Accept GitHub.com remotes without copying credentials to the README."""
    if url.startswith("git@github.com:"):
        slug = url.split(":", 1)[1]
    else:
        parsed = urlsplit(url)
        if parsed.scheme not in ("https", "ssh") or parsed.hostname != "github.com":
            raise ValueError("需要 github.com 的 HTTPS 或 SSH origin")
        slug = parsed.path.lstrip("/")
    slug = slug.rstrip("/").removesuffix(".git")
    if not re.fullmatch(r"[A-Za-z0-9-]+/[\w.-]+", slug, re.ASCII) or slug.split("/")[1] in (".", ".."):
        raise ValueError("需要有效的 GitHub OWNER/REPO")
    return slug


def git(*args):
    result = subprocess.check_output(["git", *args])
    return result.decode("utf-8", errors="replace").rstrip("\n")


def commits(base, tagged):
    """Append side-branch commits at their first merge, preserving earlier numbers."""
    rev = "HEAD"
    if base:
        if not re.fullmatch(r"[0-9a-f]{40,64}", base) or subprocess.call(
                ["git", "merge-base", "--is-ancestor", base, "HEAD"]):
            raise ValueError("接入基线不在当前历史中。请核对完整克隆和分支，勿重写旧标签。")
        # Existing snapshots keep their tag numbers. Skip all other pre-install commits.
        anchors = [sha for sha in tagged if not subprocess.call(
            ["git", "merge-base", "--is-ancestor", sha, base])]
        yield from sorted(anchors, key=lambda s: tuple(map(int, tagged[s][1:].split("."))))
        rev = base + "..HEAD"
    for row in git("log", "--reverse", "--first-parent", "--format=%H %P", rev).splitlines():
        sha, *parents = row.split()
        if len(parents) > 1:
            yield from git("rev-list", "--reverse", "--topo-order",
                           parents[0] + ".." + sha, *(["^" + base] if base else [])).splitlines()
        else:
            yield sha


def changes(sha):
    # -z keeps Unicode, tabs and newlines in filenames intact. Compare merges to parent 1.
    parent = git("show", "-s", "--format=%P", sha).split()
    revs = [parent[0], sha] if parent else [sha]
    raw = git("diff-tree", "-r", "--root", "--no-commit-id", "--no-renames",
              "--name-status", "-z", *revs)
    fields = raw.split("\0")
    return dict(zip(fields[1::2], fields[::2]))


def bump(version, subject, body, files):
    major, minor, patch = version
    if re.match(r"^[\w-]+(?:\([^)]*\))?!:", subject) or re.search(
            r"^BREAKING[ -]CHANGE:", body, re.M):
        return major + 1, 0, 0
    feature = re.match(r"^feat(?:\([^)]*\))?:", subject, re.I)
    new_topic = any(status == "A" and path.startswith(("docs/", "templates/"))
                    for path, status in files.items())
    if feature or new_topic:
        return major, minor + 1, 0
    return major, minor, patch + 1


def versions():
    """Index both annotated and lightweight tags, without moving existing tags."""
    tagged = {}
    names = set()
    refs = git("for-each-ref", "--format=%(refname:strip=2) %(objectname) %(*objectname)",
               "refs/tags/v*")
    for row in refs.splitlines():
        name, *objects = row.split()
        if re.fullmatch(r"v\d+\.\d+\.\d+", name):
            sha = objects[-1]
            if sha in tagged:
                raise ValueError(f"同一提交存在多个三段版本标签 {sha}")
            tagged[sha] = name
            names.add(name)
    return tagged, names


def text(value):
    # Treat commit messages and paths as text in Markdown tables and HTML summaries.
    value = escape(" ".join(value.split()), quote=False)
    return re.sub(r"[\\|`\[\]*_~!@]", lambda m: f"&#{ord(m[0])};", value)


def section_names(sha, path):
    """Find the nearest section for edited lines, including edits below unchanged titles."""
    diff = git("show", "--format=", "--first-parent", "--no-renames",
               "-U0", sha, "--", ":(literal)" + path)
    offsets = set()
    for start, count in re.findall(r"^@@ -[0-9,]+ \+(\d+),?(\d*) @@", diff, re.M):
        start = max(1, int(start))
        offsets.update(range(start, start + max(1, int(count or 1))))
    lines = git("show", f"{sha}:{path}").splitlines()
    headings = {}
    section = ""
    in_code = False
    for i, line in enumerate(lines, 1):
        if line.startswith(("```", "~~~")):
            in_code = not in_code
        if not in_code and re.match(r"^#{1,3} +", line):
            section = line.lstrip("# ")
        if i in offsets and section:
            headings[section] = None
    return "、".join(list(headings)[:3])[:110]


def file_rows(sha, files, notes, project, title):
    rows = []
    for path in dict.fromkeys([*notes, *files]):
        if path not in files:
            continue
        code = files[path]
        action = {"A": "新增", "D": "删除", "T": "类型变更"}.get(code, "更新")
        label, detail = notes.get(path, (path, ""))
        if not detail:
            stats = git("show", "--format=", "--numstat", "--first-parent",
                        "--no-renames", sha, "--", ":(literal)" + path)
            counts = stats.split("\t", 2)
            if len(counts) == 3 and counts[0].isdigit():
                detail = f"增加 {counts[0]} 行，移除 {counts[1]} 行。"
            else:
                detail = "在提交差异中查看文件变动。"
            sections = section_names(sha, path) if code != "D" and path.lower().endswith(".md") else ""
            detail = (sections or title) + "。" + detail
        ref = git("rev-parse", sha + "^1") if code == "D" else sha
        link = f"{project}/blob/{ref}/{quote(path)}"
        rows.append(f"| [{text(label)}]({link}) | {action} | {text(detail)} |")
    if not rows:
        rows.append(f"| [提交记录]({project}/commit/{sha}) | 记录 | 没有文件差异。 |")
    return rows


def generate(project, base=None, manual=None):
    if git("rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("需要完整 Git 历史和版本标签")
    if not base and subprocess.call(["git", "rev-parse", "--verify", "-q", "HEAD"],
                                    stdout=subprocess.DEVNULL):
        return EMPTY, {}
    manual = manual or {}
    tagged, names = versions()
    previous = None
    pending, history = {}, []
    for sha in commits(base, tagged):
        epoch, email, subject, body = git(
            "show", "-s", "--format=%ct%x00%ce%x00%s%x00%b", sha
        ).split("\0", 3)
        files = changes(sha)
        if email == BOT and subject == SYNC and files == {"README.md": "M"}:
            continue

        if sha in tagged:
            name = tagged[sha]
            number = tuple(map(int, name[1:].split(".")))
            if previous is not None and number <= previous:
                raise ValueError(f"版本顺序冲突，保留已有标签 {name}")
        else:
            number = bump(previous or (0, 0, 0), subject, body, files)
            name = "v" + ".".join(map(str, number))
            if name in names:
                raise ValueError(f"标签已由其他提交使用 {name}")
            pending[name] = sha
        previous = number

        entry = manual.get(sha, {})
        notes = {}
        for row in body.splitlines():
            if row.startswith("Change: "):
                parts = [v.strip() for v in row[8:].split("|", 2)]
                if len(parts) == 3 and all(parts):
                    notes[parts[0]] = parts[1:]
        notes.update(entry.get("files", {}))
        title = re.sub(r"^[\w-]+(?:\([^)]*\))?!?:\s*", "", subject) or "提交记录"
        title = entry.get("title", title)
        rows = file_rows(sha, files, notes, project, title)
        title = text(title)
        stamp = datetime.fromtimestamp(int(epoch), ZONE)
        summary = (f"| [**{name}**]({project}/tree/{name}) | "
                   f"[`{sha[:7]}`]({project}/commit/{sha}) | "
                   f"{stamp:%Y-%m-%d} | {stamp:%H:%M:%S} | {title} |")
        details = [f"<summary><strong>{name}</strong>　{title}</summary>", "",
                   "| 文档或文件 | 操作 | 核心内容 |", "| --- | --- | --- |", *rows,
                   "", "</details>", ""]
        history.append((name, summary, details))

    if not history:
        return EMPTY, pending
    history.reverse()
    block = [f"**当前版本 [{history[0][0]}]({project}/tree/{history[0][0]})**", "",
             "| 版本 | 提交 | 提交日期 | 时间（UTC+8） | 变更主题 |",
             "| --- | --- | --- | --- | --- |",
             *(v[1] for v in history), "", "### 各版本变更清单", ""]
    for i, (_, _, details) in enumerate(history):
        block.extend(["<details open>" if i == 0 else "<details>", *details])
    return "\n".join(block), pending


def replace_block(original, block):
    if (original.count(START) != 1 or original.count(END) != 1 or
            original.index(START) > original.index(END)):
        raise ValueError("README 中的版本区标记缺失、重复或顺序错误")
    newline = "\r\n" if "\r\n" in original else "\n"
    return (original.split(START)[0] + START + newline * 2 +
            block.replace("\n", newline) + newline + END + original.split(END)[1])


def update(project, publish=False, *, branch="main", base=None, manual=None):
    if publish and (git("branch", "--show-current") != branch or
                    git("status", "--porcelain", "--untracked-files=no")):
        raise ValueError(f"发布前需在 {branch} 分支，且已跟踪文件无未提交改动")
    readme = Path("README.md")
    if readme.is_symlink() or not readme.is_file():
        raise ValueError("需要仓库根目录下的普通文件 README.md")
    original = readme.read_bytes().decode("utf-8")
    block, pending = generate(project, base, manual)
    updated = replace_block(original, block)
    for name, sha in pending.items():
        print(name, sha)
    if not publish:
        print(block)
        return
    if updated == original and not pending:
        return
    if updated != original:
        readme.write_bytes(updated.encode("utf-8"))
        git("add", "--", "README.md")
        git("-c", "user.name=github-actions[bot]", "-c", "user.email=" + BOT,
            "commit", "-m", SYNC, "--", "README.md")
    # Never overwrite a racing writer or replace an existing tag.
    refs = [f"{sha}:refs/tags/{name}" for name, sha in pending.items()]
    git("push", "--atomic", "origin", "HEAD:refs/heads/" + branch, *refs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="提交版本区并推送到 origin 的指定默认分支")
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    slug = config["repository"]
    project = "https://github.com/" + slug
    if repository_id(project) != slug:
        raise ValueError("请检查 config.json 的 repository")
    if args.publish:
        remote = repository_id(git("remote", "get-url", "--push", "origin"))
        if remote.lower() != slug.lower() or os.getenv("GITHUB_REPOSITORY", slug).lower() != slug.lower():
            raise ValueError("目标仓库与配置不符，请检查 origin 和 config.json")
    update(project, args.publish, branch=config["branch"], base=config["base"],
           manual=json.loads(NOTES.read_text(encoding="utf-8")))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"版本记录更新中止，{exc}") from exc
