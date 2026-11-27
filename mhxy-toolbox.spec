# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 打包配置：单文件 exe，资源（assets/data）内嵌
# 用法: pyinstaller --clean --noconfirm mhxy-toolbox.spec

import sys

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets', 'assets'),
        ('data', 'data'),
    ],
    hiddenimports=[
        'keyboard',
        'app.modules.ledger.page',
        'app.modules.ledger.models',
        'app.modules.ledger.store',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MHXY-Toolbox',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets\\icon.ico',
)
