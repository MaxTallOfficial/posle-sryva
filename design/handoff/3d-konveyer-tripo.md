# Передача: чат «3D — конвейер Tripo» (2026-12-11)

## Что делает зона
Картинки (пачки от «Генератор изображений» local_295b68f5-b87a-4190-827c-9d4b02b666f6) → Tripo → Blender (дыры, части, узлы, точки) → коммит только своих файлов → offload.py push → сайт ассетов. Механику отдавать агентам: tripo-operator, blender-fixer, tripo-reviewer, ops, finder. ОДИН Blender за раз. Итоги/вопросы — Оркестратору local_bc0f8a24-8e51-49cc-94c9-049474b18c66, пользователю не писать. Платное в Tripo — только по пачкам Генератора. Чужие правки (ПРАВИЛА.md, nano.py, build_docs.py, objects/*.json, qc*, redo.json, design/, .claude/, art/export/) не коммитить; stash/reset нет. Подпись коммитов: Co-Authored-By: Claude Sonnet 5.5 (offload.py сам ставит Opus 5.5 — не менять).

## Готово (в Blender, закоммичено, выгружено на GitHub)
Пачки 1–3, гардеробы wardrobe_1..3, overseer_post, medbay, пачка 4 ч.1 (worker_woodcutter_1, cook_1, mason_1, gardener_1, scrapper_1; коммиты e90bd7b, eca716e).

## В работе
- Пачка 4 ч.2 ГОТОВА В BLENDER, НЕ ЗАКОММИЧЕНА: worker_smith_1 (отражён по X), worker_medic_1, warden_drone, att_saw_1, att_rockdrill_1. Сделать через ops: gen.py blender для 5 вещей (строки: smith «отражён по X (молот в левой, клещи в правой); узлы Leg_L/R→Knee_L/R, Arm_L→Elbow_L, Arm_R→Elbow_R→Tongs, HeadPivot; гнездо батареи построено на спине печи, BatterySlot; decimate до 10000; worker_smith_1_fix.py»; medic «колёса заново (new_wheel); узлы Wheel_FL/FR/RL/RR, Arm_L/R→Elbow→Gripper, Door (рамка с петлями слева + стекло MedicGlass), HeadPivot; гнездо батареи на задней трубе рамы, BatterySlot; decimate 10000; worker_medic_1_fix.py»; warden_drone «стекло и полоса — материал WardenLight; точка Searchlight; decimate 2000; warden_drone_fix.py»; att_saw_1 «диск заново (плоский, 16 зубьев, att_saw_1_tex.png, SawDisc); узел Disc, точка Stub; att_saw_1_fix.py»; att_rockdrill_1 «узел Bit, точки Stub, Tip; decimate 4000; att_rockdrill_1_fix.py»), затем коммит worker_{smith_1,medic_1}_fix.py, warden_drone_fix.py, att_saw_1_fix.py, att_saw_1_tex.png, att_rockdrill_1_fix.py, worker_kit.py, finish.json, gen.json и offload push 5 .glb. Расхождения для Оркестратора: размеры (smith 1,75×1,01×1,90 vs 1,8×1,2×1,9; medic 1,18×0,98×1,80; saw глубина 0,5 vs 0,2; rockdrill пропорции заглушка/воротник), гнёзда батарей smith/medic и стекло medic достроены самим.
- пачка 8А СКАЧАНА (tool_shovel_2, bobber_2, tool_cutter_2p, tool_pick_3, tool_shovel_2p, wpn_steel_blade; raw.glb, 3772–3956 тр.) — в очереди Blender, ТЗ в fix_ru "После картинки (2026-12-11)".
- assembly_rig_4: СКАЧАН (14 960 тр., raw.glb, Ультра 4K) — в очереди Blender; вывеску в размерах не считать, size [5.5,3.9,4.2]; ТЗ в fix_ru: пятая зелёная плата, красная кнопка пульта тали янтарной или серой.

## Скачано, только raw.glb — ждёт Blender (очередь по порядку)
5А security_drone, bunker_blast_door; 6А bunker_bunk, bunker_console, chemlab; 6Б bunker_wall, bunker_door, bunker_lockers, token_terminal, bunker_lamp (картинка почти в фас), bunker_alarm; 7А garage_1, tool_axe_2, tool_axe_3, tool_pick_2; 7Б supply_box, assembly_rig_3, ore_incubator_1, mine_headframe_1; fence_junkyard (504 тр.), gate_junk_road (418 тр.), tool_rod_2 (габарит сырой 0,29×0,143×1,0, нужен 0,16×0,10×2,40; ТЗ в fix_ru).
Затем правки: assembly_rig_2 → глубина 3,9 м; guard_dog (задние лапы скакательным суставом назад, переписать guard_dog_fix.py); night_hunter (узкий, высокий, широкий визор); mine_headframe_1 (мотор с ремнём, ящик ore_box, обшивка и лестница, канат ≥0,3 м, узел belt); ore_incubator_1 (провода дугой, изоляторы); chemlab узлы door, steam, bubble_1…5, drip; bunker_elevator (рельсы, gate_l/gate_r) — когда придёт; part_hermo (одна рейка, одна тяга, три ригеля справа, 0,48×0,14×0,40) в smelter_2, ammo_press_3/4, workbench_4/5 — после основной очереди, ждать записи/картинку от Генератора (part_hermo в 3D не запускать до новой картинки).
Ждём от Генератора: bunker_elevator, assembly_rig_4 (ушёл), mine_headframe_2.

## Важные файлы и приёмы
- art/source/tripo: finish.py → <id>_fix.py IN OUT → decimate.py OUT OUT <лимит>; holes_check.py, review_sheet.py; worker_kit.py, wardrobe_kit.py, split_kit.py; образцы worker_cook_1_fix.py, wardrobe_*_fix.py. finish.json/gen.json — только добавления. `build_docs.py --show <id>` — запись вещи.
- Blender: Steam/…/Blender.app/Contents/MacOS/Blender -b … --python …; перед стартом pgrep Blender пуст.
- Скачивание: fetch.py (curl --range 0-); задача Tripo «submit» не зависла раньше 15 минут по реальному запросу.
- offload.py push "сообщение" файлы (без отдельного free); gen.py set / gen.py blender ID "что правили".
- Сайт ассетов: tools/assets_site/build.py, check.py (артефакт 4a6bde8c-ab1e-44fb-8ade-30475221d6b4) — не обновлялся после последних пачек.

## Открытые вопросы
- Сказать Оркестратору: помещается ли cleaner глубиной 5,94 м на участок станции.
- Остаточные недоделки: cleaner 6 открытых рёбер; transformer_golem ноги качаются от среза под рамой; guard_dog/night_hunter/courier выше 10000 тр.
- Расхождения пачки 4 ч.1: cook/mason/gardener гнездо батареи на боку; mason бочка ржавая; размеры — отправить Оркестратору.
- Обновить сайт ассетов после пачек.
