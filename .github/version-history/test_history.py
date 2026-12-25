"""Exercise versioning in isolated repositories, never the working repository."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import history

git = history.git
URL = "https://example.org/example/repo"


class VersionHistoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        git("init", "-q", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.org")
        git("config", "commit.gpgSign", "false")
        git("config", "tag.gpgSign", "false")
        self.readme = Path("README.md")
        self.readme.write_text(f"top\n{history.START}\n{history.END}\nbottom\n", encoding="utf-8")
        git("add", "README.md")
        git("commit", "-qm", "Initial commit", "--date=2001-01-01T12:13:14Z")

    def test_rules(self):
        for subject, body, files, expected in [
            ("feat!: 迁移接口", "", {}, (2, 0, 0)),
            ("fix: 变更", "BREAKING CHANGE: ...", {}, (2, 0, 0)),
            ("feat(ui): 入口", "", {}, (1, 3, 0)),
            ("新专题", "", {"docs/a.md": "A"}, (1, 3, 0)),
            ("docs: 修改", "", {"docs/a.md": "M"}, (1, 2, 4)),
        ]:
            self.assertEqual(history.bump((1, 2, 3), subject, body, files), expected)

    def test_multi_commit_publication_and_bot_exclusion(self):
        git("init", "--bare", "-q", "remote.git")
        git("remote", "add", "origin", str(Path("remote.git").resolve()))
        git("tag", "-a", "v0.1.0", "-m", "old")
        git("commit", "--allow-empty", "-qm", "fix: 边界")
        git("commit", "--allow-empty", "-qm", "feat: 新功能")
        head = git("rev-parse", "HEAD")
        history.update(URL, publish=True)
        git("fetch", "--tags", "origin")
        self.assertEqual(git("rev-parse", "v0.2.0"), head)
        self.assertEqual(git("rev-parse", "v0.1.1"), git("rev-parse", head + "^"))
        bot = git("rev-parse", "HEAD")
        history.update(URL, publish=True)
        self.assertEqual(git("rev-parse", "HEAD"), bot)
        rendered = self.readme.read_text(encoding="utf-8")
        self.assertEqual(rendered.count("<summary>"), 3)
        self.assertEqual(rendered.count("<details open>"), 1)
        self.assertTrue(rendered.startswith("top\n") and rendered.endswith("bottom\n"))
        self.assertNotIn(history.SYNC, rendered)

    def test_merge_and_deleted_file(self):
        git("switch", "-qc", "topic")
        Path("docs").mkdir()
        file = Path("docs/A B.md")
        file.write_text("# 标题\n## 决策\n文字\n", encoding="utf-8")
        git("add", str(file))
        git("commit", "-qm", "增加说明")
        topic = git("rev-parse", "HEAD")
        git("switch", "-q", "main")
        git("commit", "--allow-empty", "-qm", "另一修改")
        git("merge", "-q", "--no-ff", "topic", "-m", "合并")
        before = git("rev-parse", "HEAD")
        git("rm", "-q", str(file))
        git("commit", "-qm", "移除")
        block, tags = history.generate(URL)
        self.assertEqual(len(tags), 5)
        self.assertEqual(tags["v0.1.0"], topic)
        self.assertIn(f"/blob/{before}/docs/A%20B.md", block)
        self.assertIn("标题、决策", block)

    def test_time_notes_and_escaping(self):
        Path("a.txt").write_text("hello", encoding="utf-8")
        git("add", "a.txt")
        # Restoring os.environ can drop empty Git config values on Windows.
        subprocess.run(
            ["git", "commit", "-qm", "feat: <details> | A", "-m", "Change: a.txt | 示例 | 内容与依据"],
            env={**os.environ, "GIT_COMMITTER_DATE": "2025-01-01T17:02:03Z"},
            check=True,
        )
        block, _ = history.generate(URL)
        self.assertIn("2025-01-02 | 01:02:03", block)
        self.assertIn("&lt;details&gt; &#124; A", block)
        self.assertIn("[示例]", block)
        self.assertIn("内容与依据", block)

    def test_missing_marker_stops_publication(self):
        self.readme.write_text("user content", encoding="utf-8")
        with self.assertRaises(ValueError):
            history.update(URL)
        self.assertEqual(self.readme.read_text(encoding="utf-8"), "user content")

    def test_existing_tags_and_new_commits_on_trunk(self):
        git("branch", "-m", "trunk")
        git("tag", "-a", "v2.4.1", "-m", "release")
        git("commit", "--allow-empty", "-qm", "old unversioned change")
        base = git("rev-parse", "HEAD")
        git("commit", "--allow-empty", "-qm", "fix: 修订")
        source = git("rev-parse", "HEAD")
        block, pending = history.generate(URL, base)
        self.assertEqual(pending, {"v2.4.2": source})
        self.assertIn("v2.4.1", block)
        self.assertNotIn("old unversioned change", block)
        git("init", "--bare", "-q", "trunk.git")
        git("remote", "add", "origin", str(Path("trunk.git").resolve()))
        with self.assertRaises(ValueError):
            history.update(URL, True, branch="main", base=base)
        history.update(URL, True, branch="trunk", base=base)
        self.assertEqual(git("ls-remote", "origin", "refs/tags/v2.4.2").split()[0], source)
        self.assertEqual(git("ls-remote", "origin", "refs/heads/trunk").split()[0],
                         git("rev-parse", "HEAD"))

    def test_tag_already_used_elsewhere(self):
        git("switch", "-qc", "experiment")
        git("commit", "--allow-empty", "-qm", "试验")
        git("tag", "v0.0.1")
        git("switch", "-q", "main")
        before = self.readme.read_bytes()
        with self.assertRaisesRegex(ValueError, "标签已由其他提交使用"):
            history.update(URL)
        self.assertEqual(self.readme.read_bytes(), before)

    def test_remote_formats(self):
        for value in ("git@github.com:org/My.Repo.git", "ssh://git@github.com/org/My.Repo.git",
                      "https://github.com/org/My.Repo", "https://example@github.com/org/My.Repo.git/"):
            self.assertEqual(history.repository_id(value), "org/My.Repo")
        for value in ("https://github.com.example.org/org/repo", "https://github.com/a/b/c"):
            with self.assertRaises(ValueError):
                history.repository_id(value)

    def test_notes_override_and_no_unrelated_files(self):
        unpack = {"title": "首版", "files": {"README.md": ["使用说明", "记录首次安装"],
                                         "other.txt": ["无关", "无关"]}}
        block, _ = history.generate(URL, manual={git("rev-parse", "HEAD"): unpack})
        self.assertIn("首版", block)
        self.assertIn("记录首次安装", block)
        self.assertNotIn("无关", block)
