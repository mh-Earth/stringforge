# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for STRINGFORGE (Windows).

Build with:
    pyinstaller STRINGFORGE.spec

Run this from the project root (the folder containing main.py and this file) with
your venv active and PyInstaller installed (`pip install pyinstaller`).

Output lands in dist/STRINGFORGE/STRINGFORGE.exe (a folder build — starts instantly,
since nothing needs to be re-extracted on launch).

To build a single-file .exe instead (slower to start, since it unpacks to a temp
folder on every run), see the ONEFILE block commented out at the bottom.
"""

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    # Bundles the data these modules load at runtime via core/paths.py's APP_DIR
    # (patterns/builtin, plugins/examples, plugins/installed, and assets/icon for the
    # runtime window icon main.py/ui/main_window.py set). Without these, the packaged
    # .exe starts but has no built-in patterns, no example plugin, and no window icon.
    datas=[
        ('patterns/builtin', 'patterns/builtin'),
        ('plugins/examples', 'plugins/examples'),
        ('plugins/installed', 'plugins/installed'),
        ('assets', 'assets'),
    ],
    # core/registry.py imports every built-in generator module via literal `import
    # core.xxx` statements specifically so PyInstaller's static analysis can see and
    # bundle them automatically (an f-string-based importlib.import_module() loop is
    # invisible to that analysis and was the cause of a prior "ModuleNotFoundError:
    # No module named 'core.string_generator'" packaging bug). Listed again here as a
    # second, independent safety net — if this list and core/registry.py's imports
    # were ever to drift, hiddenimports still forces PyInstaller to bundle these.
    hiddenimports=[
        'core.string_generator',
        'core.number_generator',
        'core.date_generator',
        'core.phone_generator',
        'core.alphanumeric_generator',
        'core.password_generator',
        'core.combination_engine',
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
    [],
    exclude_binaries=True,
    name='STRINGFORGE',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # --windowed: no console window behind the GUI.
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon/icon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='STRINGFORGE',
)

# ---------------------------------------------------------------------------------
# ONEFILE alternative: a single STRINGFORGE.exe instead of a dist/STRINGFORGE folder.
# To use it, delete the `coll = COLLECT(...)` block above and replace the `exe = EXE(...)`
# block with the one below (note exclude_binaries=False and the extra arguments).
#
# exe = EXE(
#     pyz,
#     a.scripts,
#     a.binaries,
#     a.zipfiles,
#     a.datas,
#     [],
#     name='STRINGFORGE',
#     debug=False,
#     bootloader_ignore_signals=False,
#     strip=False,
#     upx=True,
#     upx_exclude=[],
#     runtime_tmpdir=None,
#     console=False,
#     disable_windowed_traceback=False,
#     argv_emulation=False,
#     target_arch=None,
#     codesign_identity=None,
#     entitlements_file=None,
#     icon='assets/icon/icon.ico',
# )
# ---------------------------------------------------------------------------------
