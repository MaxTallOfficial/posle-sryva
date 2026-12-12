# Автопроверка моделей, 2026-12-12

Проверено 187 вещей (149 из Tripo, 38 только в art/export). С замечаниями 108: открытые рёбра 63, обломки 19, треугольники 8, размеры 71.

Пороги: открытые рёбра — есть петля длиннее 0,15 м или рёбер больше 500 (только Tripo: модели Blender из art/export собраны из открытых деталей); обломок — мелкая (до 4 % диагонали) часть, не касающаяся остального; треугольники — выше нормы faces.py на 20 % (постройки: выше 15000 на 10 %); размеры — расхождение больше 15 % и 3 см (габариты сравнены по длинам сторон, порядок X×Y×Z как в Blender); точки — по finish.json. Наборы (items_*, tools_*, flora, stones, yard_sources, ground-test) проверены только на чтение и треугольники. Всё это отбор для глаз, не приговор.

## Бета: убежище и Свалка техники

| id | лист | треуг. | открытые рёбра | обломки | размеры | точки, норма |
|---|---|---|---|---|---|---|
| ammo_press_1 (export) | beta-01 | 15700 |  |  | габариты 3.51×1.60×1.99 при size 4×2.7×2.4 |  |
| ammo_press_4 (export) | beta-01 | 12997 |  | 1 шт. (крупнейший 20.5 см) |  |  |
| assembly_rig_1 (export) | beta-01 | 13462 |  | 26 шт. (крупнейший 30.2 см) |  |  |
| assembly_rig_2 | beta-01 | 9906 | 41 рёбер, петель >0,15 м: 9 (макс 8.80 м) |  |  |  |
| assembly_rig_3 | beta-01 | 3924 |  | 7 шт. (крупнейший 14.2 см) |  |  |
| assembly_rig_5 (export) | beta-01 | 12220 |  | 11 шт. (крупнейший 27.5 см) |  |  |
| bed | beta-01 | 1958 |  |  | габариты 1.40×1.43×0.20 при size 1.4×1.4×0.25 |  |
| branches_pile | beta-01 | 1500 | 1522 рёбер, петель >0,15 м: 13 (макс 222.57 м) |  | габариты 2.46×1.69×1.01 при size 2.5×1.5×0.8 |  |
| campfire | beta-01 | 3900 | 1550 рёбер, петель >0,15 м: 98 (макс 2.89 м) |  | габариты 1.40×1.40×0.51 при size 1.4×1.4×0.4 |  |
| campfire_seat | beta-01 | 964 |  |  | габариты 1.20×0.44×0.39 при size 1.2×0.35×0.35 |  |
| chemlab | beta-01 | 8201 | 266 рёбер, петель >0,15 м: 39 (макс 10.84 м) | 2 шт. (крупнейший 12.9 см) |  |  |
| coal_heap | beta-01 | 9990 |  |  |  | треуг. 9990 при норме 2000 |
| coal_pit | beta-01 | 10411 | 49 рёбер, петель >0,15 м: 4 (макс 2.21 м) |  | габариты 3.05×3.16×1.20 при size 2.7×2.7×1.2 |  |
| coal_sack | beta-01 | 1942 |  |  | габариты 0.47×0.64×0.70 при size 0.45×0.35×0.7 |  |
| construction_pile | beta-01 | 2676 |  |  | габариты 1.30×1.21×0.62 при size 1.3×1.3×0.8 |  |
| construction_scaffold | beta-01 | 1814 |  |  | габариты 1.90×1.41×2.00 при size 1.5×1.5×2 |  |
| deadwood_a | beta-02 | 3922 |  |  | габариты 1.50×0.90×0.52 при size 1.5×0.8×0.4 | треуг. 3922 при норме 1300 |
| deadwood_b | beta-02 | 1358 |  |  | габариты 2.50×0.62×0.51 при size 2.5×0.4×0.3 |  |
| fence_old_a | beta-02 | 1230 |  |  | габариты 1.50×0.20×0.89 при size 1.5×0.15×1.1 |  |
| fence_old_b | beta-02 | 1185 | 45 рёбер, петель >0,15 м: 4 (макс 1.25 м) |  | габариты 1.50×0.35×0.89 при size 1.5×0.15×1.1 |  |
| firewood_stack | beta-02 | 2412 |  |  | габариты 1.20×0.89×0.87 при size 1.2×0.4×0.7 |  |
| forge | beta-02 | 10435 | 59 рёбер, петель >0,15 м: 2 (макс 3.50 м) |  |  |  |
| garage_2 (export) | beta-02 | 10474 |  | 12 шт. (крупнейший 31.3 см) |  |  |
| kitchen | beta-02 | 9995 | 313 рёбер, петель >0,15 м: 10 (макс 10.04 м) | 1 шт. (крупнейший 6.4 см) | габариты 3.97×2.19×3.20 при size 4×2.7×3.5 |  |
| log_fallen_pine | beta-02 | 1500 | 1208 рёбер, петель >0,15 м: 5 (макс 169.72 м) |  | габариты 5.01×1.66×1.25 при size 5×0.5×0.5 |  |
| loom_1 | beta-02 | 12080 | 1976 рёбер, петель >0,15 м: 29 (макс 3.91 м) |  |  |  |
| loom_2 | beta-02 | 10255 | 2231 рёбер, петель >0,15 м: 45 (макс 10.93 м) |  |  |  |
| loot_stash | beta-02 | 1483 | 47 рёбер, петель >0,15 м: 2 (макс 1.18 м) |  |  |  |
| loot_wardrobe | beta-02 | 5008 | 16 рёбер, петель >0,15 м: 2 (макс 3.01 м) |  |  |  |
| mine_headframe_3 (export) | beta-03 | 11479 |  | 3 шт. (крупнейший 30.4 см) |  |  |
| mower_wreck (export) | beta-03 | 7739 |  |  | габариты 1.28×1.65×0.67 при size 0.9×1.6×0.9 | треуг. 7739 при норме 2800 |
| oil_press (export) | beta-03 | 14769 |  |  | габариты 4.02×2.02×2.60 при size 4×2.7×2.6 |  |
| ore_incubator_1 | beta-03 | 5378 | 158 рёбер, петель >0,15 м: 6 (макс 42.66 м) | 4 шт. (крупнейший 15.2 см) |  |  |
| ore_incubator_2 (export) | beta-03 | 12886 |  | 16 шт. (крупнейший 21.9 см) |  |  |
| ore_incubator_3 (export) | beta-03 | 13349 |  | 3 шт. (крупнейший 8.6 см) |  |  |
| pickup_scrap | beta-03 | 1130 |  |  | габариты 0.30×0.27×0.14 при size 0.3×0.22×0.12 |  |
| pier | beta-03 | 5000 | 16 рёбер, петель >0,15 м: 1 (макс 0.62 м) |  | габариты 1.48×5.00×2.40 при size 2×5×2.4 |  |
| rapeseed_sack | beta-03 | 1930 |  |  | габариты 0.55×0.39×0.70 при size 0.45×0.35×0.7 |  |
| ruin_annex | beta-03 | 3946 |  |  | габариты 7.20×5.62×3.46 при size 7.2×5.7×2.5 |  |
| sawmill_1 | beta-03 | 9506 |  |  | габариты 4.20×3.33×3.56 при size 4.2×2.7×2.8 |  |
| sawmill_2 | beta-03 | 21322 | 2046 рёбер, петель >0,15 м: 164 (макс 2.31 м) |  | габариты 4.20×2.04×2.04 при size 4.2×2.7×3 | треуг. 21322 при норме 15000 |
| sawmill_3 | beta-03 | 12817 | 1571 рёбер, петель >0,15 м: 201 (макс 11.31 м) |  |  |  |
| smelter_1 | beta-03 | 10478 |  |  | габариты 2.70×2.26×2.64 при size 2.7×2.7×3.5 |  |
| smelter_2 | beta-03 | 10348 | 1172 рёбер, петель >0,15 м: 167 (макс 8.00 м) |  | габариты 3.54×4.69×4.56 при size 2.7×2.7×4.5 |  |
| smelter_3 | beta-04 | 13949 | 464 рёбер, петель >0,15 м: 70 (макс 4.04 м) |  | габариты 5.63×3.73×5.00 при size 2.7×2.7×5 |  |
| stash_box_1 | beta-04 | 3352 |  |  | габариты 1.62×1.11×1.88 при size 1.6×0.9×1 |  |
| stash_box_2 | beta-04 | 4704 |  | 14 шт. (крупнейший 12.0 см) | габариты 1.94×1.27×2.10 при size 1.9×1×1.1 |  |
| stash_box_3 | beta-04 | 3448 |  |  | габариты 2.22×1.47×2.29 при size 2.2×1.1×1.2 |  |
| stonecutter_2 | beta-04 | 9498 | 2324 рёбер, петель >0,15 м: 241 (макс 8.07 м) |  | габариты 4.00×2.25×2.68 при size 4×2.7×3.2 |  |
| stonecutter_3 | beta-04 | 8241 | 1981 рёбер, петель >0,15 м: 274 (макс 11.74 м) |  | габариты 4.00×2.69×2.64 при size 4×2.7×3.8 |  |
| storage | beta-04 | 8631 | 179 рёбер, петель >0,15 м: 12 (макс 7.74 м) |  |  |  |
| stump_birch | beta-04 | 600 |  |  | габариты 0.75×0.77×0.31 при size 0.75×0.75×0.45 |  |
| stump_pine | beta-04 | 600 |  |  | габариты 0.85×0.85×0.29 при size 0.85×0.85×0.45 |  |
| supply_box | beta-04 | 2538 | 136 рёбер, петель >0,15 м: 3 (макс 5.88 м) | 7 шт. (крупнейший 6.8 см) | ось z: 1.54 вместо 0.9 (finish); габариты 1.15×0.81×1.54 при size 1×1×0.9 |  |
| toolbox_old | beta-04 | 3206 | 156 рёбер, петель >0,15 м: 9 (макс 0.87 м) |  | габариты 0.90×0.37×0.42 при size 0.9×0.45×0.45 |  |
| wardrobe_1 | beta-04 | 14844 | 16 рёбер, петель >0,15 м: 2 (макс 0.32 м) |  |  |  |
| wardrobe_2 | beta-04 | 14839 | 119 рёбер, петель >0,15 м: 4 (макс 10.88 м) |  | габариты 3.00×0.90×2.10 при size 3×1.5×2.1 |  |
| wardrobe_3 | beta-04 | 14839 | 95 рёбер, петель >0,15 м: 11 (макс 2.80 м) | 2 шт. (крупнейший 8.1 см) | габариты 3.00×0.97×2.40 при size 3×1.5×2.4 |  |
| workbench_0 | beta-04 | 9276 |  |  | габариты 3.00×2.11×2.78 при size 3×2.5×2.6 |  |
| workbench_2 | beta-05 | 6704 | 1250 рёбер, петель >0,15 м: 119 (макс 31.57 м) | 2 шт. (крупнейший 10.7 см) | габариты 3.10×1.85×3.19 при size 3×2.5×2.8 |  |
| workbench_3 | beta-05 | 10500 | 12065 рёбер, петель >0,15 м: 446 (макс 35.92 м) | 4 шт. (крупнейший 9.4 см) | габариты 3.00×2.08×2.44 при size 3×2.5×2.8 |  |
| workbench_4 | beta-05 | 11952 | 1604 рёбер, петель >0,15 м: 169 (макс 7.20 м) |  | габариты 3.00×1.97×2.37 при size 3×2.5×2.6 |  |
| workbench_5 | beta-05 | 11366 | 2500 рёбер, петель >0,15 м: 221 (макс 14.29 м) | 5 шт. (крупнейший 2.9 см) | габариты 3.00×2.23×2.49 при size 3×2.5×3.2 |  |
| worker_post | beta-05 | 1864 |  |  | габариты 0.23×0.23×1.20 при size 0.15×0.15×1.2 |  |
| yard_pole | beta-05 | 4192 | 100 рёбер, петель >0,15 м: 14 (макс 3.10 м) |  | габариты 2.78×2.02×7.50 при size 0.6×0.6×7.5 |  |

## Остальное

| id | лист | треуг. | открытые рёбра | обломки | размеры | точки, норма |
|---|---|---|---|---|---|---|
| agrodrone | rest-01 | 9183 |  |  | габариты 2.11×1.89×1.13 при size 2.1×2.1×0.9 |  |
| ammo_scrap | rest-01 | 1948 | 408 рёбер, петель >0,15 м: 3 (макс 0.25 м) |  | габариты 0.08×0.08×0.14 при size 0.12×0.12×0.14 |  |
| att_rockdrill_1 | rest-01 | 3998 | 197 рёбер, петель >0,15 м: 1 (макс 2.00 м) |  | габариты 0.25×0.26×1.00 при size 0.3×0.3×1 |  |
| att_saw_1 | rest-01 | 3559 | 30 рёбер, петель >0,15 м: 1 (макс 0.37 м) |  | габариты 0.62×0.50×0.94 при size 0.65×0.2×0.95 |  |
| bat_lead | rest-01 | 1985 | 89 рёбер, петель >0,15 м: 2 (макс 0.19 м) |  |  |  |
| bunker_blast_door | rest-01 | 10916 | 50 рёбер, петель >0,15 м: 3 (макс 10.25 м) |  |  |  |
| bunker_console | rest-01 | 3568 | 128 рёбер, петель >0,15 м: 4 (макс 0.82 м) |  |  |  |
| cleaner | rest-01 | 29754 | 36 рёбер, петель >0,15 м: 4 (макс 1.58 м) |  |  |  |
| concrete_block_s2 | rest-01 | 600 | 26 рёбер, петель >0,15 м: 5 (макс 0.20 м) |  | габариты 1.60×0.37×0.48 при size 1.6×0.8×0.55 |  |
| food_baked_potato | rest-02 | 3084 | 90 рёбер, петель >0,15 м: 2 (макс 0.64 м) |  |  | треуг. 3084 при норме 2000 |
| gun_assault_rifle | rest-02 | 7986 |  |  | габариты 0.11×0.95×0.43 при size 0.08×0.95×0.32 |  |
| gun_smg_homemade | rest-02 | 7957 |  |  | габариты 0.47×0.95×0.35 при size 0.3×0.95×0.22 |  |
| gun_ti_sniper | rest-02 | 7531 |  |  | габариты 0.19×1.55×0.49 при size 0.11×1.55×0.32 |  |
| gun_zip_revolver | rest-02 | 7282 | 776 рёбер, петель >0,15 м: 5 (макс 0.42 м) |  |  |  |
| med_bandage | rest-03 | 2912 | 198 рёбер, петель >0,15 м: 6 (макс 0.16 м) |  |  | треуг. 2912 при норме 2000 |
| overseer_post | rest-03 | 9060 | 160 рёбер, петель >0,15 м: 3 (макс 2.17 м) |  |  |  |
| pack_cloth | rest-03 | 2523 | 53 рёбер, петель >0,15 м: 1 (макс 1.10 м) |  |  | треуг. 2523 при норме 2000 |
| pickup_wire | rest-03 | 1950 |  |  | габариты 0.30×0.24×0.09 при size 0.3×0.3×0.07 |  |
| security_drone | rest-03 | 14906 | 30 рёбер, петель >0,15 м: 1 (макс 0.21 м) |  |  |  |
| tool_axe_1 | rest-04 | 4601 | 127 рёбер, петель >0,15 м: 3 (макс 0.78 м) |  |  |  |
| tool_axe_2 | rest-04 | 3978 |  |  | габариты 0.26×0.10×0.80 при size 0.24×0.06×0.8 |  |
| tool_axe_3 | rest-04 | 3961 |  |  | габариты 0.29×0.08×0.90 при size 0.28×0.05×0.9 |  |
| tool_axe_rusty | rest-04 | 3638 | 266 рёбер, петель >0,15 м: 6 (макс 0.22 м) |  | габариты 0.07×0.30×0.72 при size 0.2×0.05×0.72 |  |
| tool_axe_stone | rest-04 | 4056 | 323 рёбер, петель >0,15 м: 16 (макс 0.47 м) |  | габариты 0.10×0.27×0.70 при size 0.2×0.07×0.7 |  |
| tool_pick_1 | rest-04 | 3886 | 143 рёбер, петель >0,15 м: 5 (макс 0.66 м) |  | габариты 0.22×0.80×0.90 при size 0.5×0.1×0.9 |  |
| tool_pick_2 | rest-04 | 3976 | 20 рёбер, петель >0,15 м: 1 (макс 0.29 м) |  | габариты 0.50×0.17×0.90 при size 0.5×0.07×0.9 |  |
| tool_pick_stone | rest-04 | 4174 |  |  | габариты 0.15×0.61×0.80 при size 0.4×0.07×0.8 |  |
| tool_rod_2 | rest-04 | 1392 |  | 1 шт. (крупнейший 4.0 см) |  |  |
| tool_shovel_1 | rest-04 | 4384 | 84 рёбер, петель >0,15 м: 3 (макс 0.43 м) |  | габариты 0.35×0.12×1.30 при size 0.25×0.09×1.3 |  |
| tool_shovel_wood | rest-05 | 7252 | 367 рёбер, петель >0,15 м: 13 (макс 0.23 м) |  | габариты 0.37×0.17×1.20 при size 0.22×0.08×1.2 | треуг. 7252 при норме 4000 |
| transformer_golem | rest-05 | 14828 |  |  | габариты 2.82×1.33×2.80 при size 2.6×1.6×2.8 |  |
| veh_rover (export) | rest-05 | 19638 |  | 4 шт. (крупнейший 15.7 см) | габариты 4.12×7.28×5.08 при size 4.1×7.3×4.07 |  |
| warden_drone | rest-05 | 1998 | 332 рёбер, петель >0,15 м: 17 (макс 1.23 м) |  | габариты 0.50×0.55×0.23 при size 0.5×0.5×0.18 |  |
| worker_cook_1 | rest-05 | 9995 | 556 рёбер, петель >0,15 м: 35 (макс 1.42 м) |  |  |  |
| worker_gardener_1 | rest-05 | 9996 | 457 рёбер, петель >0,15 м: 45 (макс 1.06 м) |  | габариты 1.13×1.91×1.90 при size 1.3×1.6×1.9 |  |
| worker_mason_1 | rest-05 | 9994 | 1008 рёбер, петель >0,15 м: 111 (макс 3.44 м) |  | габариты 1.27×1.92×1.90 при size 1.5×1.6×1.9 |  |
| worker_medic_1 | rest-05 | 9996 | 1045 рёбер, петель >0,15 м: 78 (макс 4.45 м) |  |  |  |
| worker_scrapper_1 | rest-05 | 9995 | 542 рёбер, петель >0,15 м: 61 (макс 2.71 м) |  |  |  |
| worker_smith_1 | rest-05 | 9991 | 946 рёбер, петель >0,15 м: 67 (макс 3.63 м) |  | габариты 1.75×1.01×1.90 при size 1.8×1.2×1.9 |  |
| worker_woodcutter_1 | rest-05 | 9993 | 1021 рёбер, петель >0,15 м: 83 (макс 2.90 м) |  |  |  |
| wpn_fireaxe | rest-05 | 3898 | 422 рёбер, петель >0,15 м: 10 (макс 0.40 м) |  |  |  |
| wpn_pipe | rest-05 | 3961 | 199 рёбер, петель >0,15 м: 10 (макс 0.29 м) |  | габариты 0.13×0.20×0.75 при size 0.13×0.06×0.75 |  |
| wpn_w_breaker | rest-05 | 3594 |  |  | габариты 0.10×0.11×1.50 при size 0.07×0.07×1.5 |  |

## Листы

- sheets/beta-01.jpg: ammo_press_1, ammo_press_2, ammo_press_3, ammo_press_4, assembly_rig_1, assembly_rig_2, assembly_rig_3, assembly_rig_4, assembly_rig_5, bed, branches_pile, campfire, campfire_seat, chemlab, coal_heap, coal_pit, coal_sack, construction, construction_pile, construction_scaffold
- sheets/beta-02.jpg: construction_tarp, deadwood_a, deadwood_b, fence_junkyard, fence_old_a, fence_old_b, firewood_stack, forge, garage_1, garage_2, gate_junk_road, kitchen, log_fallen_pine, loom_1, loom_2, loot_container, loot_stash, loot_toolchest, loot_wardrobe, medbay
- sheets/beta-03.jpg: mine_headframe_1, mine_headframe_2, mine_headframe_3, mower, mower_wreck, oil_press, ore_incubator_1, ore_incubator_2, ore_incubator_3, pallets, pickup_scrap, pier, rapeseed_sack, ruin_annex, sawmill_1, sawmill_2, sawmill_3, sewing_table, smelter_1, smelter_2
- sheets/beta-04.jpg: smelter_3, stash_box_1, stash_box_2, stash_box_3, stone_pile, stonecutter_1, stonecutter_2, stonecutter_3, storage, stump_birch, stump_pine, supply_box, terminal, terminal_v2, toolbox_old, wardrobe_1, wardrobe_2, wardrobe_3, workbench_0, workbench_1
- sheets/beta-05.jpg: workbench_2, workbench_3, workbench_4, workbench_5, worker_post, yard_pole
- sheets/beta-06.jpg (новые Tripo-версии, их же проверяет таблица): forge, garage_1, kitchen, loom_1, loom_2, medbay, smelter_3, stonecutter_1, stonecutter_2, stonecutter_3, storage, supply_box, terminal, toolbox_old, workbench_0, workbench_1, workbench_2, workbench_3, workbench_4, workbench_5, worker_post, yard_pole
- sheets/rest-01.jpg: agrodrone, ammo_scrap, att_rockdrill_1, att_saw_1, bat_lead, battery_stack, bobber, bobber_2, boss_warden, bunker_alarm, bunker_blast_door, bunker_bunk, bunker_console, bunker_door, bunker_elevator, bunker_lamp, bunker_lockers, bunker_wall, cleaner, concrete_block_s2
- sheets/rest-02.jpg: courier, flora, food_baked_potato, ground-test, guard_dog, gun_army_rifle, gun_assault_rifle, gun_discharger, gun_pump_shotgun, gun_railgun, gun_smg_homemade, gun_steel_pistol, gun_ti_sniper, gun_zip_revolver, hero_female, hero_male, items_p0, items_p1a, items_p1b, items_p1c
- sheets/rest-03.jpg: items_p1d, items_p1e, items_p2a, items_p2b, items_p2c, items_p2d, items_p2e, items_p2f, items_res, med_bandage, night_hunter, overseer_post, pack_cloth, part_drive_1, pickup_stone, pickup_wire, relay_tower, security_drone, stones, thr_emp
- sheets/rest-04.jpg: thr_emp_trap, thr_noise_lure, thr_smoke, token_terminal, tool_axe_1, tool_axe_2, tool_axe_3, tool_axe_rusty, tool_axe_stone, tool_cutter_1, tool_cutter_2p, tool_lantern, tool_pick_1, tool_pick_2, tool_pick_3, tool_pick_stone, tool_rod_1, tool_rod_2, tool_shovel_1, tool_shovel_2
- sheets/rest-05.jpg: tool_shovel_2p, tool_shovel_wood, tools_hero, tools_t1, transformer_golem, veh_buggy, veh_rover, warden_drone, worker_cook_1, worker_gardener_1, worker_mason_1, worker_medic_1, worker_scrapper_1, worker_smith_1, worker_woodcutter_1, wpn_fireaxe, wpn_pipe, wpn_steel_blade, wpn_ti_hammer, wpn_w_breaker
- sheets/rest-06.jpg: yard_sources

Ракурсы: спереди на три четверти, сзади на три четверти, сверху сбоку. «(из art/export)»: на листе модель из игры, а строка таблицы выше проверяет более новую Tripo-версию.

Без картинки: нет.

## Свалка: модели ещё нет (только картинка)

scrap_car, scrap_car_s2, scrap_car_s4, scrap_truckcab, scrap_truckcab_s2, scrap_truckcab_s4, scrap_appliances, scrap_sheets_a, scrap_sheets_b, scrap_sheets_c, dump_ev, dump_van, dump_wheels, res_pile_scrap.

## Старые версии в art/export (не проверялись в таблице)

У этих вещей в art/export лежит другая, прежняя модель, а новая из Tripo — в art/concept/tripo: assembly_rig_2, assembly_rig_3, assembly_rig_4, bed, campfire, chemlab, coal_pit, forge, garage_1, kitchen, loom_1, loom_2, medbay, mine_headframe_1, mine_headframe_2, ore_incubator_1, pier, sawmill_1, sawmill_2, sawmill_3, sewing_table, smelter_1, smelter_2, smelter_3, stonecutter_1, stonecutter_2, stonecutter_3, storage, supply_box, terminal, toolbox_old, workbench_0, workbench_1, workbench_2, workbench_3, workbench_4, workbench_5, worker_post, yard_pole.
