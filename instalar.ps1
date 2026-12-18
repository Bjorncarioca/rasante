# Rasante para Windows 10 e 11 (64 bits). Instala sem pedir nada antes: um Python e um Electron só dele (portáteis, não mexem no
# sistema), os modelos de voz e os atalhos, cada download conferido pela impressão digital.
#   Pela internet:  irm https://raw.githubusercontent.com/Bjorncarioca/rasante/main/instalar.ps1 | iex
#   Da pasta:       powershell -ExecutionPolicy Bypass -File instalar.ps1 [-remover] [-semInicio]
param([switch]$remover, [switch]$semInicio)
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
$TAR = Join-Path $env:SystemRoot 'System32\tar.exe'; $CURL = Join-Path $env:SystemRoot 'System32\curl.exe'      # os do Windows: um tar do Git no caminho lê «E:» como outro computador
$REPO = 'Bjorncarioca/rasante'
$PYTHON = @('https://github.com/astral-sh/python-build-standalone/releases/download/20261124/cpython-3.13.18+20261124-x86_64-pc-windows-msvc-install_only_stripped.tar.gz', 'a455077dd29dd8637b3ab6d745fc0a210d3504a0dd6bd31195ce1e11a81ec9ae')
$ELECTRON = @('https://github.com/electron/electron/releases/download/v44.11.6/electron-v44.11.6-win32-x64.zip', 'bad2e25648b1365c48a22dab323db22bf5147891ddc0be1ff3ca08234d28d8f9')
$MODELOS = @("https://github.com/$REPO/releases/download/modelos-1/modelos.tar", '2f9b7ffa27ccfbf08d494636f4a0b21ed8669f5bbf104716255eaa36e2a281b0')

function Save-Conferido($url, $destino, $soma) {
  # baixa e confere a impressão digital: chegou diferente, apaga e não instala. `RASANTE_DE` troca o endereço por uma pasta (provas)
  if ($env:RASANTE_DE -and $url -match '^https://') { $url = Join-Path $env:RASANTE_DE (Split-Path -Leaf ($url -replace '\?.*$', '')) }
  if ($url -notmatch '^https://') { Copy-Item $url $destino -Force }
  else { & $CURL -fL --retry 5 --retry-delay 3 --progress-bar -o $destino $url; if ($LASTEXITCODE -ne 0) { throw "não consegui baixar $(Split-Path -Leaf $url): a internet caiu? Rode o comando de novo." } }      # nada de «-#»: no PowerShell o # vira comentário e leva o resto da linha
  if ($soma -and (Get-FileHash $destino -Algorithm SHA256).Hash -ne $soma.ToUpper()) { Remove-Item $destino; throw "o arquivo $(Split-Path -Leaf $destino) chegou diferente do original, e eu não instalei. Rode o comando de novo." }
}

# veio pelo «irm | iex»: ainda não há pasta. Baixa o código para %LOCALAPPDATA%\Rasante e roda o instalador de lá
if (-not $PSCommandPath -or (Split-Path -Leaf $PSCommandPath) -ne 'instalar.ps1') {
  if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { Write-Host 'Por enquanto o Rasante é só para Windows de 64 bits com processador Intel ou AMD.' -ForegroundColor Red; return }
  $dest = Join-Path $env:LOCALAPPDATA 'Rasante'; $t = Join-Path $env:TEMP ('rasante-' + [guid]::NewGuid().ToString('N')); New-Item -ItemType Directory $t | Out-Null
  Write-Host 'Baixando o Rasante...' -ForegroundColor Magenta
  $zip = Join-Path $t 'rasante.zip'; Save-Conferido $(if ($env:RASANTE_ZIP) { $env:RASANTE_ZIP } else { "https://codeload.github.com/$REPO/zip/refs/heads/main" }) $zip $null
  Expand-Archive $zip $t; $src = (Get-ChildItem $t -Directory | Select-Object -First 1).FullName
  New-Item -ItemType Directory -Force $dest | Out-Null; Copy-Item (Join-Path $src '*') $dest -Recurse -Force      # o que já veio antes (Python, Electron, modelos) fica
  Remove-Item $t -Recurse -Force
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $dest 'instalar.ps1'); return
}

$raiz = Split-Path -Parent $PSCommandPath
$exe = Join-Path $raiz 'interface\camada\node_modules\electron\dist\electron.exe'; $casca = Join-Path $raiz 'interface\camada'
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Rasante.lnk'; $inicio = Join-Path ([Environment]::GetFolderPath('Startup')) 'Rasante.lnk'; $area = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Rasante.lnk'
if ($remover) { foreach ($a in $menu, $inicio, $area) { if (Test-Path $a) { Remove-Item $a } }; Remove-Item 'HKCU:\Software\Classes\rasante' -Recurse -ErrorAction SilentlyContinue; 'removido'; exit }
# o tamanho exato de cada modelo: cópia pela metade abre e dá erro no meio da fala
$lista = @(@('parakeet\vocab.txt', 93939), @('parakeet\decoder_joint-model.int8.onnx', 18202004), @('parakeet\encoder-model.int8.onnx', 652183999), @('silero\silero.onnx', 1289603), @('pessoa\pessoa.onnx', 28281165))
function Test-Modelos { foreach ($m in $lista) { $f = Join-Path $raiz ('modelos\' + $m[0]); if (-not (Test-Path $f) -or (Get-Item $f).Length -ne $m[1]) { return $false } }; return $true }
try {
  # 1. o Python só dele, com as versões travadas (requisitos.txt)
  $py = Join-Path $raiz '.venv\Scripts\python.exe'
  if (-not (Test-Path $py)) {
    $base = Join-Path $raiz 'python\python.exe'
    if (-not (Test-Path $base)) { Write-Host '1 de 4 - Python (uns 22 MB)' -ForegroundColor Magenta; $f = Join-Path $env:TEMP 'rasante-python.tar.gz'; Save-Conferido $PYTHON[0] $f $PYTHON[1]; & $TAR -xzf $f -C $raiz; if ($LASTEXITCODE -ne 0) { throw 'o Python não abriu. Rode o comando de novo.' }; Remove-Item $f }
    Write-Host '   as bibliotecas (uma vez, uns minutos)...'; & $base -m venv (Join-Path $raiz '.venv'); & $py -m pip install -q --disable-pip-version-check --require-hashes -r (Join-Path $raiz 'requisitos.txt')
    if ($LASTEXITCODE) { Remove-Item (Join-Path $raiz '.venv') -Recurse -Force; throw 'as bibliotecas do Python não instalaram. Rode o comando de novo.' }
  }
  # 2. o Electron (a janela transparente da ave)
  if (-not (Test-Path $exe)) { Write-Host '2 de 4 - Electron (uns 160 MB)' -ForegroundColor Magenta; $f = Join-Path $env:TEMP 'rasante-electron.zip'; Save-Conferido $ELECTRON[0] $f $ELECTRON[1]; $d = Split-Path -Parent $exe; New-Item -ItemType Directory -Force $d | Out-Null; Expand-Archive $f $d -Force; Remove-Item $f }
  # 3. os modelos de voz, que rodam neste computador
  if (-not (Test-Modelos)) { Write-Host '3 de 4 - Modelos de voz (uns 700 MB)' -ForegroundColor Magenta; $f = Join-Path $env:TEMP 'rasante-modelos.tar'; Save-Conferido $MODELOS[0] $f $MODELOS[1]; $m = Join-Path $raiz 'modelos'; New-Item -ItemType Directory -Force $m | Out-Null; & $TAR -xf $f -C $m; if ($LASTEXITCODE -ne 0) { throw 'os modelos de voz não abriram. Rode o comando de novo.' }; Remove-Item $f; if (-not (Test-Modelos)) { throw 'os modelos de voz não abriram inteiros. Rode o comando de novo.' } }
  & $py -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ('numpy', 'PIL', 'onnxruntime', 'onnx_asr', 'clr')) else 1)"; if ($LASTEXITCODE) { Remove-Item (Join-Path $raiz '.venv') -Recurse -Force; throw 'faltou uma biblioteca do Python. Rode o comando de novo.' }
  # 4. o programa com o nome e a ave dele: sem isto o Windows mostra «Electron». Não deu (arquivo preso)? Segue com o Electron, que funciona igual
  Write-Host '4 de 4 - Atalhos' -ForegroundColor Magenta
  $nosso = & $py -X utf8 (Join-Path $raiz 'interface\batizar.py') | Select-Object -Last 1; if ($LASTEXITCODE -eq 0 -and $nosso -and (Test-Path $nosso)) { $exe = $nosso } else { 'aviso: ficou com o nome «Electron» na barra de tarefas; feche o Rasante e rode de novo' }
  $s = New-Object -ComObject WScript.Shell
  foreach ($x in @(@($menu, '--abrir'), @($area, '--abrir'), @($inicio, ''))) {
    if ($x[0] -eq $inicio -and $semInicio -or $env:RASANTE_SEM_ATALHOS -eq '1') { continue }      # RASANTE_SEM_ATALHOS: provas
    $l = $s.CreateShortcut($x[0]); $l.TargetPath = $exe; $l.Arguments = ('"' + $casca + '" ' + $x[1]).Trim(); $l.WorkingDirectory = $casca; $l.IconLocation = (Join-Path $raiz 'marca\oficial\rasante.ico'); $l.Description = 'Você fala, ele vê a tela e faz.'; $l.Save()
  }
} catch { Write-Host ('Não instalei: ' + $_.Exception.Message) -ForegroundColor Red; exit 1 }
$ia = @('claude', 'codex', 'ollama') | Where-Object { Get-Command $_ -ErrorAction SilentlyContinue }
Write-Host ''; Write-Host 'Pronto. O Rasante está no menu Iniciar e na Área de Trabalho; abra com Ctrl+Shift+Espaço.' -ForegroundColor Green
if ($ia) { Write-Host ('IA encontrada neste computador: ' + ($ia -join ', ') + '. Troque quando quiser no painel, em Inteligência.') }
else { Write-Host 'Falta uma IA: entre no Claude Code ou no Codex com a sua conta, instale o Ollama, ou ponha uma chave (OpenRouter, OpenAI, Gemini) no painel, em Inteligência.' -ForegroundColor Yellow }
if ($env:RASANTE_SEM_ABRIR -ne '1') { Start-Process $exe -ArgumentList ('"' + $casca + '" --abrir') }
'instalado: ' + $menu
