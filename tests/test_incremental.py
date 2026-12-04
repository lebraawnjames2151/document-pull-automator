"""Repeat pulls into the same folder download only documents not pulled before."""

import csv
from datetime import date

import pytest

from docpull.edgar import Company
from docpull.pipeline import NOT_IN_FOLDER, FolderError, Plan, Task, company_root, execute, new_tasks

CIK = 1690820
BASE = f"https://www.sec.gov/Archives/edgar/data/{CIK}/"


class FakeRenderer:
    def __init__(self):
        self.saved = []

    def target_path(self, url, stem):
        return stem.with_name(stem.name + ".pdf")

    def save(self, url, stem, client=None):
        path = self.target_path(url, stem)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(url)
        self.saved.append(url)
        return path


def make_plan(*names):
    plan = Plan(Company(CIK, "Carvana Co.", "CVNA"))
    for name in names:
        plan.add(Task("10-Q", BASE + name.replace(" ", "_") + ".htm", name, "10-Q", date(2026, 1, 1)))
    return plan


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def pull(root, *names):
    renderer = FakeRenderer()
    plan = make_plan(*names)
    execute(plan, renderer, root=root, log=lambda _: None)
    return plan, renderer.saved


def test_second_pull_downloads_only_new(tmp_path):
    _, saved = pull(tmp_path, "Q1", "Q2")
    assert len(saved) == 2
    plan, saved = pull(tmp_path, "Q1", "Q2", "Q3")
    assert saved == [BASE + "Q3.htm"]
    assert [t.path.name for t in new_tasks(plan)] == ["Q3.pdf"]
    assert [r["file"] for r in rows(tmp_path / "new_documents.csv")] == ["10-Q/Q3.pdf"]
    first = {r["file"]: r["first_pulled"] for r in rows(tmp_path / "index.csv")}
    assert set(first.values()) == {date.today().isoformat()}


def test_moved_or_renamed_file_is_not_downloaded_again(tmp_path):
    pull(tmp_path, "Q1", "Q2")
    (tmp_path / "Archive").mkdir()
    (tmp_path / "10-Q" / "Q1.pdf").rename(tmp_path / "Archive" / "Q1.pdf")
    (tmp_path / "10-Q" / "Q2.pdf").rename(tmp_path / "10-Q" / "Q2 renamed.pdf")
    plan, saved = pull(tmp_path, "Q1", "Q2")
    # Moved file is found by name. Renamed file is not found, but is still not downloaded again.
    assert saved == []
    status = {r["source_url"]: (r["file"], r["status"]) for r in rows(tmp_path / "index.csv")}
    assert status[BASE + "Q1.htm"] == ("Archive/Q1.pdf", "already downloaded")
    assert status[BASE + "Q2.htm"] == ("10-Q/Q2.pdf", NOT_IN_FOLDER)


def test_documents_outside_window_stay_in_index(tmp_path):
    pull(tmp_path, "Q1", "Q2")
    pull(tmp_path, "Q2", "Q3")
    files = [r["file"] for r in rows(tmp_path / "index.csv")]
    assert sorted(files) == ["10-Q/Q1.pdf", "10-Q/Q2.pdf", "10-Q/Q3.pdf"]


def test_new_document_with_same_name_as_old_one_is_not_skipped(tmp_path):
    pull(tmp_path, "Q1")
    renderer = FakeRenderer()
    plan = make_plan()
    plan.add(Task("10-Q", BASE + "other.htm", "Q1", "10-Q"))
    execute(plan, renderer, root=tmp_path, log=lambda _: None)
    assert renderer.saved == [BASE + "other.htm"]
    assert plan.tasks[0].path.name == "Q1 (2).pdf"


def test_failed_download_is_retried(tmp_path):
    class Failing(FakeRenderer):
        def save(self, url, stem, client=None):
            raise RuntimeError("timeout")

    plan = make_plan("Q1")
    execute(plan, Failing(), root=tmp_path, log=lambda _: None)
    assert plan.tasks[0].status.startswith("failed")
    _, saved = pull(tmp_path, "Q1")
    assert saved == [BASE + "Q1.htm"]


def test_index_from_before_first_pulled_column(tmp_path):
    (tmp_path / "10-Q").mkdir()
    (tmp_path / "10-Q" / "Q1.pdf").write_text("x")
    with open(tmp_path / "index.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "file", "source", "form", "filing_date", "period", "description",
                    "source_url", "status"])
        w.writerow(["10-Q", "10-Q/Q1.pdf", "EDGAR", "10-Q", "", "", "", BASE + "Q1.htm", "ok"])
    plan, saved = pull(tmp_path, "Q1")
    assert saved == []
    assert plan.tasks[0].first_pulled


def test_company_root(tmp_path):
    company = Company(CIK, "Carvana Co.", "CVNA")
    assert company_root(tmp_path, company) == tmp_path / "CVNA - Carvana Co"
    pull(tmp_path / "CVNA - Carvana Co", "Q1")
    assert company_root(tmp_path, company) == tmp_path / "CVNA - Carvana Co"
    # An unzipped earlier pull, picked directly
    assert company_root(tmp_path / "CVNA - Carvana Co", company) == tmp_path / "CVNA - Carvana Co"
    with pytest.raises(FolderError):
        company_root(tmp_path / "CVNA - Carvana Co", Company(320193, "Apple Inc.", "AAPL"))
