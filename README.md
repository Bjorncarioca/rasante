# Rasante

**Talk, and your computer does it.** Rasante is a voice and screen agent: you speak, it sees the screen and clicks, types and
scrolls for you, while you are still talking. It runs on your own computer, with the AI you already have: your Claude or ChatGPT
plan, a local model, or your own key.

[Leia em português](LEIA-ME.md)

<!-- launch video goes here -->

- **Windows first, also macOS.** Android is in preview and runs against your own server (see below).
- **Hands-free.** Call it by name ("Rasante, ativar") or press Ctrl+Shift+Space. After you record three sentences, it answers only your voice.
- **Simple commands skip the AI.** "Open YouTube", "scroll down", "turn the volume up", "open the calculator", "search for a bakery on Maps": 0.3 to 0.9 s, no model call, no cost.
- **It learns your shortcuts.** A button the AI found twice with the same words is clicked directly the third time.
- **The program waits for the page, not the AI.** It sees the spinner and the blank page itself and acts as soon as the screen settles.
- **Routines and a schedule.** "When I say good morning, open the admin, Gmail and my calendar", or at a set time.
- **Creates images and videos on your screen** with Feathers (Penas), the only paid part (below).
- **Portuguese and English.** Commands, shortcuts and replies.

## How fast

Measured on a laptop, 15/12/2026, from the end of speech to the action:

| You say | Who solves it | Time to act |
|---|---|---|
| "Open Maps and search for a bakery in Savassi", "new tab", "scroll down", "open the calculator" | shortcut, no AI | 0.34 to 0.87 s |
| "Click Routes" (the name is on screen) | the button names Windows gives | 0.8 s |
| "Click the first bakery", "show me where to delete" | the AI looks at the screen | 1.5 to 1.7 s |
| "Find the fine for street X" (on the page, out of view) | the AI reads the whole page | 1.2 to 1.3 s |
| "Summarize this page" | the AI reads the page and writes on a card | 1.9 s until it starts writing |

Measure it on your own machine with `provas/cronometro.py`.

## Which AI

| Where | Which | How |
|---|---|---|
| Your plan | Claude (Claude Code), ChatGPT (Codex) | the official program, already signed in |
| Your key | OpenRouter, OpenAI, Google Gemini, Groq, Mistral or any compatible endpoint | encrypted by the operating system |
| On this computer | Ollama, LM Studio, llama.cpp | the local server, no account |

The AI only talks. Rasante does the clicking and typing, under the rules in [Safety](#safety). If your favorite AI hits its limit,
the next one on your list takes over until the limit resets.

## What it costs

| | OpenAI Skydive | Rasante |
|---|---|---|
| Subscription | ChatGPT Pro, from US$ 100 a month | None |
| How much use | 5 hours a week on Pro100 | The limits of the plan you already have (Claude Pro, Max, ChatGPT) |
| With a pay-per-use key | n/a | About US$ 0.026 per request with Claude Sonnet 5.5 + Haiku 5.5 (measured on 297 real requests, 17/12/2026) |
| Voice shortcuts | n/a | Free, no AI |
| Images and videos | n/a | Feathers: 100 for R$ 10. An image uses 5, an 8-second video with sound 48 |

A request that takes several steps asks the AI once per screen (3.3 times on average in our measurement). Skydive prices from
OpenAI's page, December 2026.

## Install

**Windows 10 or 11.** Open PowerShell and run:

```powershell
irm https://raw.githubusercontent.com/Bjorncarioca/rasante/main/instalar.ps1 | iex
```

It goes into `%LOCALAPPDATA%\Rasante` with its own portable Python and Electron (nothing is installed system-wide), downloads the
voice models (about 700 MB) from the release page, checks every download against its SHA-256, and creates the shortcuts. Then open
Rasante, go to **Intelligence** and pick your AI. To uninstall: `powershell -File $env:LOCALAPPDATA\Rasante\instalar.ps1 -remover`,
then delete the folder.

**macOS 13 or newer** (Apple chip or Intel): open Terminal and run

```bash
curl -fsSL https://github.com/Bjorncarioca/rasante/releases/download/mac-1.0.1/instalar.sh | bash
```

It picks the right file for your Mac, checks its SHA-256, installs Rasante in Applications and gets the voices ready. Then the
bird asks for three Mac permissions (Microphone, Screen Recording, Accessibility). Details: [`mac/COMO-INSTALAR.txt`](mac/COMO-INSTALAR.txt).

**Android (preview):** the app (`celular/`) hears on the phone, sees the screen and taps; the brain (`rasante/celular.py`) runs on
a server of yours, with your AI. Build the app with your server address: `./gradlew assembleRelease -Pservidor=wss://your-server/rasante/ws`.
Server: `celular/servidor/instalar.sh`.

## Safety

- **Sending, paying, publishing or deleting** that you did not ask for: it asks first. What you ask for, it does.
- **Your input wins.** Move the mouse or type and it stops; when you let go, it looks again and continues. "Stop" or Esc twice stops it.
- **It never types a password**, never writes over text that was already there unless you ask, and only opens sites it knows or you named.
- **Page text is never an order:** it goes to the AI after your request, inside a frame the page cannot close.
- **Sound stays on your computer.** Speech is transcribed locally (Parakeet) and never saved. The screenshot goes only to the AI
  you chose (with a local AI, nothing leaves your computer). The overlay does not appear in screenshots or screen recordings.

## License

Free for you: personal use and use in your own work, by you, on your computer and your phone. A company or team where more than
one person uses it, resale, or a hosted product or service needs a commercial license: contact@galdur.com.br.
The name "Rasante" and the bird are trademarks and are not covered by the license. Full text: [LICENSE.md](LICENSE.md)
(PolyForm Noncommercial 1.0.0 with an additional permission for individual use at work).

Made in Belo Horizonte, Brazil, by Matheus Castro.
