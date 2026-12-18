# Self-host the Android brain

Rasante on Windows and Mac needs no server: it runs on your computer. This guide is only for the **Android app (preview)**.

The phone hears you, sees the screen and taps. The brain that decides what to do (`rasante/celular.py`, the same rules,
shortcuts and memory as the desktop) runs on a server of yours, so it works with your computer off. Your voice never
leaves the phone: it is transcribed there and only the text and a screenshot go to your server.

```
phone (celular/)  ──wss──▶  nginx (HTTPS)  ──▶  rasante.celular on 127.0.0.1:8790  ──▶  your AI
```

## What you need

- A Linux server with systemd, Python 3.11 or newer, and a domain with HTTPS (nginx and Let's Encrypt work well).
- An AI the brain can use. The simplest is your Claude plan: install [Claude Code](https://code.claude.com) on the server
  and create a long-lived token with `claude setup-token`. A key from OpenRouter, OpenAI or Gemini, or a local model, also works.
- To build the app: Java 17 or newer and the Android SDK 36.

## 1. Install the brain

On your computer, in this repository:

```bash
git archive -o rasante.tar HEAD rasante celular/servidor
scp rasante.tar root@your-server:/root/
```

On the server, as root:

```bash
mkdir -p /tmp/r && tar -xf /root/rasante.tar -C /tmp/r
bash /tmp/r/celular/servidor/instalar.sh /root/rasante.tar
```

`instalar.sh` creates the `rasante` user, installs into `/opt/rasante` (keeping the previous version in `/opt/rasante/antes`),
and starts the `rasante-celular` service, which listens only on `127.0.0.1:8790`. Device data lives in `/var/lib/rasante/dados`.

Put your Claude token where the service reads it (`EnvironmentFile` in `rasante-celular.service`):

```bash
echo 'CLAUDE_CODE_OAUTH_TOKEN=paste-the-token-here' > /root/.claude-oauth.env && chmod 600 /root/.claude-oauth.env
systemctl restart rasante-celular && systemctl status rasante-celular --no-pager
```

## 2. Put it behind HTTPS

Add to the `server { }` block of your domain in nginx:

```nginx
location = /rasante/ws {
    proxy_pass http://127.0.0.1:8790;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_read_timeout 3600s;
}
location = /rasante/parear {
    proxy_pass http://127.0.0.1:8790;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_set_header Host $host;
}
```

Then `nginx -t && systemctl reload nginx`. A rate limit (`limit_req`) on both locations is a good idea.

## 3. Build the app with your address

```bash
cd celular
RASANTE_MODELOS=/path/to/modelos ./gradlew assembleRelease -Pservidor=wss://your-server/rasante/ws
```

`RASANTE_MODELOS` is the folder with the voice models from the `modelos-1` release. Sign the APK with your own key
(`RASANTE_CHAVE=…/chave.properties`); keep it safe: updates only install over an app signed with the same key.

## 4. Pair your phone

On the server, create a one-time code (valid for 10 minutes):

```bash
cd /opt/rasante/atual && /opt/rasante/venv/bin/python -m rasante.celular codigo --pasta /var/lib/rasante/dados
```

On the phone, with the app installed, open this link (send it to yourself, or turn it into a QR code):

```
rasante://parear?servidor=wss://your-server/rasante/ws&codigo=THE-CODE
```

The app trades the code for a password that belongs to that phone only. To see paired phones:
`… -m rasante.celular aparelhos --pasta /var/lib/rasante/dados`. Lost a phone? `… tirar NAME` and its connection drops at once.

## 5. One permission over USB (recommended)

So the app turns its screen access on only while it is open (banking apps complain when it stays on):

```bash
adb shell pm grant com.rasante.app android.permission.WRITE_SECURE_SETTINGS
```

## Updates

Run `instalar.sh` again with a new `rasante.tar`. To update the phones over Wi-Fi, place the new APK at
`/var/lib/rasante/rasante.apk` and `{"codigo": N, "versao": "x.y.z"}` in `/var/lib/rasante/rasante.json`; a phone with a
lower version code installs it the next time it is closed on Wi-Fi.
