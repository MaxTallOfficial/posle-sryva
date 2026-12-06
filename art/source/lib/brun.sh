#!/bin/zsh
# Запуск скрипта в отдельном Blender через общую очередь (не больше 2 Blender на машину, см. blender_slot.py).
#   art/source/lib/brun.sh script.py [args...]
#   art/source/lib/brun.sh -f file.blend script.py [args...]
SLOT="python3 -I /Users/maxtall/Farm/art/source/lib/blender_slot.py"
cd /Users/maxtall/Farm
if [ "$1" = "-f" ]; then f=$2; s=$3; shift 3; ${=SLOT} -b "$f" --python "$s" --python-exit-code 1 -- "$@"; exit $?; fi
s=$1; shift
${=SLOT} -b --factory-startup --python "$s" --python-exit-code 1 -- "$@"
