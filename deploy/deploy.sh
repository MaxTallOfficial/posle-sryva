#!/bin/sh
# С этого компьютера: sh deploy/deploy.sh root@сервер — проверки, сборка, копия данных, выкладка, перезапуск.
set -eu
to=${1:?укажите сервер: deploy.sh root@адрес}
cd "$(dirname "$0")/.."
(cd game && node --test test/*.test.ts >/dev/null && npm run build)
node --test server/test.ts >/dev/null
ssh "$to" 'mkdir -p /opt/posle-sryva/app/game /opt/posle-sryva/app/server /opt/posle-sryva/web /opt/posle-sryva/deploy; [ -x /opt/posle-sryva/deploy/backup.sh ] && /opt/posle-sryva/deploy/backup.sh || true'
rsync -az --delete --exclude data --exclude test.ts server/ "$to:/opt/posle-sryva/app/server/"
ssh "$to" 'mkdir -p /opt/posle-sryva/app/game/src/sim /opt/posle-sryva/app/game/content'
rsync -az game/package.json "$to:/opt/posle-sryva/app/game/"
rsync -az --delete game/src/sim/ "$to:/opt/posle-sryva/app/game/src/sim/"
rsync -az --delete game/content/ "$to:/opt/posle-sryva/app/game/content/"
rsync -az --delete game/dist/ "$to:/opt/posle-sryva/web/"
rsync -az deploy/ "$to:/opt/posle-sryva/deploy/"
ssh "$to" 'chmod -R a+rX /opt/posle-sryva; chmod +x /opt/posle-sryva/deploy/*.sh; systemctl is-enabled posle-sryva >/dev/null 2>&1 && systemctl restart posle-sryva && sleep 1 && curl -fsS http://127.0.0.1:8787/api/time || echo "первый раз: запустите на сервере sh /opt/posle-sryva/deploy/setup.sh ДОМЕН"'
