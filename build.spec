# PyInstaller spec for 梦幻西游自动按键工具
# Build: pyinstaller build.spec

a = Analysis(
    ['src/main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets/icon.png', 'assets'),
        ('config.json', '.'),
    ],
    hiddenimports=[
        'pystray._win32',
        'pystray._util',
        'PIL._imagingft',
        'win32gui',
        'win32api',
        'pynput.keyboard._win32',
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
    name='mhxy-auto-key',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_tracked=False,
    argv_emulation=False,
    target_arch=None,
    icon='assets/icon.png',
)
