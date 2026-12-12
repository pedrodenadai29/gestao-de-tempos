@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "GESTAO_TEMPOS_PROFILE=TEST"
call "%~dp0iniciar-gestao-tempos.bat" %*
set "STARTUP_EXIT_CODE=%ERRORLEVEL%"
endlocal & exit /b %STARTUP_EXIT_CODE%
