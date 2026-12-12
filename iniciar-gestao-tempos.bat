@echo off
setlocal EnableExtensions DisableDelayedExpansion

set "VENV_PY=.venv\Scripts\python.exe"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "FAILURE_MESSAGE=Falha nao identificada."
set "PROFILE_MODE=%GESTAO_TEMPOS_PROFILE%"
if /I not "%PROFILE_MODE%"=="TEST" set "PROFILE_MODE=REAL"
set "DB_ENGINE=sqlite"
if /I "%PROFILE_MODE%"=="TEST" (
  set "APP_PORT=8001"
  set "SQLITE_PATH=%~dp0gestao_tempos_teste.sqlite3"
  set "LOG_FILE=%~dp0inicializacao-gestao-tempos-teste.log"
  set "PROFILE_LABEL=BASE DE TESTE COM DADOS GENERICOS"
  set "STARTER_NAME=iniciar-gestao-tempos-teste.bat"
) else (
  set "APP_PORT=8000"
  set "SQLITE_PATH=%~dp0gestao_tempos_real.sqlite3"
  set "LOG_FILE=%~dp0inicializacao-gestao-tempos-real.log"
  set "PROFILE_LABEL=BASE REAL PARA CADASTRO MANUAL"
  set "STARTER_NAME=iniciar-gestao-tempos-real.bat"
)

set "GESTAO_TEMPOS_PROFILE=%PROFILE_MODE%"
set "APP_URL=http://127.0.0.1:%APP_PORT%"

if /I "%~1"=="--browser-worker" goto :browser_worker

cd /d "%~dp0"
if errorlevel 1 goto :directory_error

title Gestao de Tempos - %PROFILE_LABEL%
> "%LOG_FILE%" echo GESTAO DE TEMPOS - LOG DE INICIALIZACAO
>>"%LOG_FILE%" echo Inicio: %date% %time%
>>"%LOG_FILE%" echo Pasta: %CD%

echo ============================================================
echo  GESTAO DE TEMPOS - PREPARACAO E INICIALIZACAO
echo  %PROFILE_LABEL%
echo ============================================================
echo.

if not exist "manage.py" goto :package_incomplete
if not exist "requirements.txt" goto :package_incomplete
if not exist ".env.example" goto :package_incomplete

call :ensure_virtual_environment
if errorlevel 1 goto :failure

call :ensure_dependencies
if errorlevel 1 goto :failure

if exist ".env" goto :environment_ready
copy /Y ".env.example" ".env" >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :environment_copy_failed
call :status "[3/7] Configuracao local criada em .env."
goto :database_setup

:environment_ready
call :status "[3/7] Configuracao local existente preservada."

:database_setup
call :status "[4/7] Validando e atualizando o banco de dados isolado..."
"%VENV_PY%" manage.py backup_before_upgrade >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :backup_failed
"%VENV_PY%" manage.py makemigrations --check --dry-run >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :migration_check_failed
"%VENV_PY%" manage.py migrate --noinput >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :migration_failed

call :status "[5/7] Validando o acesso administrativo..."
"%VENV_PY%" manage.py bootstrap_system >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :bootstrap_failed

if /I "%PROFILE_MODE%"=="TEST" goto :seed_demo_data
call :status "[6/7] Base real preservada sem carga automatica. Use a aba Importacoes."
goto :final_check

:seed_demo_data
call :status "[6/7] Gerando dados genericos isolados (50 materiais e 500 afericoes)..."
"%VENV_PY%" manage.py bootstrap_system --seed-demo --materials 50 --measurements-per-item 10 >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :demo_seed_failed

:final_check
call :status "[7/7] Executando a verificacao final da aplicacao..."
"%VENV_PY%" manage.py check >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :django_check_failed

if /I "%~1"=="--setup-only" goto :setup_complete

for /f "delims=" %%S in ('%VENV_PY% manage.py environment_signature') do set "APP_SIGNATURE=%%S"
if not defined APP_SIGNATURE goto :signature_failed

call :server_ready
if not errorlevel 1 goto :already_running
call :port_available
if errorlevel 1 goto :port_conflict

call :status "O navegador sera aberto automaticamente quando o servidor responder em %APP_URL%."
start "Gestao de Tempos - navegador" /MIN "%ComSpec%" /D /C call "%~f0" --browser-worker
if errorlevel 1 goto :browser_worker_failed

:run_server
echo.
echo Gestao de Tempos disponivel em %APP_URL%
echo Perfil: %PROFILE_LABEL%
echo Login principal: pcicilini
echo A senha anterior foi preservada. Novos acessos: consulte o arquivo acessos-iniciais do ambiente.
echo Para encerrar o servidor, pressione CTRL+C nesta janela.
echo O diagnostico fica salvo em:
echo %LOG_FILE%
echo.
>>"%LOG_FILE%" echo Iniciando servidor em %APP_URL%.
"%VENV_PY%" manage.py runserver 127.0.0.1:%APP_PORT% --noreload >>"%LOG_FILE%" 2>&1
set "SERVER_EXIT_CODE=%ERRORLEVEL%"
if not "%SERVER_EXIT_CODE%"=="0" goto :server_failed
goto :server_stopped

:already_running
call :status "A mesma versao deste ambiente ja esta em execucao. Abrindo o navegador..."
echo REAL usa a porta 8000; TESTE usa a porta 8001. Os dois podem permanecer abertos.
call :open_browser_now
exit /b 0

:browser_worker_failed
call :status "AVISO: o monitor do navegador nao iniciou; aplicando abertura de contingencia."
start "" "%APP_URL%"
goto :run_server

:browser_worker
cd /d "%~dp0"
for /L %%I in (1,1,180) do (
  call :server_ready
  if not errorlevel 1 goto :open_browser_now
  timeout /t 1 /nobreak >nul
)
goto :browser_timeout

:open_browser_now
start "" "%APP_URL%" >nul 2>&1
if not errorlevel 1 goto :browser_opened
rundll32.exe url.dll,FileProtocolHandler "%APP_URL%" >nul 2>&1
if not errorlevel 1 goto :browser_opened
explorer.exe "%APP_URL%" >nul 2>&1
if errorlevel 1 goto :browser_open_failed

:browser_opened
>>"%LOG_FILE%" echo [%date% %time%] Navegador solicitado em %APP_URL%.
exit /b 0

:browser_timeout
>>"%LOG_FILE%" echo [%date% %time%] Tempo esgotado aguardando resposta de %APP_URL%.
exit /b 1

:browser_open_failed
>>"%LOG_FILE%" echo [%date% %time%] O Windows nao aceitou os mecanismos de abertura do navegador.
exit /b 1

:server_ready
"%VENV_PY%" -c "import json,urllib.request; r=json.load(urllib.request.urlopen('%APP_URL%/api/ambiente/',timeout=2)); raise SystemExit(0 if r.get('signature')=='%APP_SIGNATURE%' else 1)" >nul 2>&1
exit /b %ERRORLEVEL%

:port_available
"%VENV_PY%" -c "import socket; s=socket.socket(); s.bind(('127.0.0.1',%APP_PORT%)); s.close()" >nul 2>&1
exit /b %ERRORLEVEL%

:setup_complete
echo.
echo Preparacao concluida com sucesso.
echo Login principal: pcicilini
echo A senha anterior foi preservada. Novos acessos: consulte o arquivo acessos-iniciais do ambiente.
echo Execute %STARTER_NAME% para abrir este ambiente.
echo.
pause
exit /b 0

:server_stopped
echo.
echo O servidor foi encerrado.
echo Log: %LOG_FILE%
echo.
pause
exit /b 0

:ensure_virtual_environment
if exist "%VENV_PY%" goto :validate_virtual_environment
call :status "[1/7] Criando o ambiente virtual..."

where py.exe >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :try_python_command
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :try_python_command
py -3 -m venv ".venv" >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :virtual_environment_creation_failed
goto :validate_virtual_environment

:try_python_command
where python.exe >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :python_not_available
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :python_not_available
python -m venv ".venv" >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :virtual_environment_creation_failed

:validate_virtual_environment
"%VENV_PY%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :virtual_environment_invalid
call :status "[1/7] Ambiente Python 3.12 ou superior validado."
exit /b 0

:ensure_dependencies
call :status "[2/7] Verificando as dependencias..."
"%VENV_PY%" -m pip --version >>"%LOG_FILE%" 2>&1
if not errorlevel 1 goto :check_python_packages
"%VENV_PY%" -m ensurepip --upgrade >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :pip_unavailable

:check_python_packages
"%VENV_PY%" -c "import django, openpyxl, xlrd, psycopg" >>"%LOG_FILE%" 2>&1
if not errorlevel 1 goto :dependencies_ready
echo       Instalando dependencias. Aguarde; isso ocorre apenas no primeiro uso.
"%VENV_PY%" -m pip install -r requirements.txt >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :dependency_install_failed
"%VENV_PY%" -c "import django, openpyxl, xlrd, psycopg" >>"%LOG_FILE%" 2>&1
if errorlevel 1 goto :dependency_validation_failed

:dependencies_ready
call :status "[2/7] Dependencias validadas."
exit /b 0

:directory_error
echo ERRO: nao foi possivel acessar a pasta do sistema.
echo Extraia todo o ZIP para uma pasta local e execute novamente.
echo.
pause
exit /b 1

:package_incomplete
set "FAILURE_MESSAGE=Pacote incompleto ou executado diretamente de dentro do ZIP."
>>"%LOG_FILE%" echo Arquivo obrigatorio ausente na pasta %CD%.
echo ERRO: os arquivos do sistema nao foram encontrados ao lado do BAT.
echo.
echo 1. Feche esta janela.
echo 2. Clique com o botao direito no ZIP e escolha Extrair tudo.
echo 3. Abra a pasta extraida Gestao_de_Tempos.
echo 4. Execute iniciar-gestao-tempos-real.bat ou iniciar-gestao-tempos-teste.bat.
goto :failure

:environment_copy_failed
set "FAILURE_MESSAGE=Nao foi possivel criar o arquivo .env."
goto :failure

:backup_failed
set "FAILURE_MESSAGE=Nao foi possivel preservar o backup anterior a atualizacao."
goto :failure

:signature_failed
set "FAILURE_MESSAGE=Nao foi possivel identificar este ambiente."
goto :failure

:port_conflict
set "FAILURE_MESSAGE=A porta %APP_PORT% esta ocupada por outra versao ou ambiente. Encerre a janela da versao anterior e execute novamente. Nenhuma outra base foi aberta."
goto :failure

:migration_check_failed
set "FAILURE_MESSAGE=As migracoes do banco nao correspondem ao codigo entregue."
goto :failure

:migration_failed
set "FAILURE_MESSAGE=Nao foi possivel criar ou atualizar o banco de dados."
goto :failure

:bootstrap_failed
set "FAILURE_MESSAGE=Nao foi possivel criar ou validar o usuario administrador."
goto :failure

:demo_seed_failed
set "FAILURE_MESSAGE=A geracao da massa de demonstracao falhou."
goto :failure

:django_check_failed
set "FAILURE_MESSAGE=A verificacao interna do Django encontrou um erro."
goto :failure

:python_not_available
set "FAILURE_MESSAGE=Python 3.12 ou superior nao foi encontrado no PATH."
exit /b 1

:virtual_environment_creation_failed
set "FAILURE_MESSAGE=Nao foi possivel criar a pasta .venv."
exit /b 1

:virtual_environment_invalid
set "FAILURE_MESSAGE=A pasta .venv existe, mas nao usa Python 3.12 ou superior. Renomeie ou exclua .venv e execute novamente."
exit /b 1

:pip_unavailable
set "FAILURE_MESSAGE=O instalador pip nao esta disponivel no ambiente Python."
exit /b 1

:dependency_install_failed
set "FAILURE_MESSAGE=Nao foi possivel instalar as dependencias. Verifique a internet, proxy ou antivirus."
exit /b 1

:dependency_validation_failed
set "FAILURE_MESSAGE=As dependencias foram instaladas, mas nao puderam ser carregadas."
exit /b 1

:server_failed
set "FAILURE_MESSAGE=O servidor encerrou com o codigo %SERVER_EXIT_CODE%. A porta %APP_PORT% pode estar ocupada."
goto :failure

:failure
>>"%LOG_FILE%" echo ERRO: %FAILURE_MESSAGE%
echo.
echo ============================================================
echo  NAO FOI POSSIVEL INICIAR A GESTAO DE TEMPOS
echo ============================================================
echo Motivo: %FAILURE_MESSAGE%
echo.
echo Ultimas linhas do diagnostico:
echo ------------------------------------------------------------
call :show_log_tail
echo ------------------------------------------------------------
echo.
echo O log completo foi salvo em:
echo %LOG_FILE%
echo.
echo Esta janela permanecera aberta para que o erro possa ser lido.
pause
exit /b 1

:status
echo %~1
>>"%LOG_FILE%" echo [%date% %time%] %~1
exit /b 0

:show_log_tail
where powershell.exe >nul 2>&1
if errorlevel 1 goto :show_full_log
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Get-Content -LiteralPath $args[0] -Tail 35" "%LOG_FILE%"
exit /b 0

:show_full_log
type "%LOG_FILE%"
exit /b 0
