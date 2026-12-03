from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules  # type: ignore[import-untyped]

from package_mac import app_plist
from package_win import render_inno_script

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_mac_plist_launches_gui_binary_and_declares_icon() -> None:
    plist = app_plist()

    assert plist["CFBundleExecutable"] == "pc_diagnostic"
    assert plist["CFBundleIconFile"] == "AppIcon"
    assert plist["CFBundlePackageType"] == "APPL"


def test_inno_script_installs_executable_and_shortcuts(tmp_path: Path) -> None:
    script = render_inno_script(
        tmp_path / "pc_diagnostic.exe", tmp_path / "installer"
    )

    assert "[Setup]" in script
    assert "[Files]" in script
    assert "[Icons]" in script
    assert "PC-Diagnostic-Setup" in script
    assert "pc_diagnostic.exe" in script


def test_pyinstaller_collects_native_keyring_backends() -> None:
    keyring_modules = set(collect_submodules("keyring.backends"))

    assert "keyring.backends.macOS" in keyring_modules
    assert "keyring.backends.macOS.api" in keyring_modules
    assert "keyring.backends.Windows" in keyring_modules

    spec = (PROJECT_ROOT / "pc_diagnostic.spec").read_text(encoding="utf-8")
    assert "collect_submodules('keyring.backends')" in spec
    assert "copy_metadata('keyring')" in spec
    assert "*keyring_hiddenimports" in spec
    assert "keyring_datas" in spec


def test_macos_build_uses_a_single_identity_onedir_payload() -> None:
    spec = (PROJECT_ROOT / "pc_diagnostic.spec").read_text(encoding="utf-8")

    assert "exclude_binaries=is_macos" in spec
    assert "if is_macos:" in spec
    assert "coll = COLLECT(" in spec
    assert "app = BUNDLE(" in spec


def test_development_environment_file_remains_ignored() -> None:
    ignored_entries = (PROJECT_ROOT / ".gitignore").read_text(
        encoding="utf-8"
    ).splitlines()

    assert ".env" in ignored_entries


def test_dmg_staging_preserves_signed_framework_links(tmp_path, monkeypatch):
    import os
    import subprocess

    import pytest

    from package_mac import create_dmg

    if os.name == "nt":
        pytest.skip("macOS framework staging requires POSIX symlinks")

    dist = tmp_path / "dist"
    app = dist / "PC Diagnostic.app"
    framework = app / "Contents" / "Frameworks" / "Example.framework"
    version = framework / "Versions" / "A"
    version.mkdir(parents=True)
    (version.parent / "Current").symlink_to("A", target_is_directory=True)
    calls = []
    monkeypatch.setattr("package_mac.shutil.which", lambda _: "create-dmg")

    def check_stage(args, *, check):
        calls.append(args[0])
        if args[0] == "codesign":
            staged_app = Path(args[-1])
            staged_framework = staged_app / framework.relative_to(app)
            assert (staged_framework / "Versions/Current").is_symlink()
        assert check
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr("package_mac.subprocess.run", check_stage)
    create_dmg(tmp_path, app)
    assert calls == ["codesign", "create-dmg"]


def test_packaged_crewai_data_includes_model_catalog() -> None:
    from PyInstaller.utils.hooks import collect_data_files

    spec = (PROJECT_ROOT / "pc_diagnostic.spec").read_text(encoding="utf-8")
    assert "'**/*.json'" in spec
    files = collect_data_files("crewai", includes=["**/*.json"])
    assert any(
        Path(source).name == "model_prices_and_context_window.json"
        for source, _destination in files
    )
