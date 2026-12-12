#!/bin/sh
# Копия данных игроков: архив в /var/backups/posle-sryva, хранятся 56 последних (две недели по 4 в сутки).
set -eu
dir=/var/backups/posle-sryva
mkdir -p "$dir"
[ -d /var/lib/posle-sryva ] || exit 0
tar -czf "$dir/data-$(date +%Y%m%d-%H%M%S).tar.gz" -C /var/lib posle-sryva
ls -1t "$dir"/data-*.tar.gz | tail -n +57 | xargs -r rm --
