if %1=="" GOTO noparam

:main
venv\Scripts\activate && python watch_backup_watchdog.py "%1"
GOTO end

:noparam
echo 请拖拽或输入第一参数
GOTO end

:end
pause