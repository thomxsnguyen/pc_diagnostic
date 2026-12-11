"""Run with QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest testing -ra."""

import os
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest
from desktop_fixture import make_window
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QFileDialog,
    QLabel,
    QLineEdit,
    QTableView,
    QTextEdit,
)

LEFT = Qt.MouseButton.LeftButton
EVIDENCE = Path(__file__).resolve().parent / "remediation" / "screenshots" / "after"


@pytest.fixture
def ui(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("pc_diagnostic.diagnostics.crew.CREWAI_AVAILABLE", False)
    for key in (
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
    rows = [
        SimpleNamespace(
            info={
                "pid": n,
                "name": name,
                "cpu_percent": cpu,
                "memory_info": SimpleNamespace(rss=4000000),
                "status": "running",
            }
        )
        for n, name, cpu in [(7, "QA Renderer", 82), (8, "QA Editor", 9)]
    ]
    monkeypatch.setattr(psutil, "process_iter", lambda *a, **kw: iter(rows))
    w, bridge, timer = make_window()
    qtbot.addWidget(w)
    w.setStyleSheet(w.theme_manager.get_stylesheet())
    w.show()
    qtbot.wait(700)
    yield w
    timer.stop()
    bridge.stop()


def visible(w, cls):
    return [item for item in w.findChildren(cls) if item.isVisible()]


def button(w, name):
    return next(
        b for b in visible(w, QAbstractButton) if name in (b.text(), b.toolTip())
    )


def click(w, name):
    QTest.mouseClick(button(w, name), LEFT)
    QApplication.processEvents()


def labels(w):
    return [label.text() for label in visible(w, QLabel)]


def shot(w, name):
    if os.getenv("PCQA_CAPTURE") == "1":
        assert w.grab().save(str(EVIDENCE / (name + ".png")))


def test_casual(ui):
    assert "Top processes" in labels(ui)
    shot(ui, "casual-overview")
    click(ui, "AI Studio")
    assert button(ui, "Run diagnosis").isEnabled()


def test_gamer(ui):
    click(ui, "Sensors")
    table = visible(ui, QTableView)[0]
    values = [
        str(table.model().index(0, c).data())
        for c in range(table.model().columnCount())
    ]
    assert any("76" in cell for cell in values)
    shot(ui, "gamer-sensors")


def test_unknown_core_count(ui):
    click(ui, "Sensors")
    assert "0 Cores" not in labels(ui)


def test_developer(ui, qtbot):
    click(ui, "Processes")
    table = visible(ui, QTableView)[0]
    qtbot.waitUntil(lambda: table.model().rowCount() == 2)
    header = table.horizontalHeader()
    point = QPoint(header.sectionViewportPosition(2) + 10, header.height() // 2)

    def first():
        return table.model().index(0, 1).data()

    QTest.mouseClick(header.viewport(), LEFT, pos=point)
    a = first()
    QTest.mouseClick(header.viewport(), LEFT, pos=point)
    assert {a, first()} == {"QA Renderer", "QA Editor"}
    search = visible(ui, QLineEdit)[0]
    QTest.mouseClick(search, LEFT)
    QTest.keyClicks(search, "Renderer")
    assert sum(not table.isRowHidden(i) for i in range(2)) == 1
    click(ui, "Overview")
    click(ui, "Processes")
    assert search.text() == "Renderer"
    shot(ui, "developer-filter")
    QTest.keyClick(search, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClick(search, Qt.Key.Key_Backspace)
    assert "2 Processes" in labels(ui)


def completed(w):
    return (
        button(w, "Export report as PDF").isEnabled()
        and button(w, "Run diagnosis").isEnabled()
    )


def test_troubleshooter(ui, qtbot, tmp_path, monkeypatch):
    import socket

    def offline(*args, **kwargs):
        raise OSError("QA offline")

    monkeypatch.setattr(socket.socket, "connect", offline)
    click(ui, "AI Studio")
    click(ui, "Run diagnosis")
    assert not button(ui, "Run diagnosis").isEnabled()
    qtbot.waitUntil(lambda: completed(ui), timeout=30000)
    shot(ui, "offline-report")
    path = tmp_path / "QA-report.pdf"
    seen = []

    def save():
        dlg = QApplication.activeModalWidget()
        if isinstance(dlg, QFileDialog):
            seen.append(True)
            field = dlg.findChild(QLineEdit, "fileNameEdit")
            field.selectAll()
            QTest.keyClicks(field, str(path))
            QTest.keyClick(field, Qt.Key.Key_Return)

    QTimer.singleShot(300, save)
    QTimer.singleShot(
        3000,
        lambda: (
            QApplication.activeModalWidget()
            and QApplication.activeModalWidget().reject()
        ),
    )
    click(ui, "Export report as PDF")
    assert seen and path.read_bytes().startswith(b"%PDF")
    from PySide6.QtPdf import QPdfDocument

    pdf = QPdfDocument(None)
    assert pdf.load(str(path)) == QPdfDocument.Error.None_
    contents = " ".join(pdf.getAllText(i).text() for i in range(pdf.pageCount()))
    assert "QA Renderer" in contents and "91" in contents


def test_unpredictable(ui, qtbot):
    click(ui, "AI Studio")
    click(ui, "Run diagnosis")
    click(ui, "Run diagnosis")
    for _ in range(3):
        for name in ("Sensors", "Overview", "Processes", "AI Studio"):
            click(ui, name)
    qtbot.waitUntil(lambda: completed(ui), timeout=30000)
    click(ui, "Run diagnosis")
    qtbot.waitUntil(lambda: completed(ui), timeout=30000)


def test_smaller_window(ui):
    ui.resize(1000, 700)
    QApplication.processEvents()
    shot(ui, "resize-attempt")
    assert (ui.width(), ui.height()) == (1000, 700)
    click(ui, "AI Studio")
    assert button(ui, "Run diagnosis").isVisible()


@pytest.mark.parametrize(
    "failure",
    [
        RuntimeError("QA provider rejected request"),
        ConnectionResetError("QA connection interrupted"),
        TimeoutError("QA request timed out"),
        RuntimeError("429 Too Many Requests"),
    ],
)
def test_provider_recovery(ui, qtbot, monkeypatch, failure):
    from desktop_fixture import EmptyVault

    from tests.test_diagnostic_credentials import FakeCrew, _install_fake_crewai

    attempted = []

    class FailingProvider(FakeCrew):
        def kickoff(self):
            attempted.append(True)
            return super().kickoff()

    monkeypatch.setattr(EmptyVault, "get_token", lambda self, provider: "qa-token")
    _install_fake_crewai(
        monkeypatch, FailingProvider("OPENAI_API_KEY", "qa-token", failure=failure)
    )
    click(ui, "AI Studio")
    click(ui, "Run diagnosis")
    qtbot.waitUntil(lambda: completed(ui), timeout=30000)
    assert attempted
    report = " ".join(widget.toPlainText() for widget in visible(ui, QTextEdit))
    assert "Local rules" in report and "QA Renderer" in report


def test_missing_memory_bytes(ui, qtbot):
    click(ui, "AI Studio")
    click(ui, "Run diagnosis")
    qtbot.waitUntil(lambda: completed(ui), timeout=30000)
    report = " ".join(widget.toPlainText() for widget in visible(ui, QTextEdit))
    assert "Memory used" in report
    assert "0.0 B" not in report


def test_missing_io(ui):
    assert "Used: Unavailable" in labels(ui)
    assert "Unavailable" in labels(ui)
    assert "Down: —" in labels(ui)


def test_filtered_count(ui, qtbot):
    click(ui, "Processes")
    QTest.keyClicks(visible(ui, QLineEdit)[0], "Renderer")
    qtbot.waitUntil(lambda: "1 Process" in labels(ui))


def test_pdf_invalid_destination(ui, qtbot, tmp_path):
    click(ui, "AI Studio")
    click(ui, "Run diagnosis")
    qtbot.waitUntil(lambda: completed(ui), timeout=30000)
    assert not ui.diagnostics_view.save_pdf(str(tmp_path / "absent" / "report.pdf"))
    assert "could not" in ui.diagnostics_view.status_label.text().lower()


def test_stale_header(ui):
    from pc_diagnostic.models import CacheHealth

    ui.bridge.cache_health_changed.emit(CacheHealth(3, 300, 1.0, 20.0))
    assert any("stale" in label.lower() for label in labels(ui))


def test_provider_recovers_on_next_request(ui, qtbot, monkeypatch):
    from desktop_fixture import EmptyVault

    from tests.test_diagnostic_credentials import FakeCrew, _install_fake_crewai

    calls = []

    class RecoveringCrew(FakeCrew):
        def kickoff(self):
            calls.append(True)
            if len(calls) == 1:
                raise TimeoutError("synthetic provider timeout")
            return '{"first_action": 1}'

    monkeypatch.setattr(EmptyVault, "get_token", lambda self, provider: "qa-token")
    _install_fake_crewai(monkeypatch, RecoveringCrew("OPENAI_API_KEY", "qa-token"))
    click(ui, "AI Studio")
    for expected in ("Local rules", "AI action prioritization"):
        click(ui, "Run diagnosis")
        qtbot.waitUntil(lambda: completed(ui), timeout=30000)
        assert expected in visible(ui, QTextEdit)[0].toPlainText()
    assert len(calls) == 2
