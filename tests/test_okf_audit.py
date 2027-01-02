import subprocess

import pytest

from sekr.okf_audit import audit_git, audit_markdown


def test_duplicate_type_is_not_silently_accepted():
    result = audit_markdown("---\ntype: ADR\ntype: Policy\n---\n# Test\n")
    assert "duplicate_key" in result["issues"]


def test_minimal_type_and_nonstandard_status_are_separately_reported():
    result = audit_markdown("---\ntype: Custom Thing\nstatus: READY_FOR_DEV\n---\n")
    assert "missing_type" not in result["issues"]
    assert "unknown_status" in result["issues"]


def test_frontmatter_and_type_are_required():
    assert "missing_frontmatter" in audit_markdown("# No metadata")["issues"]
    assert "missing_type" in audit_markdown("---\ntitle: Example\n---\n")["issues"]


def test_git_audit_uses_committed_content_and_excludes_reserved(tmp_path):
    def git(*args):
        return subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True, text=True).stdout.strip()

    git("init")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.invalid")
    kb = tmp_path / "kb"
    kb.mkdir()
    (kb / "a.md").write_text("---\ntype: ADR\n---\n", encoding="utf-8")
    (kb / "index.md").write_text("# Index", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "snapshot")
    sha = git("rev-parse", "HEAD")
    (kb / "a.md").write_text("uncommitted change", encoding="utf-8")
    report = audit_git(tmp_path, "HEAD", "kb")
    assert report["commit"] == sha
    assert report["concept_count"] == 1
    assert report["reserved"] == ["kb/index.md"]
    assert report["documents"][0]["issues"] == []
    with pytest.raises(ValueError):
        audit_git(tmp_path, "HEAD", "../outside")


def test_nested_duplicate_and_invalid_yaml_are_reported():
    assert "duplicate_key" in audit_markdown("---\ntype: ADR\nnested:\n  a: 1\n  a: 2\n---\n")["issues"]
    assert "invalid_yaml" in audit_markdown("---\ntype: [\n---\n")["issues"]
