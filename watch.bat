@echo off
if %1=="" GOTO noparam

:main
REM %~dp0 表示“本 bat 文件所在的目录”，末尾自带反斜杠
set "BAT_DIR=%~dp0"

REM 激活 venv（假设虚拟环境文件夹名为 venv，与 bat 同级）
call "%BAT_DIR%venv\Scripts\activate.bat"

REM 运行你的 python 代码
python "%BAT_DIR%\watch_backup_watchdog.py" "%1"

GOTO end

:noparam
echo 请拖拽或输入第一参数
GOTO end

:end
pause