#!/bin/sh
# Один раз на сервере (Ubuntu/Debian, root), после первой выкладки: sh /opt/posle-sryva/deploy/setup.sh ДОМЕН
# Нужны Node 24+ (nodejs.org или NodeSource) и Caddy 2 (caddyserver.com/docs/install) — ставятся до этого.
set -eu
domain=${1:?укажите домен: setup.sh play.example.ru (без своего домена подойдёт 203-0-113-5.sslip.io)}
here=$(dirname "$(readlink -f "$0")")
node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 24 ? 0 : 1)' || { echo 'нужен Node 24+'; exit 1; }
command -v caddy >/dev/null || { echo 'нужен Caddy'; exit 1; }
id posle >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin posle
chmod +x "$here/backup.sh"
cp "$here"/posle-sryva.service "$here"/posle-sryva-backup.service "$here"/posle-sryva-backup.timer /etc/systemd/system/
# прежние настройки Caddy (другие сайты) не затираются молча
[ -f /etc/caddy/Caddyfile.before-posle ] || { [ -f /etc/caddy/Caddyfile ] && cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.before-posle || true; }
sed "s/DOMAIN/$domain/" "$here/Caddyfile" > /etc/caddy/Caddyfile
systemctl daemon-reload
systemctl enable --now posle-sryva posle-sryva-backup.timer
systemctl restart posle-sryva
systemctl reload caddy
echo "готово: https://$domain"
