# PyInstaller spec - يحوّل المشروع إلى exe قابل للبيع والتوزيع
a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets')],
    hiddenimports=['customtkinter', 'pystray', 'pynput', 'PIL',
                   'cv2', 'mediapipe', 'pyttsx3', 'speech_recognition',
                   'pyautogui', 'mss', 'pycaw', 'comtypes', 'vosk'],
    hookspath=[],
    runtime_hooks=[],
    excludes=['matplotlib', 'numpy.tests'],
    noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [],
          name='KhaledAI',
          console=False,
          icon='assets/icon.ico' if __import__('os').path.exists('assets/icon.ico') else None)
coll = COLLECT(exe, a.binaries, a.datas,
               name='KhaledAIAgent')
