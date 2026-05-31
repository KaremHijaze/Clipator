@echo off
cd /d "%~dp0"
echo Installing required packages...
pip install deep-translator pyperclip pillow pystray pyinstaller --quiet
echo Building Clipator.exe...
python -m PyInstaller --noconfirm --onefile --windowed --icon=clipator.ico --name=Clipator --add-data "clipator.ico;." clipboard_translator.pyw
echo.
echo Done! Your Clipator.exe is in the "dist" folder.
pause
