# Rasante for Windows 10 and 11 (64-bit). Installs without asking you to install anything first: its own portable Python and
# Electron (nothing system-wide), the voice models and the shortcuts. Every download is checked against its SHA-256.
#   From the internet:  irm https://raw.githubusercontent.com/Bjorncarioca/rasante/main/instalar.ps1 | iex
#   From the folder:    powershell -ExecutionPolicy Bypass -File instalar.ps1 [-remover] [-semInicio]
# ASCII only, no BOM: through "irm | iex" a BOM becomes a character before the first "#", and Windows PowerShell 5.1 reads a
# UTF-8 file without BOM as ANSI. Plain ASCII works both ways.
param([switch]$remover, [switch]$semInicio)
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
$TAR = Join-Path $env:SystemRoot 'System32\tar.exe'; $CURL = Join-Path $env:SystemRoot 'System32\curl.exe'      # the Windows ones: a Git tar on PATH reads "E:" as another computer
$REPO = 'Bjorncarioca/rasante'
$PYTHON = @('https://github.com/astral-sh/python-build-standalone/releases/download/20261124/cpython-3.13.18+20261124-x86_64-pc-windows-msvc-install_only_stripped.tar.gz', 'a455077dd29dd8637b3ab6d745fc0a210d3504a0dd6bd31195ce1e11a81ec9ae')
$ELECTRON = @('https://github.com/electron/electron/releases/download/v44.11.6/electron-v44.11.6-win32-x64.zip', 'bad2e25648b1365c48a22dab323db22bf5147891ddc0be1ff3ca08234d28d8f9')
$MODELOS = @("https://github.com/$REPO/releases/download/modelos-1/modelos.tar", '2f9b7ffa27ccfbf08d494636f4a0b21ed8669f5bbf104716255eaa36e2a281b0')

function Save-Conferido($url, $destino, $soma) {
  # download and check the SHA-256: if it differs, delete it and stop. RASANTE_DE swaps the addresses for a local folder (tests)
  if ($env:RASANTE_DE -and $url -match '^https://') { $url = Join-Path $env:RASANTE_DE (Split-Path -Leaf ($url -replace '\?.*$', '')) }
  if ($url -notmatch '^https://') { Copy-Item $url $destino -Force }
  else { & $CURL -fL --retry 5 --retry-delay 3 --progress-bar -o $destino $url; if ($LASTEXITCODE -ne 0) { throw "could not download $(Split-Path -Leaf $url). Is the internet down? Run the command again." } }      # never "-#": in PowerShell the # turns the rest of the line into a comment
  if ($soma -and (Get-FileHash $destino -Algorithm SHA256).Hash -ne $soma.ToUpper()) { Remove-Item $destino; throw "$(Split-Path -Leaf $destino) arrived different from the original, so nothing was installed. Run the command again." }
}

# came through "irm | iex": there is no folder yet. Download the code to %LOCALAPPDATA%\Rasante and run the installer from there
if (-not $PSCommandPath -or (Split-Path -Leaf $PSCommandPath) -ne 'instalar.ps1') {
  if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { Write-Host 'For now Rasante runs on 64-bit Windows with an Intel or AMD processor.' -ForegroundColor Red; return }
  $dest = Join-Path $env:LOCALAPPDATA 'Rasante'; $t = Join-Path $env:TEMP ('rasante-' + [guid]::NewGuid().ToString('N')); New-Item -ItemType Directory $t | Out-Null
  Write-Host 'Downloading Rasante...' -ForegroundColor Magenta
  $zip = Join-Path $t 'rasante.zip'; Save-Conferido $(if ($env:RASANTE_ZIP) { $env:RASANTE_ZIP } else { "https://codeload.github.com/$REPO/zip/refs/heads/main" }) $zip $null
  Expand-Archive $zip $t; $src = (Get-ChildItem $t -Directory | Select-Object -First 1).FullName
  New-Item -ItemType Directory -Force $dest | Out-Null; Copy-Item (Join-Path $src '*') $dest -Recurse -Force      # what came before (Python, Electron, models) stays
  Remove-Item $t -Recurse -Force
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $dest 'instalar.ps1'); return
}

$raiz = Split-Path -Parent $PSCommandPath
$exe = Join-Path $raiz 'interface\camada\node_modules\electron\dist\electron.exe'; $casca = Join-Path $raiz 'interface\camada'
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Rasante.lnk'; $inicio = Join-Path ([Environment]::GetFolderPath('Startup')) 'Rasante.lnk'; $area = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Rasante.lnk'
if ($remover) { foreach ($a in $menu, $inicio, $area) { if (Test-Path $a) { Remove-Item $a } }; Remove-Item 'HKCU:\Software\Classes\rasante' -Recurse -ErrorAction SilentlyContinue; 'removed'; exit }
# the exact size of each model: a half copy opens and fails in the middle of speech
$lista = @(@('parakeet\vocab.txt', 93939), @('parakeet\decoder_joint-model.int8.onnx', 18202004), @('parakeet\encoder-model.int8.onnx', 652183999), @('silero\silero.onnx', 1289603), @('pessoa\pessoa.onnx', 28281165))
function Test-Modelos { foreach ($m in $lista) { $f = Join-Path $raiz ('modelos\' + $m[0]); if (-not (Test-Path $f) -or (Get-Item $f).Length -ne $m[1]) { return $false } }; return $true }
try {
  # 1. its own Python, with pinned versions (requisitos.txt)
  $py = Join-Path $raiz '.venv\Scripts\python.exe'
  if (-not (Test-Path $py)) {
    $base = Join-Path $raiz 'python\python.exe'
    if (-not (Test-Path $base)) { Write-Host '1 of 4 - Python (about 22 MB)' -ForegroundColor Magenta; $f = Join-Path $env:TEMP 'rasante-python.tar.gz'; Save-Conferido $PYTHON[0] $f $PYTHON[1]; & $TAR -xzf $f -C $raiz; if ($LASTEXITCODE -ne 0) { throw 'Python did not unpack. Run the command again.' }; Remove-Item $f }
    Write-Host '   libraries (once, a few minutes)...'; & $base -m venv (Join-Path $raiz '.venv'); & $py -m pip install -q --disable-pip-version-check --require-hashes -r (Join-Path $raiz 'requisitos.txt')
    if ($LASTEXITCODE) { Remove-Item (Join-Path $raiz '.venv') -Recurse -Force; throw 'the Python libraries did not install. Run the command again.' }
  }
  # 2. Electron (the bird's transparent window)
  if (-not (Test-Path $exe)) { Write-Host '2 of 4 - Electron (about 160 MB)' -ForegroundColor Magenta; $f = Join-Path $env:TEMP 'rasante-electron.zip'; Save-Conferido $ELECTRON[0] $f $ELECTRON[1]; $d = Split-Path -Parent $exe; New-Item -ItemType Directory -Force $d | Out-Null; Expand-Archive $f $d -Force; Remove-Item $f }
  # 3. the voice models, which run on this computer
  if (-not (Test-Modelos)) { Write-Host '3 of 4 - Voice models (about 700 MB)' -ForegroundColor Magenta; $f = Join-Path $env:TEMP 'rasante-modelos.tar'; Save-Conferido $MODELOS[0] $f $MODELOS[1]; $m = Join-Path $raiz 'modelos'; New-Item -ItemType Directory -Force $m | Out-Null; & $TAR -xf $f -C $m; if ($LASTEXITCODE -ne 0) { throw 'the voice models did not unpack. Run the command again.' }; Remove-Item $f; if (-not (Test-Modelos)) { throw 'the voice models are incomplete. Run the command again.' } }
  & $py -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ('numpy', 'PIL', 'onnxruntime', 'onnx_asr', 'clr')) else 1)"; if ($LASTEXITCODE) { Remove-Item (Join-Path $raiz '.venv') -Recurse -Force; throw 'a Python library is missing. Run the command again.' }
  # 4. the program with its own name and bird: without this Windows shows "Electron". Could not (file in use)? Electron works the same
  Write-Host '4 of 4 - Shortcuts' -ForegroundColor Magenta
  $nosso = & $py -X utf8 (Join-Path $raiz 'interface\batizar.py') | Select-Object -Last 1; if ($LASTEXITCODE -eq 0 -and $nosso -and (Test-Path $nosso)) { $exe = $nosso } else { 'note: it shows as "Electron" in the taskbar; close Rasante and run this again' }
  $s = New-Object -ComObject WScript.Shell
  foreach ($x in @(@($menu, '--abrir'), @($area, '--abrir'), @($inicio, ''))) {
    if ($x[0] -eq $inicio -and $semInicio -or $env:RASANTE_SEM_ATALHOS -eq '1') { continue }      # RASANTE_SEM_ATALHOS: tests
    $l = $s.CreateShortcut($x[0]); $l.TargetPath = $exe; $l.Arguments = ('"' + $casca + '" ' + $x[1]).Trim(); $l.WorkingDirectory = $casca; $l.IconLocation = (Join-Path $raiz 'marca\oficial\rasante.ico'); $l.Description = 'Talk, and your computer does it.'; $l.Save()
  }
} catch { Write-Host ('Not installed: ' + $_.Exception.Message) -ForegroundColor Red; exit 1 }
$ia = @('claude', 'codex', 'ollama') | Where-Object { Get-Command $_ -ErrorAction SilentlyContinue }
Write-Host ''; Write-Host 'Done. Rasante is in the Start menu and on the desktop; open it with Ctrl+Shift+Space.' -ForegroundColor Green
if ($ia) { Write-Host ('AI found on this computer: ' + ($ia -join ', ') + '. Change it any time in the panel, under Intelligence.') }
else { Write-Host 'You still need an AI: sign in to Claude Code or Codex, install Ollama, or paste a key (OpenRouter, OpenAI, Gemini) in the panel, under Intelligence.' -ForegroundColor Yellow }
if ($env:RASANTE_SEM_ABRIR -ne '1') { Start-Process $exe -ArgumentList ('"' + $casca + '" --abrir') }
'installed: ' + $menu
