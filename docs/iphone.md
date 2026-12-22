# Rasante on the iPhone (preview)

iOS does not let any app see or touch the screen of another app. So on the iPhone Rasante does not click around: it hears
you, answers, and opens things already in the right place.

| You say | What happens |
|---|---|
| "me leva para o Mineirão" | The map opens with the directions (Google Maps, Waze or Apple Maps) |
| "avisa a Larissa que eu chego em 10 minutos" | Her WhatsApp chat opens with the text ready. You tap send |
| "liga para o Marcos" | The call screen opens |
| "me lembra amanhã às 5 de fazer o café" | The reminder is created |
| "marca reunião sexta às 14h30" | The event goes to your calendar |
| "coloca uma música", "liga o Bluetooth" | Runs a shortcut of yours (see below) |
| "quanto é 18% de 2.450?" | It answers out loud |

It does not read your screen, tap buttons, send messages by itself or work inside other apps.

## What you need

- An iPhone with iOS 17 or newer.
- A Rasante server to pair with: the same one the Android app uses ([self-host.md](self-host.md)). To use your own, change
  `servidor` in `iphone/Rasante/Guarda.swift` before building.

## Install

There is no App Store version. Pick one:

1. **With Xcode, on a Mac.** Open `iphone/Rasante.xcodeproj`, choose your Apple ID in *Signing & Capabilities*, plug the
   iPhone in and press Run.
2. **Without Xcode, on Windows or Mac.** Download `Rasante-iphone.ipa` from the
   [releases page](https://github.com/Bjorncarioca/rasante/releases) and install it with a sideloading tool such as
   Sideloadly or AltStore, signed with your Apple ID.

With a free Apple ID, Apple makes the install expire after 7 days: install again, or let AltStore renew it. With the paid
Apple Developer Program it lasts a year. iOS also asks you to turn on *Developer Mode* (Settings, Privacy & Security) and
to trust the profile (Settings, General, VPN & Device Management).

## Music and Bluetooth

iOS only turns Bluetooth on, or presses play, through a shortcut you created. Do it once, in the Shortcuts app:

- **Rasante Bluetooth**: the action *Set Bluetooth*, On.
- **Rasante Música**: the action *Play/Pause*, set to Play.

Then turn on both options in Rasante, Settings.

## Call it without opening

Say "Siri, chamar o Rasante", or put it on the Action button: Settings, Action Button, Shortcut, *Chamar o Rasante*.

## Privacy

Your voice is transcribed on the iPhone when the device supports it; otherwise Apple does it. Only the text goes to your
server. The phone numbers in your contacts never leave the iPhone: the server only knows the name you said.
