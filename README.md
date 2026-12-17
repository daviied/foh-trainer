# FOH Screen Trainer

Unofficial trainer for the display section of a full-size X32 console (firmware 4.x style). It shows the screen, the 8 view keys, PAGE SELECT, LAYER, the 6 push encoders and the meters. It makes no sound and does not connect to a console.

## Operate

| Action | Mouse / touch | Keys |
|---|---|---|
| Turn an encoder | Wheel or drag | `Q`–`Y` up, `A`–`H` down |
| Push an encoder | Click or tap | `1`–`6` |
| PAGE (NO / YES) | Click | `←` `→` |
| LAYER | Click | `↑` `↓` |
| Select a channel | Bar below the panel | `[` `]` |

The bar below the panel replaces console keys that are outside the display section. Your settings stay in the browser. SETUP > GLOBAL > EXPORT makes a backup file.

## Run on CasaOS

1. Paste `docker-compose.yml` into *Install a customized app*.
2. Change `APP_PASSWORD` (minimum 8 characters). The container does not start with the default value.
3. Open port 8092.

## Run with Docker

```sh
cp .env.example .env    # set APP_PASSWORD
docker build -t foh-trainer .
docker run -d --env-file .env -p 8092:8080 foh-trainer
```

## Run with Python 3 only

```powershell
$env:APP_PASSWORD = "your-password"; $env:PORT = "8092"; python server.py
```

## Publish the image

1. Push all files to the `main` branch of `daviied/foh-trainer`.
2. GitHub Actions builds `ghcr.io/daviied/foh-trainer:latest` (amd64 and arm64).
3. In the GitHub package settings, set the package to **public**. Then CasaOS can pull it without a login.

## nginx

HTTPS is necessary to install the app on a phone or a laptop.

```nginx
location / {
    proxy_pass http://SERVER:8092;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Set `TRUST_PROXY=1` only when the server is behind the proxy.

## Variables

| Name | Function |
|---|---|
| `APP_PASSWORD` | Login password (mandatory) |
| `SECRET_KEY` | Long random text. Without it, each restart logs you out |
| `SESSION_DAYS` | Login time in days (30) |
| `TRUST_PROXY` | `1` = read the proxy headers |
| `PORT` | Server port (8080) |

Do not commit `.env` or a compose file that contains your password.

## Limits

- The layout comes from public manuals, photos and videos. Small differences from your firmware are possible.
- Icons and effect panels are redrawn. They are not the original artwork.
- Meter signals are simulated.

X32 is a trademark of its owner, who has no connection with this project. Font: Barlow Semi Condensed, SIL Open Font License (`static/fonts/OFL.txt`).
