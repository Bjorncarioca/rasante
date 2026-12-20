# Security

Rasante sees your screen and controls your mouse and keyboard, so security reports matter a lot to us.

## Reporting a vulnerability

Report it privately, never in a public issue:

1. On GitHub, open the **Security** tab of this repository and click **Report a vulnerability**, or
2. write to contato@galdur.com.br with "Rasante security" in the subject.

Include what you did, what happened, and the version (Settings shows it on Windows and Mac; the app panel on Android).
Do not send keys, private files, screenshots of your own data or recordings of your voice.

We answer within 3 working days and tell you what we will do and when. We credit you in the release notes if you want.

## What we are most interested in

- A web page, an e-mail or any text on the screen that makes Rasante act without the person asking (prompt injection past
  the frame described in the README).
- Rasante sending, paying, publishing or deleting something the person did not ask for, without asking first.
- A password or a key leaving the device (both are encrypted by the operating system), a password reaching the AI, the
  caption or the diary, or a saved password being typed on a site other than the one it was saved for.
- A saved password shown, copied or sent to the AI without the person asking in the Passwords tab.
- Another program or website driving Rasante through `rasante://abrir`, the local engine port or the Android app.
- On Android: a device or a person getting into someone else's server, or the brain acting on a phone that is not paired.
- The overlay showing up in screenshots sent to the AI.

## Out of scope

- What the AI you chose does with the screenshot it receives: that is the AI provider's policy.
- Attacks that need someone already in control of your computer or your phone.
- A recording of your voice getting past the voice check: it is a filter against the TV and people nearby, not a password
  (see "Only your voice" in the README).

## Supported versions

Only the latest version on each platform receives fixes. The Windows installer and the Android app update to it.
