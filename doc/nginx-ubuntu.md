# nginx in front of mosaicWave on Ubuntu

A short guide: nginx listens on ports 80 and 443 and forwards to mosaicWave on `127.0.0.1:8090`, so people and the apps use `https://fileserver.example` with no port. Names here are fictional examples (`fileserver.example`, user `nasuser`). Other install types and the bind rules are in [deployment.md](deployment.md).

> **Not yet tried on a real Ubuntu host.** The commands are the standard ones for Ubuntu 22.04 / 24.04; fix this page if a step differs.

## 1. Install and start mosaicWave

Use the posix tarball ([deployment.md](deployment.md), Linux section; Python 3.10+ is needed):

```sh
tar xf mosaicWave_0.1.1_posix.tar.gz
cd mosaicWave
sh install.sh --systemd
systemctl --user enable --now mosaicWave
curl -I http://127.0.0.1:8090/
```

The last command should answer `HTTP/1.1 200`. mosaicWave binds `127.0.0.1` by default, which is what you want here: only nginx on the same machine can reach it, and port 8090 is never opened to the network.

The unit is a **user** unit, so it stops when you log out unless you allow it to run without a login:

```sh
sudo loginctl enable-linger "$USER"
```

If the port is not 8090, `cat ~/.local/share/mosaicWave/web.port` shows the one in use (or set it on the admin Server page).

## 2. Install nginx

```sh
sudo apt update
sudo apt install nginx
```

## 3. Add the site

Create `/etc/nginx/sites-available/mosaicwave`:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name fileserver.example;

    # Photos and videos are big; do not cap or buffer uploads.
    # Do not listen on 8090 here: that port is mosaicWave's. nginx only on 80/443.
    client_max_body_size 0;
    large_client_header_buffers 4 32k;
    client_header_buffer_size 8k;
    proxy_request_buffering off;
    proxy_read_timeout 3600s;
    proxy_send_timeout 3600s;

    location / {
        proxy_pass http://127.0.0.1:8090;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Turn it on and reload:

```sh
sudo ln -s /etc/nginx/sites-available/mosaicwave /etc/nginx/sites-enabled/mosaicwave
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Open `http://fileserver.example/`; it should show the mosaicWave sign-in or the **Create admin** page.

## 4. HTTPS

The mobile app tries `https://` first, so add a certificate (the name must resolve to this machine and port 80 must be reachable):

```sh
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d fileserver.example
```

certbot adds the `listen 443 ssl` block and the redirect from port 80 and renews the certificate by itself. The sign-in cookie is marked `Secure` when the request arrives as `https`; uvicorn takes that from `X-Forwarded-Proto`, which it trusts from `127.0.0.1` (nginx on the same machine) only.

## 5. Firewall

```sh
sudo ufw allow 'Nginx Full'
sudo ufw status
```

Do not open 8090. If you ever change mosaicWave to listen on all interfaces (`MOSAICWAVE_HOST=0.0.0.0` or **All interfaces** on the Server page), anyone who can reach that port skips nginx and TLS.

## Troubleshooting

| You see | Cause and fix |
| --- | --- |
| `502 Bad Gateway` | mosaicWave is not running or the port differs. `systemctl --user status mosaicWave`, then `curl -I http://127.0.0.1:8090/`; compare with `web.port` |
| `413 Request Entity Too Large` | `client_max_body_size 0;` is missing from the `server` block |
| Uploads stall or restart on a slow link | `proxy_request_buffering off;` and the long timeouts are missing |
| Works on the LAN, not from outside | the router does not forward 80 and 443 to this machine, or the name does not point at your public address |
| Sign-in loops on `https://` | `X-Forwarded-Proto $scheme;` is missing, so the cookie is not treated as secure |
| mosaicWave stops after you log out | `sudo loginctl enable-linger "$USER"` was not run |
| `500` on `127.0.0.1:8090/` and the answer says `Server: nginx` | nginx is listening on 8090 as well. Remove that `listen`, reload nginx, then `mosaicWave.sh restart` |
| `400 Request Header Or Cookie Too Large` | The browser sent a large Cookie header. Clear cookies for the site, or raise `large_client_header_buffers` as in the sample |
