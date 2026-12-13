#!/bin/sh
# Сборка под /poslesryva/ в deploy/site
set -e
cd "$(dirname "$0")/.."
rm -rf deploy/site
npx tsc --noEmit
BASE=/poslesryva/ npx vite build --outDir deploy/site/poslesryva
