@echo off
chcp 65001 >nul
echo ========================================
echo   小白英语学习软件 - 编译打包
echo ========================================
echo.

echo [1/2] 正在编译...
python -m PyInstaller ^
  --name "小白英语学习软件" ^
  --windowed ^
  --onedir ^
  --add-data "data;data" ^
  --collect-data ttkbootstrap ^
  --hidden-import ttkbootstrap.widgets.scrolled ^
  --hidden-import pyttsx3.drivers.sapi5 ^
  --exclude-module matplotlib ^
  --noconfirm ^
  main.py

if errorlevel 1 (
    echo.
    echo [错误] 编译失败！请检查错误信息。
    pause
    exit /b 1
)

echo.
echo [2/2] 编译完成！
echo 输出目录: dist\小白英语学习软件\
echo 可执行文件: dist\小白英语学习软件\小白英语学习软件.exe
echo.
pause
