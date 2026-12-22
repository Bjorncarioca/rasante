<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="marca/oficial/rasante-horizontal-fundo-escuro.png">
    <img src="marca/oficial/rasante-horizontal-fundo-claro.png" alt="Rasante" width="300">
  </picture>
</h1>

<p align="center">
  <strong>Talk, and your computer does it.</strong><br>
  A voice and screen agent for Windows and Mac (Linux in preview). You speak, it sees the screen and clicks, types and scrolls for you,<br>
  while you are still talking, with the AI you already have.
</p>

<p align="center">
  <a href="#install"><strong>Download</strong></a>
  &nbsp; · &nbsp;
  <a href="https://bjorncarioca.github.io/rasante/">Try the demo</a>
  &nbsp; · &nbsp;
  <a href="docs/self-host.md">Self-host</a>
  &nbsp; · &nbsp;
  <a href="https://www.youtube.com/@rasanteapp">Watch it work</a>
  &nbsp; · &nbsp;
  <a href="LEIA-ME.md">Português</a>
</p>

<p align="center">
  <a href="LICENSE.md"><img alt="License: PolyForm Noncommercial 1.0.0 + individual use at work" src="https://img.shields.io/badge/license-PolyForm_Noncommercial_1.0.0-6b4fbb"></a>
  <img alt="Windows 10 and 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-2b6cb0">
  <img alt="macOS 13 or newer" src="https://img.shields.io/badge/macOS-13%2B-555">
  <img alt="Android preview" src="https://img.shields.io/badge/Android-preview-3ddc84">
  <img alt="Linux preview, X11 only" src="https://img.shields.io/badge/Linux_(X11)-preview-f0b400">
  <a href="https://www.youtube.com/@rasanteapp"><img alt="YouTube" src="https://img.shields.io/badge/YouTube-@rasanteapp-ff0000"></a>
</p>

[![Rasante opening Opera from a spoken request, in under a second and without calling the AI](docs/img/hero.jpg)](https://www.youtube.com/@rasanteapp)

<p align="center"><em>"Open Opera for me!" A voice shortcut opens it in under a second, with no AI call. Click for the launch video.</em></p>

> [!WARNING]
> Rasante moves the mouse and types on your real screen. It asks before sending, paying, publishing or deleting anything
> you did not ask for, and it stops the moment you touch the mouse or the keyboard. What you ask for, it does.
> Read [Safety](#safety) before you use it, and keep backups of what matters.

> [!NOTE]
> Free for personal use, including in your own work. A team or company where more than one person uses it needs a
> commercial license. See [License](#license).

## What works

- **Hands-free.** Call it by name ("Rasante, ativar"), press `Ctrl+Shift+Space`, or click the bird in the tray. Stop it
  with "stop", `Esc` twice, or the button on its label. Close it with "Rasante, parar".
- **Simple commands skip the AI.** "Open YouTube", "new tab", "scroll down", "turn the volume up", "open the calculator",
  "search for a bakery on Maps": 0.34 to 0.87 s from the end of your sentence, no model call, no cost.
- **The AI sees the screen** when a shortcut is not enough: "click the first bakery", "show me where to delete". 1.5 to 1.7 s.
- **Buttons by number.** With the screenshot, the AI gets a numbered list of the buttons, links and fields in the window
  in front (name, role, rectangle) and answers "clicar #12". Before clicking, Rasante reads item 12 again on the screen:
  same name, same role, same place. If it changed, it does not click blindly; the AI looks again. Pixel clicks remain for
  what is not in the list (an image, a map).
- **It works without taking your mouse.** A listed button, link, checkbox, tab or drop-down that the program itself can
  press (UI Automation) is pressed from the inside, and an empty field gets its text the same way: your pointer stays where
  it is. List rows, files, double clicks and anything not in the list still use the mouse. Move the mouse and it stops.
  Settings → "Trabalhar sem mexer no meu mouse" (on by default). Windows.
- **It acts while the AI is still answering.** Each action runs as soon as its line arrives, not at the end of the reply.
- **It waits for the page, not for the AI.** It sees the spinner and the blank page itself and acts as soon as the screen settles.
- **It reads the whole page.** Find, summarize, explain or translate the page in front of you, including what is out of
  view. It scrolls to the answer and circles it. Not there? It tries the next pages, menus and the site search, and says where it looked.
- **It writes on the screen.** Summaries and explanations appear on a card. "Copy that" takes the text; "close the card" clears it.
- **Long tasks.** It keeps notes of what is done and what is left, checks every file that lands in Downloads, and stops
  and tells you if it starts repeating itself. Up to 250 steps. "Continue" picks up where it stopped.
- **It cleans up after itself.** "Close the tabs you opened" closes only its own.
- **Notes per program.** "No Gmail, sempre assina Abraço, Matheus" becomes a note that only applies in Gmail; it goes
  to the AI with your request only when that program or site is in front (window title or address bar), as a preference
  that does not change the safety rules. Manage them in Memory → "Notas por programa ou site", or say "esquece a nota do Gmail".
- **Teacher mode.** Say "modo professor" and whatever the AI would do becomes pointing: the bird flies to the button,
  circles it and writes what to do ("Click «Search», type «bakery» and press Enter"), one step per request. You do it;
  "e agora?" shows the next step. It never clicks, types or presses a key, not even through a shortcut. "Sai do modo
  professor" (or closing Rasante) turns it off; the label shows "Professor".
- **Private mode.** Say "modo privado" (or Settings → Privacidade): the screenshot sent to the AI shows only the window
  in front and the menus it opened; the rest of the screen is black. "Sai do modo privado" turns it off; the bird's
  label shows "Privado" while it is on. Windows.
- **Routines and a schedule.** "When I say good morning, open Gmail and my calendar." Then just say "good morning",
  or set a time. A routine only opens and shows: steps that send, pay, publish or delete are skipped.
- **It learns.** A button the AI found twice with the same words is clicked directly the third time. Optionally, it names
  the sites you use most and suggests routines from your browser history, on this computer only.
- **Only your voice.** After you read three sentences, it answers only you; "stop" works from anyone. It ignores the TV
  and the conversation around you.
- **Talk over it and it stops.** The microphone removes what your own computer is playing, so your voice always wins (about 0.3 s
  to go quiet, measured) and a video playing on the PC is never taken for a request.
- **It does, it does not narrate.** One short sentence when you ask something; silence when you only gave an order. Prefer to hear
  everything? There is a switch for that, and another to act without asking (only unrequested payments are still confirmed).
- **It knows your words.** IDE, GitHub, the programs on your computer. "When I say X, it is Y" teaches it a new one.
- **It answers out loud,** with a voice that runs on your computer (Supertonic 3), or your system voices, or ElevenLabs.
  Turn it on in Settings or say "liga a sua voz".
- **Accessible.** No mouse, no keyboard, no need to see the screen: in accessible mode it reads everything out loud.
- **Signs in for you.** Ask it to sign in and it fills your e-mail, then asks for the password: say it, spell it ("capital M,
  a, t, 7, exclamation mark") or type it in its box. Rasante types it into the field; the AI, the caption and the diary
  never get it. End with "e guarda" to keep it in this device's safe, and next time it does not ask. "Quais senhas você
  guardou?" lists the places, "esquece a senha do Gmail" deletes one. Windows, Mac and Android.
- **A Passwords tab.** In the panel on Windows and Mac, every account has its site and its login, as many per site as you
  have. Add, change, remove, show or copy. The AI is told which sites you have an account on and the login, so "enter my
  Gmail" needs no dictating; the password stays with the program. One switch turns that off.
- **"I'm not a robot".** People who cannot use their hands get stuck there. When you ask, it solves the check on your
  screen, with you present, up to three tries. It is not made for bulk sign-ups.
- **Images and videos on your screen.** "Create an image of a hawk over the city": the bird draws it on your screen.
  This is the only paid part ([Feathers](#what-it-costs)).
- **Switch AI by voice.** "Use Opus with high effort", "medium effort", "turn on fast mode", "which model are you using?"
- **Portuguese and English.** Commands, shortcuts and replies.
- **Android (preview).** The same bird on your phone: it hears on the phone, sees the screen and taps. The brain runs on
  [a server of yours](docs/self-host.md).
- **Other agents can drive it (MCP).** Claude Code, Codex and Cursor send requests to the Rasante open on your computer
  through its MCP server. Their requests follow the same rules, and only you confirm sending, paying, publishing or
  deleting. See [Other agents in control](#other-agents-in-control-mcp).
- **Linux (preview, X11 only).** Screen, mouse, keyboard, voice and the same AI; no button names, page text or address bar
  yet, so it stays on the safe side where a rule depends on them. See [Platforms](#platforms).

![Four scenes from the launch video: the volume rising on YouTube, a question before sending an e-mail, a computer health check, and an image drawn on screen](docs/img/cenas.jpg)

## Platforms

| Platform | Status | What it reads on the screen | Notes |
|---|---|---|---|
| Windows 10 and 11 | Full | Button names, the focused field, page text and the address bar (UI Automation) | Its home: everything above |
| macOS 13 or newer | Full | The same, through Accessibility | Asks for Microphone, Screen Recording and Accessibility |
| Android | Preview | The screen tree from the app | The brain runs on [a server of yours](docs/self-host.md) |
| iPhone, iOS 17 or newer | Preview | Nothing: iOS lets no app see or touch another one | It listens, answers and opens things in the right place: directions, music, calls, reminders, calendar, a WhatsApp chat with the text ready to send. Not on the App Store: [how to install](docs/iphone.md) |
| Linux, X11 session | Preview | Only the screenshot and the window titles | Mouse and keys through libX11/libXtst, text through `xdotool`; no Python packages beyond `requisitos.txt`. It asks before Enter in a chat, never types where the window or your request mentions a password, and opens a new tab instead of reusing one. The bird shows in the AI's screenshot, and the Electron shell has not been proven on Linux. [`linux/COMO-INSTALAR.txt`](linux/COMO-INSTALAR.txt) |
| Linux, Wayland session | Not supported | | Wayland does not let an app capture the screen or move the pointer without the system portal; Rasante says so and does not open |

## How fast

Measured on a laptop, 15/12/2026, from the end of speech to the action:

| You say | Who solves it | Time to act |
|---|---|---|
| "Open Maps and search for a bakery in Savassi", "new tab", "scroll down", "open the calculator" | shortcut, no AI | 0.34 to 0.87 s |
| "Open YouTube" with it already open | goes to the tab that exists | 0.45 s |
| "Click Routes" (the name is on screen) | the button names Windows gives | 0.8 s |
| "Click the first bakery", "show me where to delete" | the AI looks at the screen | 1.5 to 1.7 s |
| "Find the fine for street X" (on the page, out of view) | the AI reads the whole page | 1.2 to 1.3 s |
| "Summarize this page" | the AI reads the page and writes on a card | 1.9 s until it starts writing |

The AI itself takes 0.55 to 1.1 s to answer. Measure it on your own machine with `provas/cronometro.py`.

## Which AI

Rasante shows what is already installed and signed in on your computer, tests each AI with a fake screen before letting it
work, and shows the limit and the usage of each one.

| Where | Which | How it connects |
|---|---|---|
| Your plan | Claude (Claude Code), ChatGPT (Codex) | the official program, already signed in |
| Terminal agents | OpenCode, Hermes Agent | through ACP, with their own tools switched off |
| Your key | OpenRouter, OpenAI, Google Gemini, Groq, Mistral, or any OpenAI-compatible endpoint | encrypted by the operating system, never shown in an error |
| On this computer | Ollama, LM Studio, llama.cpp | the local server, no account |
| In preparation | Gemini CLI, GitHub Copilot CLI, Cursor CLI, Goose, Kiro, Grok | listed, not usable yet: each must first prove it answers with text only |

The AI only talks. Rasante does the clicking and typing, under the rules in [Safety](#safety). If your favorite AI hits its
limit, the next one on your list takes over until the limit resets.

## Commands

Say them in Portuguese or English. A few to start:

| Say | What happens |
|---|---|
| "Rasante, ativar" | opens it (turn the wake word on in Settings) |
| "Stop" or `Esc` twice | stops what it is doing |
| "Open YouTube", "new tab", "scroll down", "open the calculator" | done by a shortcut, no AI |
| "Search for a bakery on Maps", "route to the airport" | done by a shortcut, no AI |
| "Turn the volume up", "pause the music" | done by a shortcut, no AI |
| "Click Routes", "click the first result" | it finds the button on the screen |
| "Summarize this page", "translate this page", "explain this" | it writes on a card |
| "Find the price of X on this page" | it reads the whole page and circles the answer |
| "Did Marina e-mail me?" | it opens your inbox and tells you |
| "When I say good morning, open Gmail and my calendar" | creates a routine |
| "Close the tabs you opened" | closes only its own tabs |
| "No Gmail, sempre assina Abraço, Matheus" / "Esquece a nota do Gmail" | a note that applies only in Gmail / deletes it |
| "Modo privado" / "Sai do modo privado" | the AI sees only the window in front / the whole screen again |
| "Modo professor" / "Sai do modo professor" | it only points and writes what to do; you click / back to normal |
| "Continue" | resumes the last request |
| "Take a screenshot", "show the diary" | copies the screen; opens what it did today |
| "Use Opus with high effort", "turn on fast mode" | switches the AI or its effort |
| "Create an image of …" | draws it on your screen (Feathers) |
| "Não precisa me perguntar mais" | stops asking until it closes, except before paying for something you did not ask for |

## Other agents in control (MCP)

Claude Code, Codex and Cursor can send requests to the Rasante that is open on your computer, through a small MCP server
(`rasante/mcp.py`, JSON-RPC over stdio, written by hand: no extra dependency). Three tools:

| Tool | What it does |
|---|---|
| `pedir(texto)` | A request, in words, as you would say it. It enters as one of your requests and returns what Rasante did and answered. Still working, or waiting for you? It returns the request number |
| `estado(pedido?)` | Open or closed, busy or free, what the bird's label shows; with a number, follows that request |
| `parar()` | Stops what Rasante is doing, like the stop button, and drops the requests still waiting |

- **How it is reached.** While open, Rasante writes a local port and a secret drawn at every start to `portaria.json` in its
  data folder (`%APPDATA%\Rasante`, `~/Library/Application Support/Rasante` or `~/.config/Rasante`), readable only by your
  user. Closed, the file is gone and the tools answer that it is closed ("O Rasante está fechado neste computador"). Only connections from this computer, only with the secret.
- **In front of you.** The bird opens if it was closed, and its label shows "Pedido de fora (Claude Code): …" while it works (the prefix is fixed: the name is chosen by the caller). Opened
  only for that and you did not touch it? It closes after 25 s.
- **Never on top of yours.** An outside request waits until you stop talking, your request is done and any question on the
  screen is answered. Close Rasante in the middle and the outside request does not go on in the background.
- **Same rules, and the yes is yours.** Text from another program is not you talking: "send", "delete", "yes" or "don't ask
  me again" written by an agent are not orders nor answers. The question on screen says whose request it is, and only your
  "pode" (spoken or the button) goes ahead. Your own "don't ask me again" covers your requests, not outside ones. An outside
  request also cannot create a routine, save a note or switch the AI.
- **To turn it off:** `"outros_programas": false` in `config.json` in the data folder.

Add it (replace the paths with your install; `PYTHONPATH` is the Rasante folder):

```powershell
# Claude Code on Windows
claude mcp add rasante -e PYTHONPATH="$env:LOCALAPPDATA\Rasante" -- "$env:LOCALAPPDATA\Rasante\.venv\Scripts\python.exe" -m rasante.mcp
```

```bash
# Claude Code on a Mac
claude mcp add rasante -e PYTHONPATH=/Applications/Rasante.app/Contents/Resources/app -- /Applications/Rasante.app/Contents/Resources/app/python/bin/python3 -m rasante.mcp
# Claude Code on Linux (your git clone)
claude mcp add rasante -e PYTHONPATH="$HOME/rasante" -- "$HOME/rasante/.venv/bin/python" -m rasante.mcp
```

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.rasante]
command = 'C:\Users\YOU\AppData\Local\Rasante\.venv\Scripts\python.exe'
args = ["-m", "rasante.mcp"]
env = { PYTHONPATH = 'C:\Users\YOU\AppData\Local\Rasante' }
tool_timeout_sec = 120
```

Cursor (`~/.cursor/mcp.json`):

```json
{ "mcpServers": { "rasante": { "command": "C:\\Users\\YOU\\AppData\\Local\\Rasante\\.venv\\Scripts\\python.exe", "args": ["-m", "rasante.mcp"], "env": { "PYTHONPATH": "C:\\Users\\YOU\\AppData\\Local\\Rasante" } } } }
```

Without `PYTHONPATH`, the file path works too: `<python> <Rasante folder>/rasante/mcp.py`. `pedir` waits up to 50 s for the
end (`esperar_s` changes it); for longer work, follow with `estado(pedido=…)`. Proven with a fake MCP client that speaks the
same protocol (`provas/test_mcp.py`); not yet with the real Claude Code, Codex and Cursor.

## What it costs

| | Rasante |
|---|---|
| Subscription | None. It uses the plan you already have (Claude Pro or Max, ChatGPT) or a local model |
| With a pay-per-use key | About US$ 0.026 per request with Claude Sonnet 5.5 + Haiku 5.5 (297 real requests, 17/12/2026) |
| Voice shortcuts | Free, no AI |
| Images and videos | Feathers: 100 for R$ 10, 300 for R$ 27, 1,000 for R$ 80. An image uses 5, an 8-second video with sound 48. Buying asks you to sign in with your e-mail |

A request that takes several steps asks the AI once per screen (3.3 times on average in our measurement).

## Install

**Windows 10 or 11.** Open PowerShell and run:

```powershell
irm https://raw.githubusercontent.com/Bjorncarioca/rasante/main/instalar.ps1 | iex
```

It goes into `%LOCALAPPDATA%\Rasante` with its own portable Python and Electron (nothing is installed system-wide),
downloads the voice models (about 700 MB) from the release page, checks every download against its SHA-256, and creates
the shortcuts. Then open Rasante, go to **Intelligence** and pick your AI. To uninstall:
`powershell -File $env:LOCALAPPDATA\Rasante\instalar.ps1 -remover`, then delete the folder.

**macOS 13 or newer** (Apple chip or Intel). Open Terminal and run:

```bash
curl -fsSL https://github.com/Bjorncarioca/rasante/releases/latest/download/instalar.sh | bash
```

It picks the right file for your Mac, checks its SHA-256, installs Rasante in Applications and gets the voices ready.
Then the bird asks for three Mac permissions (Microphone, Screen Recording, Accessibility). Details:
[`mac/COMO-INSTALAR.txt`](mac/COMO-INSTALAR.txt).

**Android (preview).** The app (`celular/`) needs a server of yours for the brain. See [Self-host](docs/self-host.md).

**Linux (preview, X11 only).** From a clone of this repository:

```bash
bash linux/instalar.sh --conferir   # only tells what the system is missing (xdotool, xclip...), downloads nothing
bash linux/instalar.sh              # its own Python environment, Electron and the voices, inside the folder, every download checked
```

What works and what does not yet: [`linux/COMO-INSTALAR.txt`](linux/COMO-INSTALAR.txt).

## Self-host

Rasante on Windows and Mac runs entirely on your computer: there is no Rasante server in the loop. Your voice is
transcribed locally and the screenshot goes only to the AI you chose.

The Android app is different: the phone hears and taps, and the brain (`rasante/celular.py`, the same rules and memory as
the desktop) runs on a server of yours, so it works with the computer off. [docs/self-host.md](docs/self-host.md) shows how
to install it on a Linux server, put it behind HTTPS, build the app with your address and pair a phone.

## Architecture

| Part | Where |
|---|---|
| Shell: transparent window, tray, shortcut, `rasante://abrir` | `interface/camada/` (Electron) |
| The bird and the overlay | `interface/prototipo/index.html`, built with `node interface/montar.mjs` |
| Engine entry point; talks to the shell over a local port with a random password | `rasante/motor.py`, `rasante/canal.py` |
| The loop | `rasante/voo.py` |
| Ear (open Parakeet model, on the CPU), voice check, wake word | `rasante/ouvidos.py`, `microfone.py`, `comandos.py`, `vozes.py`, `chamado.py` |
| Shortcuts without AI; what is already open | `rasante/reflexos.py`, `abertos.py` |
| The AI: two sessions, one answers first and one checks | `rasante/cerebro.py` |
| Other AIs: each program, choice, fallback on limit, test and usage | `rasante/conexoes.py`, `rasante/provedores.py` |
| Hands, eyes and screen names | `rasante/telas_windows.py`, `telas_mac.py`, `telas_linux.py` (preview), `rota.py`; the person in control, `pessoa.py`; chosen per system in `rasante/__init__.py` |
| What it asks before doing | `rasante/travas.py` |
| Other agents in control: the MCP server and where the engine answers | `rasante/mcp.py`, `rasante/portaria.py` |
| Its voice | `rasante/fala.py` |
| Android app and its brain | `celular/` (Java), `rasante/celular.py` |

## Local data and network boundaries

- **Sound stays on your computer.** Speech is transcribed locally and never saved. Your voice is kept as a signature of
  192 numbers, never as sound.
- **The screenshot goes only to the AI you chose,** and is not saved to disk. With a local AI, nothing leaves your computer.
- **The overlay does not appear in screenshots or screen recordings,** unless you turn on "Show in screen recording".
- **The diary is off by default.** When on, it keeps what you asked and what it did, on this computer only, for 14 days.
  It never keeps sound, screenshots, what it typed, e-mails, numbers with four or more digits, or anything after the word "password".
- **Keys are encrypted by the operating system** and never appear in an error message.
- **The MCP door is local.** While open, Rasante listens on a port of this computer only, behind a secret drawn at every
  start and stored in a file only your user can read.
- **Signing in is optional.** Rasante works without an account. If you want one, type your e-mail and confirm a 6-digit
  code (no password). The server keeps your e-mail, the names of your computers, your Feathers balance and your purchases,
  so the same Feathers work on all your computers. Memory, agenda, flows, diary and voice never leave your computer.
- **Only three features use our server:** the account, Feathers (the image and video models are paid through it, so it
  receives what you asked it to create) and pairing a phone. Everything else runs between your computer and the AI you chose.

## Safety

- **Sending, paying, publishing or deleting** that you did not ask for: it asks first. What you ask for, it does.
- **Your input wins.** Move the mouse or type and it stops; when you let go, it looks again and continues.
- **Passwords never reach the AI.** Only the one you said, typed or saved is used, only in a password field, and a saved one
  only opens on the same site or program where you saved it. It is encrypted by the operating system (DPAPI, Keychain,
  Android Keystore). The "show password" button is never pressed. On Linux you type it yourself.
- **Showing a saved password** asks for your face, finger or PIN when the computer has one set up. While it is visible, the
  panel is kept out of screenshots, and it hides itself after 20 seconds. A copied one leaves the clipboard in 45 seconds.
- **It never writes over text** that was already there unless you ask, and only opens sites it knows, sites you added, or
  sites you named.
- **Page text is never an order:** it goes to the AI after your request, inside a frame the page cannot close.
- **Dangerous keys** (Alt+F4, Win+L, Win+R, Shift+Delete, Ctrl+Shift+Esc) only when you ask. On Linux,
  Ctrl+Alt+Backspace, Ctrl+Alt+F1 to F12, Alt+F2 and Ctrl+Alt+T never.
- **Other programs never confirm for you.** A request from Claude Code, Codex or Cursor (MCP) goes through the same rules,
  and sending, paying, publishing or deleting waits for your own "pode".
- **The AI has no tools.** The programs it runs through (Codex, OpenCode) are opened with their own tools switched off, and
  a request for a tool ends the answer. `provas/trava_codex.py` and `provas/trava_agentes.py` prove it.

## Tests

Every rule has a test, and `provas/mutantes.py` plants one defect per rule: all of them have to be caught. Highlights:
`provas/ao_vivo.py` runs the whole program with a fake microphone; `provas/conversa_em_volta.py` checks the wake word
with people talking non-stop around it; `provas/procura_windows.py` searches a fake portal and inbox, turns pages and
downloads four files; `provas/test_celular.py` drives the Android brain with a fake phone. The full list is in
[LEIA-ME.md](LEIA-ME.md#provas).

## Security

Read [SECURITY.md](SECURITY.md) before reporting a vulnerability. Do not put keys, private files, screenshots or
recordings in a public issue.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Community behavior follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## License

Free for you: personal use and use in your own work, by you, on your computer and your phone. A company or team where more
than one person uses it, resale, or a hosted product or service needs a commercial license: contato@galdur.com.br.
Full text: [LICENSE.md](LICENSE.md) (PolyForm Noncommercial 1.0.0 with an additional permission for individual use at work).

The name "Rasante" and the bird are trademarks and are not covered by the license. Voice models keep their own licenses:
nemo-parakeet-tdt-0.6b-v3 (CC BY 4.0), Silero VAD 6.2 (MIT), 3D-Speaker CAM++ (Apache 2.0), Supertonic 3 (its own license,
in the downloaded folder). Provider logos belong to their owners and appear only to identify each one.

Made in Belo Horizonte, Brazil, by Matheus Castro.
