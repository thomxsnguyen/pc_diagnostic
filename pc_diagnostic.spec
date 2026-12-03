# -*- mode: python ; coding: utf-8 -*-

import os
import platform

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_submodules,
    copy_metadata,
)

block_cipher = None
is_macos = platform.system() == 'Darwin'

pyqtgraph_datas = collect_data_files(
    'pyqtgraph', includes=['colors/maps/*.csv', 'icons/**']
)
crewai_datas = collect_data_files(
    'crewai',
    includes=['**/*.json', 'utilities/__init__.py'],
    include_py_files=True,
)
keyring_hiddenimports = collect_submodules('keyring.backends')
keyring_datas = copy_metadata('keyring')
smc_helper = 'src/pc_diagnostic/providers/smc_helper'
native_binaries = (
    [(smc_helper, 'pc_diagnostic/providers')] if os.path.exists(smc_helper) else []
)

a = Analysis(
    ['src/pc_diagnostic/main.py'],
    pathex=[],
    binaries=native_binaries,
    datas=pyqtgraph_datas + crewai_datas + keyring_datas,
    hiddenimports=[
        'psutil',
        'rich',
        'crewai',
        'keyring',
        *keyring_hiddenimports,
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'PySide6.QtSvg',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [] if is_macos else a.binaries,
    [] if is_macos else a.zipfiles,
    [] if is_macos else a.datas,
    [],
    name='pc_diagnostic',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=os.environ.get("CODESIGN_IDENTITY") if is_macos else None,
    entitlements_file=None,
    exclude_binaries=is_macos,
)

# A one-file executable uses a bootloader parent and an application child. When
# that executable is placed inside a macOS .app, Launch Services can represent
# both processes in the Dock. Keep Windows standalone, but use a one-directory
# payload for the macOS bundle so it has a single application identity.
if is_macos:
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name='pc_diagnostic',
    )
    app = BUNDLE(
        coll,
        name='PC Diagnostic.app',
        icon=None,
        bundle_identifier='com.diagnostic.pc-diagnostic',
    )
