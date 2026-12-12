# Выкладка на Linux-сервер (бета)

Игра — статические файлы, сервер — `node server/index.ts` без зависимостей. Caddy даёт HTTPS и отдаёт `/api` серверу на 127.0.0.1.
`DEV` не задаётся нигде: кнопки отладки на этом сервере не работают.

Нужно от сервера: Ubuntu/Debian, доступ по SSH с правами root, открытые порты 80 и 443, Node 24+, Caddy 2, rsync, curl.
Домен — свой или `<ip-через-дефисы>.sslip.io`.

1. С компьютера: `sh deploy/deploy.sh root@адрес`
2. Один раз на сервере: `sh /opt/posle-sryva/deploy/setup.sh домен`
3. Обновления: снова шаг 1 (перед заменой снимается копия данных).

Данные игроков — `/var/lib/posle-sryva`, копии — `/var/backups/posle-sryva` (каждые 6 часов, 56 штук).
Вернуть копию: `systemctl stop posle-sryva`, `tar -xzf копия.tar.gz -C /var/lib`, `chown -R posle: /var/lib/posle-sryva`, `systemctl start posle-sryva`.
Копии лежат на том же сервере: от поломки диска не спасают.
