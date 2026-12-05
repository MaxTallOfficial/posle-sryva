# Оружие, бой, броня, выживание и прогрессия персонажа в Last Day on Earth: Survival (Kefir!, 2017 — декабрь 2026)

> Об источниках. Основная фактура взята из английской и русской фан-вики на Fandom (last-day-on-earth-survival.fandom.com и /ru). Тексты страниц я выгрузил через API вики 05.12.2026. Журнал версий на вики доведён до 1.54.2 (24–26.11.2026). Вики фанатская: часть чисел в инфобоксах устарела (особенно уровни открытия рецептов до 2023 г.), есть противоречия — они помечены. Дополнительно использован русскоязычный гайд BlueStacks по бою (05.10.2018). Русские названия в скобках взяты с русской вики и межъязыковых ссылок между вики. Обычно они совпадают с русской локализацией игры, но в самой игре я их не сверял. Сокращения: EN = английская вики, RU = русская вики.

## 1. Система оружия: категории, характеристики, тиры, получение, поломка и ремонт, «патроны», модификации

### Takeaway
В LDoE оружие расходуется. У каждого предмета есть урон, скорость (атак в секунду), DPS, урон скрытного удара (×3) и прочность. Прочность — это число ударов или выстрелов. Отдельных патронов у огнестрела нет: шкала прочности и есть боезапас (у Glock 17 — 100 выстрелов). Оружие растёт по тирам: самоделки (топор, копьё, бита), затем крафт из металла, редкое холодное, автоматы. Глубину дают модификации на Gunsmith Bench со слотами, редкостью и активными умениями, а также ремонт на Repair Station. Станок упоминается как минимум с 2020 г. (1.17.6), а в 1.30.1 (02.12.2024) его переработали и привязали к Genesis Collection. В 2021–2026 гг. добавились типы урона и «пробития» под региональных врагов: огонь, мороз, споры, бронебойность.

### Cited Findings

#### Общие правила характеристик
- У оружия четыре базовые характеристики: урон, скорость атаки (ударов/с), DPS = урон × скорость и урон скрытной атаки. Пример — кулаки (Fists): урон 6, 1,8 удара/с, DPS 10,8, скрытный удар 18. Это оружие «по умолчанию», когда в руках ничего нет — [EN: Fists](https://last-day-on-earth-survival.fandom.com/wiki/Fists)
- Скрытная атака со спины наносит ×3 урона обычного удара — [EN: Sneaking](https://last-day-on-earth-survival.fandom.com/wiki/Sneaking). По гайду BlueStacks, множитель срабатывает только на первый удар, а у огнестрела скрытной атаки нет. Самый сильный скрытный удар на 2018 г. был у Saw Blade Mace (Разрушитель) — 165 урона — [BlueStacks, 05.10.2018](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html)
- Гайд BlueStacks принимает за единицу скорость копья. Урон засчитывается целыми ударами, поэтому оружие сравнивают по DPS и по числу ударов до смерти цели. Урон наносится в конце анимации замаха — [BlueStacks](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html)
- Прочность огнестрела равна числу выстрелов. У Glock 17 это 100 выстрелов, или 2000 урона; редкий мод Extended Magazine добавляет +20% (120 выстрелов). Как и у всего огнестрела, прочность не тратится при выстреле не в цель — [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17)
- Лук (Bow) бьёт сильнее, если дольше держать кнопку. На максимальной скорострельности — 8 урона примерно раз в секунду, при натяжении около 2 с — до 19. Если держать дольше ~2 с, стрела уходит мимо, но «выстрел» не расходуется — [EN: Bow](https://last-day-on-earth-survival.fandom.com/wiki/Bow)
- Каждая атака снимает прочность. Когда оружие ломается, персонаж переходит на кулаки или второе оружие — [BlueStacks](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html). В версии 1.26.0 (30.07.2024) сломанное оружие стало автоматически заменяться из инвентаря — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Класс «тяжёлое оружие» (Heavy weapon) — Minigun, Flamethrower, Dissolver — замедляет бег. На странице Frenzied Giant скорости сравниваются так: «Sneakers (41) = Work Boots с обычным оружием = Tactical Boots с тяжёлым» — [EN: Frenzied Giant](https://last-day-on-earth-survival.fandom.com/wiki/Frenzied_Giant), [EN: Dissolver](https://last-day-on-earth-survival.fandom.com/wiki/Dissolver), [EN: Flamethrower](https://last-day-on-earth-survival.fandom.com/wiki/Flamethrower)
- У автоматического оружия есть разброс и промахи (характеристика Stability). В 1.9.4 (14.08.2018) моды на стабильность автоматов усилили, чтобы стало «меньше промахов в бою». Glock 17 и Shotgun вики называет оружием, которое «не промахивается» — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version), [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17)
- Дальность: у AK-47 она такая же, как у M16, Mini Uzi и FN SCAR, и выше, чем у Glock 17, Winchester и Shotgun — [EN: AK-47](https://last-day-on-earth-survival.fandom.com/wiki/AK-47)

#### Таблица A. Холодное оружие и инструменты (инфобоксы EN-вики; «*» — повышенный урон по профильному типу врагов)
| Оружие (рус.) | Урон | Атак/с | DPS | Скрытный удар | Прочность (ударов) | Как открыть рецепт / где взять (сейчас) | Источник |
|---|---|---|---|---|---|---|---|
| Hatchet (Топор) | 7 | 0.9 | 6.3 | 21 | 50 | стартовый рецепт: 3 Pine Log + 3 Limestone | [Hatchet](https://last-day-on-earth-survival.fandom.com/wiki/Hatchet), [Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints) |
| Pickaxe (Кирка) | 7 | 1.1 | 7.7 | 21 | 50 | стартовый рецепт | [Pickaxe](https://last-day-on-earth-survival.fandom.com/wiki/Pickaxe) |
| Spear (Копьё) | 10.2 | 1.1 | ~11 | ~31 | 100 | квест «Resource collecting», 3 Pine Log | [Spear](https://last-day-on-earth-survival.fandom.com/wiki/Spear), [Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints) |
| Makeshift Bat (Самодельная бита) | 14 | 1.0 | 14 | 42 | 100 | квест «Home Improvement» | [Makeshift Bat](https://last-day-on-earth-survival.fandom.com/wiki/Makeshift_Bat) |
| Iron Hatchet / Iron Pickaxe (Железный топор / кирка) | 20 | 1.1 / 0.9 | 22 / 18 | 60 | 75 | квест «Limestone Cliffs» | [Iron Hatchet](https://last-day-on-earth-survival.fandom.com/wiki/Iron_Hatchet), [Iron Pickaxe](https://last-day-on-earth-survival.fandom.com/wiki/Iron_Pickaxe) |
| Hammer (Молоток) | 8 | 1.7 | 13.6 | 24 | 100 | лут | [Hammer](https://last-day-on-earth-survival.fandom.com/wiki/Hammer) |
| Hockey Stick (Хоккейная клюшка) | 15 | 1.3 | 19.5 | 45 | 70 | лут | [Hockey Stick](https://last-day-on-earth-survival.fandom.com/wiki/Hockey_Stick) |
| Golf Club (Клюшка для гольфа) | 18 | 1.1 | 19.8 | 54 | 80 | лут | [Golf Club](https://last-day-on-earth-survival.fandom.com/wiki/Golf_Club) |
| Baseball Bat (Бейсбольная бита) | 20 | 1.0 | 20 | 60 | 80 | только лут | [Baseball Bat](https://last-day-on-earth-survival.fandom.com/wiki/Baseball_Bat) |
| Paddle (Весло) | 20 | 0.8 | 16 | 60 | 80 | лут | [Paddle](https://last-day-on-earth-survival.fandom.com/wiki/Paddle) |
| Nail Board (Доска с гвоздями) | 22 | 1.0 | 22 | 66 | 100 | крафт (раньше — с 28-го уровня) | [Nail Board](https://last-day-on-earth-survival.fandom.com/wiki/Nail_Board) |
| Cleaver (Мясницкий нож) | 17 | 1.4 | 23.8 | 51 | 100 | квест «Gunsmith's House» | [Cleaver](https://last-day-on-earth-survival.fandom.com/wiki/Cleaver) |
| Crowbar (Монтировка) | 17 | 1.6 | 27.2 | 51 | 100 | квест «Bunker Alfa»; 7 Iron Bar + 3 Leather | [Crowbar](https://last-day-on-earth-survival.fandom.com/wiki/Crowbar) |
| Shovel (Лопата) | 26 | 1.0 | 26 | 78 | 70 как оружие / 35 как инструмент | квест «Crooked Creek Farm» | [Shovel](https://last-day-on-earth-survival.fandom.com/wiki/Shovel) |
| Metal Pipe (Железная труба) | 26 | 1.3 | 33.8 | 78 | 90 | квест «New Territories» | [Metal Pipe](https://last-day-on-earth-survival.fandom.com/wiki/Metal_Pipe) |
| Spiked Devastator (Шипастый опустошитель) | 26 | 1.3 | 33.8 | 78 | н/д | крафт | [Spiked Devastator](https://last-day-on-earth-survival.fandom.com/wiki/Spiked_Devastator) |
| Machete (Мачете) | 30 | 1.3 | 39 | 90 | 80 | квест «First Aid»; 15 Iron Bar, 3 Pine Plank, 12 Leather | [Machete](https://last-day-on-earth-survival.fandom.com/wiki/Machete) |
| Katana (Катана) | 35 | 1.3 | 45.5 | 105 | 70 | только лут, крафта нет | [Katana](https://last-day-on-earth-survival.fandom.com/wiki/Katana) |
| Road Sign (Дорожный знак) | 30 | 0.7 | 21 | 90 | 70 | лут | [Road Sign](https://last-day-on-earth-survival.fandom.com/wiki/Road_Sign) |
| Skull Crusher (Кувалда) | 45 | 0.7 | 31.5 | 135 | 45 | квест «Chopper» | [Skull Crusher](https://last-day-on-earth-survival.fandom.com/wiki/Skull_Crusher) |
| Saw Blade Mace (Разрушитель) | 55 | 0.7 | 38.5 | 165 | 30 | квест «Northern Watchtower» | [Saw Blade Mace](https://last-day-on-earth-survival.fandom.com/wiki/Saw_Blade_Mace) |
| Scythe (Коса) | 60 | 0.7 | 42 | 180 | 30 | не крафтится (лут/награды) | [Scythe](https://last-day-on-earth-survival.fandom.com/wiki/Scythe) |
| Guandao (Гуань Дао) | 65 (100*) | 0.7 | 45.5 | 195 | 32 | не крафтится; ивент обновления 1.18.12 (29.01.2022) | [Guandao](https://last-day-on-earth-survival.fandom.com/wiki/Guandao), [Version](https://last-day-on-earth-survival.fandom.com/wiki/Version) |
| Halberd (Алебарда) / Battle axe (Боевой топор) | 65 / 60 | 0.6 | 39 / 36 | 195 / 180 | н/д | крафт из компонентов (Iron blade, Oak shaft…) | [Halberd](https://last-day-on-earth-survival.fandom.com/wiki/Halberd), [Battle axe](https://last-day-on-earth-survival.fandom.com/wiki/Battle_axe) |
| Torch (Факел) | 4 (14*) | 1.1 | 4.4 | 12 (42*) | 100 | квест «SOS Signal» | [Torch](https://last-day-on-earth-survival.fandom.com/wiki/Torch) |
| Slasher (Потрошитель) | 13 (46*) | 0.8 | 10.8 | 39 (138*) | 90 | крафт (Copper Bar, Thermite…) | [Slasher](https://last-day-on-earth-survival.fandom.com/wiki/Slasher) |
| Chainsaw | 40 | 0.9 | 36 | — | н/д | Genesis Collection; бронебойная, бьёт по площади | [Chainsaw](https://last-day-on-earth-survival.fandom.com/wiki/Chainsaw) |

#### Таблица B. Огнестрел, луки и арбалеты, спецоружие (прочность = число выстрелов)
| Оружие (рус.) | Урон | Выстр./с | DPS | Прочность | Получение / примечание | Источник |
|---|---|---|---|---|---|---|
| Zip Gun (Самопал) | 18 | 0.8 | 14.4 | 100 | квест «Safe and Warm» | [Zip Gun](https://last-day-on-earth-survival.fandom.com/wiki/Zip_Gun) |
| Glock 17 (Глок 17) | 20 | 3.3 | 66 | 100 | квест «Lost assistant»; 15 Titanium Bar, 15 Bolts, 8 Spring, 5 Gunpowder, 3 Carbon Composite, 2 Factory Parts | [Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17), [Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints) |
| Dual Berettas (Двойные Беретты) | 25 | 3.3 | 82.5 | н/д | лут | [Dual Berettas](https://last-day-on-earth-survival.fandom.com/wiki/Dual_Berettas) |
| Colt Python | 25 | 1.4 | 35 | 100 | награда Specialist за 3-й уровень репутации | [Colt Python](https://last-day-on-earth-survival.fandom.com/wiki/Colt_Python), [Specialist](https://last-day-on-earth-survival.fandom.com/wiki/Specialist) |
| Mini Uzi (Мини Узи) | 8 | 8.3 | 66.4 | 200 | лут | [Mini Uzi](https://last-day-on-earth-survival.fandom.com/wiki/Mini_Uzi) |
| MP5K (МП5К) | 8 | 10 | 80 | н/д | лут | [MP5K](https://last-day-on-earth-survival.fandom.com/wiki/MP5K) |
| M16 (М16) | 12 | 8.3 | 99.6 | 170 | квест «Got connection» | [M16](https://last-day-on-earth-survival.fandom.com/wiki/M16) |
| AK-47 (АК-47) | 15 | 8.3 | 124.5 | 170 | не крафтится; Bunker Alfa (этажи 2–4, ящики за купоны), ящики Blackport PD, слот-машина, ИИ-выжившие (18% в красных зонах) | [AK-47](https://last-day-on-earth-survival.fandom.com/wiki/AK-47) |
| FN SCAR | 18 | 8.3 | 149.4 | 170 | награда Specialist за 9-й уровень репутации | [FN SCAR](https://last-day-on-earth-survival.fandom.com/wiki/FN_SCAR), [Specialist](https://last-day-on-earth-survival.fandom.com/wiki/Specialist) |
| HK416 | 11 | 7.1 | 78.1 | н/д | добавлен в 1.14.5 (25.10.2019) | [HK416](https://last-day-on-earth-survival.fandom.com/wiki/HK416), [Version](https://last-day-on-earth-survival.fandom.com/wiki/Version) |
| The Equalizer (Уравнитель) | 15 | 8.3 | 124.5 | 170 | квест «Settle in the bogs» (болотный регион) | [The Equalizer](https://last-day-on-earth-survival.fandom.com/wiki/The_Equalizer), [Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints) |
| Winchester (Винчестер) | 21 | 0.9 | 18.9 | 30 | лут | [Winchester](https://last-day-on-earth-survival.fandom.com/wiki/Winchester) |
| Shotgun (Дробовик) | 70 | 0.9 | 63 | 40 | Weapon Crate у торговца, Bunker Alfa, красные зоны, паки | [Shotgun](https://last-day-on-earth-survival.fandom.com/wiki/Shotgun) |
| Hunter Rifle | 55 | 1.0 | 55 | 60 | ремонту не подлежит | [Hunter Rifle](https://last-day-on-earth-survival.fandom.com/wiki/Hunter_Rifle), [Repair Station](https://last-day-on-earth-survival.fandom.com/wiki/Repair_Station) |
| VSS Vintorez (ВСС Винторез) | 50 | 2.0 | 100 | 60 | лут, награды сезонов | [VSS Vintorez](https://last-day-on-earth-survival.fandom.com/wiki/VSS_Vintorez) |
| The Dragunov (СВД) | 130 | 1.0 | 130 | 36 | в патчноуте 1.20.9 (16.08.2023) названа «новым оружием» с чертежами. Но страница Weapon Parts упоминает рецепт The Dragunov ещё до 1.9 (2018), так что это, видимо, возвращение или переработка; исторически рецепт открывался со 130-го уровня | [The Dragunov](https://last-day-on-earth-survival.fandom.com/wiki/The_Dragunov), [Version](https://last-day-on-earth-survival.fandom.com/wiki/Version) |
| Ultimatum (Ультиматум) | 110 | 0.7 | 77 | 28 | квест «Into the Unknown» | [Ultimatum](https://last-day-on-earth-survival.fandom.com/wiki/Ultimatum) |
| Minigun (Миниган) | 22 | 8.3 | 182.6 | 160 | тяжёлое оружие | [Minigun](https://last-day-on-earth-survival.fandom.com/wiki/Minigun) |
| Milkor MGL (Гранатомёт М32) | 200 | 1.1 | 220 | 16 | награда Specialist за 15-й уровень репутации | [Milkor MGL](https://last-day-on-earth-survival.fandom.com/wiki/Milkor_MGL) |
| Neutralizer (Миротворец) | 30 | 2.0 | 60 | 100 | квест «Laboratory» | [Neutralizer](https://last-day-on-earth-survival.fandom.com/wiki/Neutralizer) |
| Protector (Защитник) | 65 | 0.9 | 58.5 | 40 | Genesis Collection | [Protector](https://last-day-on-earth-survival.fandom.com/wiki/Protector) |
| Resonator (Резонатор) | 14 (10*) | 8.6 (0.8*) | 120.4 | 200* | Genesis Collection; вторые значения со «*» взяты из инфобокса, их смысл вики не поясняет | [Resonator](https://last-day-on-earth-survival.fandom.com/wiki/Resonator) |
| Flamethrower (Огнемёт) | 2 | 8.3 | 16.6 | ~160 | тяжёлое; огонь, «пробивает лёд»; Северный регион | [Flamethrower](https://last-day-on-earth-survival.fandom.com/wiki/Flamethrower) |
| Scorcher (Выжигатель) | 11 (38 по ледяной броне) | 2.0 | 22 | 70 | Frost Penetration ×3.5 + огненный DoT; Северный регион | [Scorcher](https://last-day-on-earth-survival.fandom.com/wiki/Scorcher) |
| Apocalypse Breath (Дыхание апокалипсиса) | 10 + огненный DoT 2×5 | 3.3 | ~40–50 | ~150 | чертёж из Genesis Collection (1.30.1) | [Apocalypse Breath](https://last-day-on-earth-survival.fandom.com/wiki/Apocalypse_Breath) |
| Anti-Spore Pistol / Rifle / Sniper Rifle (Антиспоровый пистолет / винтовка / снайперская винтовка) | 8 / 10 / 16 (40 / 50 / 80 по спорам) | 1.1 / 2.0 / 1.0 | — | 60 / 88 / 79 | квесты споровой ветки; добавлены в 1.35.0 (10.05.2025) | [Anti-Spore Rifle](https://last-day-on-earth-survival.fandom.com/wiki/Anti-Spore_Rifle), [Anti-Spore Pistol](https://last-day-on-earth-survival.fandom.com/wiki/Anti-Spore_Pistol), [Anti-Spore Sniper Rifle](https://last-day-on-earth-survival.fandom.com/wiki/Anti-Spore_Sniper_Rifle), [Version](https://last-day-on-earth-survival.fandom.com/wiki/Version) |
| Spore Destroyer (Уничтожитель спор) | 50 (250*) | 0.7 | 35 (175*) | 20 | гранатомёт, пробивает споровую броню; Genesis Collection | [Spore Destroyer](https://last-day-on-earth-survival.fandom.com/wiki/Spore_Destroyer) |
| Dissolver (Распылитель) | 3 | 8.3 | 24.9 | н/д | тяжёлое; конус 10°, урон спорами | [Dissolver](https://last-day-on-earth-survival.fandom.com/wiki/Dissolver) |
| Bow (Лук) | 8–20 | 0.6–1.0 | 4.8–12 | 50 | квест «Exploring the Grounds»; почти бесшумен | [Bow](https://last-day-on-earth-survival.fandom.com/wiki/Bow) |
| Crossbow (Арбалет) | 70 | 0.6 | 42 | 35 | крафт / награды сезонов | [Crossbow](https://last-day-on-earth-survival.fandom.com/wiki/Crossbow) |
| Makeshift crossbow (Самодельный арбалет) | 50 (одиночный) / 27 (мульти) | 0.6 / 0.7 | 30 / 18.9 | 35 | квест «Self Defense» | [Makeshift crossbow](https://last-day-on-earth-survival.fandom.com/wiki/Makeshift_crossbow) |
| Harpoon (Гарпун) | 60 | 0.9 | 54 | 32 | лут | [Harpoon](https://last-day-on-earth-survival.fandom.com/wiki/Harpoon) |
| Flare Gun (Ракетница) | 10 (35*) | 1.0 | 10 | 32 | квест «Northern People» (крафт с 1.30.1) | [Flare Gun](https://last-day-on-earth-survival.fandom.com/wiki/Flare_Gun) |

#### Метательное оружие, мины, ловушки, турели
- Grenade (Граната): 200 урона. Добавлена в 1.11.6 (19.02.2019). Лежит в запертых сундуках, для которых нужен навык Burglar, на нижних этажах бункеров, в паках магазина — [EN: Grenade](https://last-day-on-earth-survival.fandom.com/wiki/Grenade), [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Molotov Cocktail (Коктейль Молотова): урон 5 (18*). Рецепт открывает глава «North» — квест «Safe and Warm» (1 Strong alcohol, 2 Thermite, 4 Piece of Wool) — [EN: Molotov Cocktail](https://last-day-on-earth-survival.fandom.com/wiki/Molotov_Cocktail), [EN: Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints). Противоречие по дате: страница предмета пишет «введён в 1.30.1» (02.12.2024), а патчноут 1.20.16 (20.12.2023) уже упоминает Molotov и Scorcher. Возможно, сначала это было ивентовое оружие, а потом крафтовое в Северном регионе — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Land Mine (Мина): ставится из кармана и взводится 3 с. Срабатывает от любого, кто на неё наступит, включая самого игрока: 400 урона в небольшом радиусе. Рецепт — квест «Storehouse» — [EN: Land Mine](https://last-day-on-earth-survival.fandom.com/wiki/Land_Mine)
- Bear Trap (Капкан): по RU-вики полезен в основном на ивенте «Hunter's Instinct» для засад на животных. Раньше его можно было ставить дома для защиты, теперь только вне дома. Рецепт: 5 Iron Bar, 5 Bolts, 15 Scrap Metal; открывается квестом «Морпех зовёт» в главе «Мощный выстрел» (Powershot) — [RU: Капкан](https://last-day-on-earth-survival.fandom.com/ru/wiki/Капкан)
- Spike Trap: 10 урона за касание. Ставится только на землю, до 80 штук. Нужна в основном против ежедневной «Орды» (The Horde), против рейдеров-игроков слаба — [EN: Spike Trap](https://last-day-on-earth-survival.fandom.com/wiki/Spike_Trap), [EN: The Horde](https://last-day-on-earth-survival.fandom.com/wiki/The_Horde)
- Portable Turret T-I: разворачивается из кармана за 3 с и сама стреляет по ближайшим врагам. На локации может стоять не больше 3 турелей. Каждый выстрел тратит её HP, а ещё она отвлекает зомби на себя. Её можно забрать домой и использовать снова. Чертёж — в Genesis Collection. «Портативные турели» вошли в обновление 1.51.1 (13.08.2026) — [EN: Portable Turret T-I](https://last-day-on-earth-survival.fandom.com/wiki/Portable_Turret_T-I), [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Вражеские турели в бункерах Alfa и Bravo простреливают 360°. Heavy Turret бьёт дальше, а если цель долго остаётся в зоне, выпускает гранаты как Milkor MGL — [EN: Turret](https://last-day-on-earth-survival.fandom.com/wiki/Turret)

#### Особые механики стрельбы и площадного урона
- «Снайперский выстрел» (активное умение мода Sight X8 на M16): урон = базовый × (2 + расстояние до цели в «юнитах»); 1 клетка строительной сетки = 20 юнитов. Пример: M16 с уроном 15 на максимальной дистанции наносит 15 × (2 + 2,9) ≈ 74 — [EN: Sniper shot](https://last-day-on-earth-survival.fandom.com/wiki/Sniper_shot)
- Активное умение мода Grenade Launcher на AK-47 бьёт по площади на 100 урона и может ранить самого стрелка. Каждый такой выстрел снимает 15 прочности, даже если граната никого не задела — [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications), [EN: AK-47](https://last-day-on-earth-survival.fandom.com/wiki/AK-47)

#### Типы урона и «пробитие» (2021–2026)
- В 1.18.3 (12.07.2021) в Лаборатории появились бронированные зомби (hard mode) — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Оружие Северного региона (1.30.1, 02.12.2024) рассчитано на ледяную броню врагов. У Scorcher модификатор «Frost Penetration ×3.5» поднимает урон с 11 до 38. Flamethrower помечен как «Ice Penetration Weapon» — [EN: Scorcher](https://last-day-on-earth-survival.fandom.com/wiki/Scorcher), [EN: Flamethrower](https://last-day-on-earth-survival.fandom.com/wiki/Flamethrower)
- Споровая ветка (1.35.0, 10.05.2025) принесла «спороброню»: антиспоровое оружие наносит ×5 урона спорам, Spore Destroyer пробивает споровую броню, Dissolver бьёт спорами — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version), [EN: Anti-Spore Rifle](https://last-day-on-earth-survival.fandom.com/wiki/Anti-Spore_Rifle), [EN: Spore Destroyer](https://last-day-on-earth-survival.fandom.com/wiki/Spore_Destroyer)
- Chainsaw (обновление 1.51) — гибрид инструмента и тяжёлого холодного оружия. Пилит Ash Trees, бьёт по площади и пробивает броню, то есть годится против бронированных зомби — [EN: Chainsaw](https://last-day-on-earth-survival.fandom.com/wiki/Chainsaw)

#### Способы получения оружия
- Рецепты (Blueprints) сейчас открываются квестами Survivor's Path или покупаются в Genesis Collection. С самого начала доступны только Hatchet, Pickaxe, Basic Backpack и Small Box — [EN: Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints)
- Какой квест Survivor's Path открывает какое оружие (по таблице вики):
  - «Resource collecting» → Spear;
  - «Home Improvement» → Makeshift Bat и Bandages;
  - «Exploring the Grounds» → Bow;
  - «Self Defense» → Makeshift crossbow;
  - «Gunsmith's House» → Cleaver;
  - «Limestone Cliffs» → Iron Hatchet и Iron Pickaxe;
  - «New Territories» → Metal Pipe;
  - «First Aid» → Machete и усиленная одежда;
  - «Bunker Alfa» → Crowbar;
  - «Chopper» → Skull Crusher;
  - «Northern Watchtower» → Saw Blade Mace и Tactical-сет;
  - «Safe and Warm» → Zip Gun и Molotov;
  - «Lost assistant» → Glock 17;
  - «Got connection» → M16;
  - «Storehouse» → Land Mine и Kevlar-сет;
  - «Intruders» → C-4;
  - «Laboratory» → Neutralizer и Hazmat;
  - «Into the Unknown» → Ultimatum и CBRN.
  
  В Genesis Collection покупаются Chainsaw, Protector, Resonator, Portable Turret T-I, Spore Destroyer и Dissolver — [EN: Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints)
- Лут. Glock 17 встречается в ящиках Blackport PD, Weapon Crate, ящиках жёлтых и красных зон, у торговца (Dealer), в Airdrop, на месте крушения самолёта, у ИИ-выживших, на базах NPC, в Bunker Alfa, на Rest Stop и в Motel — [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17). Machete выпадает из Airdrop, Weapon Crate и ящика Lieutenant в Blackport PD, продаётся в паках магазина и даётся на ивенте Military Camp — [EN: Machete](https://last-day-on-earth-survival.fandom.com/wiki/Machete)
- Награды за репутацию у Specialist (Bunker Alfa, hard mode): 3-й уровень — Colt Python, 6-й — Extended Magazine для Glock, 9-й — FN SCAR, 12-й — самодельный глушитель для AK-47, 15-й — Milkor MGL. На остальных уровнях выдаётся дискета с координатами особой локации — [EN: Specialist](https://last-day-on-earth-survival.fandom.com/wiki/Specialist)
- Сезоны (батл-пасс). Season 100 шёл 03–23.11.2026: на 1-м уровне давали модифицированный VSS Vintorez, на 7-м — Colt Python, на 17-м — Crossbow, на 19-м — 2 Weapon mod blueprint, на 21-м — модифицированный AK-47 — [EN: Season 100](https://last-day-on-earth-survival.fandom.com/wiki/Season_100)
- Weapon Rack появилась в 1.43.0 (15.12.2025): 3 секции по 20 слотов, в каждой секции один вид оружия. Первая стойка приходит с Glock 17, Machete и Skull Crusher внутри — [EN: Weapon Rack](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Rack), [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Разбор оружия на Recycler. Glock 17 за 1 час превращается в Spring, Factory Parts, Carbon Composite и «Blueprint for Glock» (чертёж мода). Machete за 10 мин даёт Scrap Metal, Leather и Pine Plank — [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17), [EN: Machete](https://last-day-on-earth-survival.fandom.com/wiki/Machete)

#### Прочность, поломка, ремонт
- Repair Station (Ремонтный верстак) чинит предмет двумя способами. Можно «скормить» ему такой же предмет — проценты складываются: Machete с 35% + Machete с 20% = 55%. Можно чинить двумя видами ресурсов из рецепта. Способы разрешено совмещать. Ремонт идёт несколько минут, всё это время предмет заблокирован; ускорить можно за монеты. Моды при ремонте сохраняются. Оружие с ивентовыми модами (Hunter's Instinct, 5.56 Incendiary Ammo) не чинится, как и Hunter Rifle и Snorkel Mask — [EN: Repair Station](https://last-day-on-earth-survival.fandom.com/wiki/Repair_Station)
- Чертёж Repair Station: 3600 Infected Genome в Genesis Collection плюс 10 убийств Borealis. Материалы: 6 Steel Plate, 10 Oak Plank, 20 Wiring, 10 Rubber, 10 Bolts, 10 Scrap Metal. Рецепт менялся в 1.17.6; новый рецепт и облик — в 1.30.1, где «ремонтный верстак» указан в патчноутах — [EN: Repair Station](https://last-day-on-earth-survival.fandom.com/wiki/Repair_Station), [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Сколько процентов прочности восстанавливает одна единица ресурса (по RU-вики):
  - Hatchet и Pickaxe: Pine Log — 25%, Limestone — 25%;
  - Spear: Pine Log — 20%, Rope — 14%;
  - Makeshift Bat: Duct Tape — 9%, Pine Plank — 7%;
  - Guitar: Aluminium Wire — 20%, Pine Plank — 11%;
  - Bow: Adhesive — 9%, Duct Tape — 7%;
  - Milkor MGL: Factory Parts — 6%, Gun Oil — 4%;
  - Neutralizer и Ultimatum: Titanium Bar — 10%, Carbon — 5%.
  
  По мнению автора RU-вики, станок «особо того не стоит» из-за дорогого ремонта — [RU: Ремонтный верстак](https://last-day-on-earth-survival.fandom.com/ru/wiki/Ремонтный_верстак)
- Промежуточные детали делает Workbench (Верстак): 1 Iron Bar → 1 Iron Plate (20 мин), 2 Aluminium Bar → 1 Aluminium Plate (1 ч), 1 Iron Plate → 2 Nails (4 мин), 1 Aluminium Plate → 2 Bolts (10 мин), 1 Steel Bar → 1 Steel Plate (1 ч 30 мин) — [EN: Workbench](https://last-day-on-earth-survival.fandom.com/wiki/Workbench)

#### «Патроны» и боеприпасы
- Расходуемых патронов как отдельного предмета нет: прочность огнестрела равна числу выстрелов (Glock 17 — 100 выстрелов), пустой выстрел прочность не тратит — [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17), [EN: Bow](https://last-day-on-earth-survival.fandom.com/wiki/Bow)
- Особые боеприпасы существуют только как модификации. Ивентовый мод «5.56 Incendiary Ammo» упомянут как неремонтопригодный — [EN: Repair Station](https://last-day-on-earth-survival.fandom.com/wiki/Repair_Station). В 1.20.16 (20.12.2023) вышли «оружие с зажигательными боеприпасами», Scorcher и Molotov — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version). В 1.53.0 (27.10.2026) — моды Occult Blade, Occult Bullet и Occult Shell — [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0)
- Порох (Gunpowder) — материал крафта, а не боезапас: 5 штук на Glock 17, 5 на M16 — [EN: Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints)
- История:
  - До версии 1.9 существовали фиксированные «обвесы» (Attachment): Collimator Sight давал дальность, Laser Sight — +20% урона, Silencer снижал шум, Extended Magazine давал +20% прочности. В 1.9 их убрали — [EN: Attachment](https://last-day-on-earth-survival.fandom.com/wiki/Attachment).
  - Ресурс Weapon Parts (с зомби и из контейнеров Bunker Alfa, с баз NPC, из Recycler) шёл на крафт и доработку огнестрела. В 1.9 его заменила Spring — [EN: Weapon Parts](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Parts)

#### Модификации (Gunsmith Bench / Стол оружейника)
- В 1.9 (06.07.2018) появилась кастомизация оружия: Gunsmith Bench научился модифицировать любое оружие, а чертежи модов стали находить в бункере, Airdrop, красных локациях и при разборе огнестрела — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Как устроен стол:
  - На большом столе моды ставят, снимают и смотрят характеристики, на малом — крафтят.
  - Готовый мод можно ставить и снимать бесплатно сколько угодно раз. Но если снять мод, рецепт которого не изучен, это необратимо.
  - Чертёж самого стола игрок находит по ходу главы Survivor's Path «Powershot».
  
  [EN: Gunsmith Bench](https://last-day-on-earth-survival.fandom.com/wiki/Gunsmith_Bench)
- Рецепт стола несколько раз менялся. По RU-вики он открывался на 34-м уровне и стоил 15 Pine Plank, 25 Iron Bar, 20 Rubber Parts, 10 Aluminium Bar, 20 Nails — [RU: Стол оружейника](https://last-day-on-earth-survival.fandom.com/ru/wiki/Стол_оружейника). По EN-вики: 20 Pine Plank, 10 Iron Bar, 10 Rubber Parts, 5 Adhesive, 10 Bolts, 2 Small Box — [EN: Gunsmith Bench](https://last-day-on-earth-survival.fandom.com/wiki/Gunsmith_Bench). Рецепт меняли также в 1.22.0 (13.03.2024) и в 1.53.0 (27.10.2026) — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version), [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0)
- Слоты и число модов: Glock 17 — 5 слотов, 17 модов (9 обычных, 4 редких, 2 крайне редких, 2 с активными умениями). Mini Uzi — 5 слотов, 20 модов. Shotgun — 5/16. M16 — 4/14. AK-47 — 5/19. FN SCAR — 4/18. Spear — 4/13. Bow — 4/14. Makeshift Bat — 2/7. Machete — 3/11 — [RU: Стол оружейника](https://last-day-on-earth-survival.fandom.com/ru/wiki/Стол_оружейника). На 26.06.2020 в игре было 235 модов, из них 226 доступных — [RU: Оружейные модификации](https://last-day-on-earth-survival.fandom.com/ru/wiki/Оружейные_модификации)
- Слоты Glock 17 по типам: Magazine, Sight, Muzzle, Shutter, Underbarrel. Редкость модов: Common, Rare, Extremely Rare. Моды меняют урон, шанс и урон крита, скорость, прочность, шум, дальность и стабильность — [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications)
- Сколько даёт один «+»:
  - урон — ±5% от базового (у Glock ±2,5%; у Baseball Bat, Cleaver, Makeshift Bat, Spear и Mini Uzi ±10%);
  - урон крита — ±15% от базового урона; базовый урон крита равен +50% от базового урона;
  - скорость — ±5%;
  - прочность — у огнестрела ±1–2% от базовой, у холодного ±1–2 удара;
  - шанс крита — точного значения нет, оценка ≈ ±5%: при 9 плюсах крит срабатывает примерно на каждый второй выстрел.
  
  [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications)
- Примеры модов для Glock 17:
  - Silencer (Extremely Rare): шанс крита ++, урон крита ++, шум −−, дальность −. Стоимость: 20 Aluminium Plate, 10 Steel Plate, 20 Gun Oil, 60 Spring, 14 Factory Parts, 8 Carbon Composite.
  - Muzzle Brake (Common): урон 20→21, прочность −3, шум +.
  
  Моды-«компенсаторы» и затворы почти всегда добавляют шум — [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications)
- Пресеты:
  - С 1.11.4 (21.01.2019) появились моды с активными умениями и пресеты сборок, которые применяются одной кнопкой — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version).
  - Крафтовое оружие с сохранённым пресетом сразу выходит модифицированным — [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications)
- Активные умения модов (время до срабатывания; перезарядка; расход прочности; эффект):
  - Makeshift Bat «Facebreaker» — 0,8 с; 8 с; 2 ед.; отбрасывание и оглушение на 1,5 с.
  - Baseball Bat «Slugger with thorns» — 0,7 с; 11 с; 2 ед.; 1,5× урона и кровотечение +25 (5 тиков за 6 с).
  - Machete «Gut hook blade» — 0,4 с; 7 с; 2 ед.; скорость атаки врага −20% на 5 с.
  - Saw Blade Mace «Engine» — 0,8–1 с; 14 с; 1 ед.; 3 удара по 70%.
  - Bow «Composite string» — 1 с; 10 с; 2 ед.; 21–35 урона, чем ближе цель, тем больше.
  - Zip Gun «improved revolver» — 0,4–0,7 с; 11 с; 4 ед.; два быстрых выстрела.
  - Glock 17 «Close red dot sight» — 0,1 с; 15 с; 3 ед.; отбрасывание и оглушение на 1,5 с.
  - Glock 17 «Red dot on mount» — 0,1 с; 12 с; 2 ед.; замедление врага на 50% на 4 с.
  - M16 «Sight X4» — 0,5 с; 13 с; 2 ед.; замедление на 50%.
  - M16 «Sight X8» — 0,6 с; 15 с; 2 ед.; 30–69 урона, чем дальше цель, тем больше.
  - AK-47 «Knife» — 0,4 с; 6 с; 2 ед.; удар ножом в ближнем бою, игнорирует броню.
  - AK-47 «Grenade Launcher» — 0,5 с; 39 с; 15 ед.; 100 урона по площади.
  - FN SCAR «Atpial 2» — 0,6 с; 9 с; 3 ед.; 2× урона, пробивает всех врагов на линии.
  - VSS «Atpial 2» — 0,6 с; 11 с; 2 ед.; гарантированный крит.
  - Shotgun «Heavy Barrel» — 0,4 с; 19 с; 3 ед.; бьёт всех в широкой дуге.
  
  Все активные умения, кроме гранатомёта, могут критовать — [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications)
- Источники чертежей модов: награды сезонов, Recycler (разбор AK-47, Glock 17, FN SCAR, M16, Shotgun, VSS, Zip Gun), локация по координатам с дискеты, обмен у Specialist. При обмене обычный чертёж засчитывается как 10%, редкий — 50%, крайне редкий — 200%; за каждые 100% выдаётся новый чертёж. Предмет «Weapon mod blueprint» со случайным модом для конкретного оружия существует с 1.43.0 — [EN: Weapon mod blueprint](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_mod_blueprint), [EN: Specialist](https://last-day-on-earth-survival.fandom.com/wiki/Specialist)

#### Скорость убийства (иллюстрация из гайда вики, значения ранних версий)
- Fast Biter (80 HP):
  - Machete — 3 удара за 2,31 с;
  - AK-47 — 6 выстрелов за 0,72 с;
  - Shotgun — 2 выстрела;
  - Fists — 14 ударов за 7,78 с.
- Frenzied Giant (500 HP):
  - AK-47 — 34 выстрела за 4,1 с;
  - Machete — 17 ударов за 13 с;
  - Fists — 84 удара за 46,7 с.
- Saw Blade Mace, Skull Crusher, Shotgun и VSS убивают Roaming Zombie и Grey Wolf с одного удара — [EN: Weapon Interactions](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Interactions)

### Inferences
- «Прочность = патроны» — главное упрощение LDoE. Одна шкала одновременно задаёт износ и боезапас, поэтому отдельная экономика патронов не нужна. Огнестрел становится дорогим одноразовым ресурсом, который берегут для опасных мест. Отсюда совет вики не стрелять в зелёных и жёлтых зонах и беречь огнестрел, а гигантов бить через «трюк со стеной».
- Тиры хорошо видны по DPS:
  - самоделки — 6–15;
  - кованое железо — 20–40;
  - редкое холодное — 40–45;
  - пистолеты — 35–80;
  - автоматы — 100–180;
  - тяжёлое и гранатомёты — до 220, но с малой прочностью (Milkor — 16 выстрелов).
  
  Медленное тяжёлое холодное (скорость 0,7, урон 45–65) выгодно для скрытности: ×3 к первому удару убивает обычного зомби сразу.
- Моды дают долгую прогрессию без новых предметов: «плюсики» к характеристикам, редкость и активные умения с перезарядкой и ценой в прочности. Плюс за шум (компенсатор) против минуса за шум (глушитель) делает стелс и шум частью сборки.
- Совет для фермерской игры друзей: связка «ферма → еда → баффы к бою» уже есть в LDoE (см. раздел 4) и хорошо переносится. Ещё переносимы ремонт оружия «таким же предметом или ресурсами рецепта» и типизированное пробитие под биомы: огонь против льда, «антидот» против спор.

### Gaps
- Базовые шансы крита, стабильность и дальность в числах вики не приводит: дальность описана только сравнительно.
- Характеристики в инфобоксах частично из версий до 2023 г. Ребалансы 2024–2026 могли их изменить. Конкретное «региональное оружие» из 1.51.1 (13.08.2026) в собранных страницах не описано.
- Не удалось проверить встречавшиеся в поисковой выдаче упоминания о «нехватке патронов» в сторонних гайдах. Вики описывает огнестрел без расходуемых патронов.

## 2. Броня и снаряжение: слоты, защита, прочность, рюкзаки и предметы, влияющие на вместимость

### Takeaway
Броня занимает четыре слота: голова, торс, ноги, обувь. Обувь отвечает за скорость бега. Защита суммируется в «очки брони», а снижение урона считается по формуле с убывающей отдачей: DR = A / (A + 50/3). Броня изнашивается от полученных ударов (обычно 150 единиц прочности, у Reinforced — 180). Специальные сеты защищают от холода, радиации и спор. Рюкзак отдельным слотом расширяет инвентарь: 10 карманов + 5/10/15 слотов.

### Cited Findings
- Слоты брони: Head, Torso, Legs, Feet. Броня не стакается, работает только в своём слоте и меняет внешний вид персонажа. Прочность тратится, когда персонаж получает удары — [EN: Armor and Armor Points](https://last-day-on-earth-survival.fandom.com/wiki/Armor_and_Armor_Points)
- Снижение урона = A / (A + 50/3), где A — сумма очков брони. Получаемый урон округляется до целого. По той же формуле вики оценивает броню врагов — [EN: Armor and Armor Points](https://last-day-on-earth-survival.fandom.com/wiki/Armor_and_Armor_Points)
- Сеты (сумма брони → снижение урона):
  - Normal Clothes — 8 → 32,4%;
  - Hazmat — 10 → 37,5%;
  - Reinforced Normal — 12 → 41,9%;
  - Thick / Fur — 16 → 49%;
  - Reinforced Thick — 20 → 54,6%;
  - Ghillie — 23 → 58%;
  - Tactical — 24 → 59%;
  - SWAT — 32 → 65,8%;
  - Kevlar — 38 → 69,5%;
  - Assault — 52 → 75,7% (не подтверждено).
  
  [EN: Armor and Armor Points](https://last-day-on-earth-survival.fandom.com/wiki/Armor_and_Armor_Points)
- Что доходит до персонажа: удар в 100 урона даёт 45 в Reinforced, 41 в Tactical, 34 в SWAT, 30 в Kevlar. Удар в 200 даёт соответственно 91, 82, 68 и 61 — [EN: Damage](https://last-day-on-earth-survival.fandom.com/wiki/Damage)
- Отдельные предметы (защита; скорость обуви; прочность):
  - Dad Hat (Бейсболка) — 2; Shirt (Рубашка) — 3; Cargo Pants (Штаны с карманами) — 3; Sneakers (Кеды) — 0 и скорость 41.
  - Beanie — 3; Thick Jacket (Куртка) — 6; Denim Jeans (Джинсы) — 5; Work Boots (Рабочие ботинки) — 2 и скорость 42. Весь сет — 150 прочности.
  - Reinforced Jacket (Усиленная куртка) — 7, прочность 180.
  - Tactical Body Armor (Военный бронежилет) — 8; Tactical Boots (Военные ботинки) — скорость 43.
  - SWAT Body Armor и Trousers — по 10; SWAT Boots (Ботинки спецвойск) — 5 и скорость 44.
  - Kevlar Helmet (Кевларовый шлем) — 8; Kevlar Body Armor (Кевларовый бронежилет) — 12; Kevlar Trousers (Кевларовые штаны) — 12; Kevlar Boots (Кевларовые ботинки) — 6 и скорость 44.
  - Assault Body Armor (Штурмовой бронежилет) — 18–20; Assault Boots (Штурмовые ботинки) — 0 и скорость 46.
  - Motorcycle boots (Мотообувь) — 4 и скорость 40.
  - Gas Mask (Противогаз) — 0 (особая функция).
  
  [EN: Armor and Armor Points](https://last-day-on-earth-survival.fandom.com/wiki/Armor_and_Armor_Points)
- Специальная защита: мех (Fur) даёт постоянную защиту от холода. Hazmat и CBRN (Антирад-, Боевой антирад-) защищают от радиации. Anti-Spore и Enhanced Anti-Spore — от спор — [EN: Status Effects](https://last-day-on-earth-survival.fandom.com/wiki/Status_Effects), [EN: Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints)
- Что игнорирует или разрушает броню:
  - Кровотечение (Bleeding) — «чистый» урон, броня его не снижает: 20/с × 6 = 120 — [EN: Bleeding](https://last-day-on-earth-survival.fandom.com/wiki/Bleeding).
  - Споровое заражение тратит HP и прочность надетой брони — [EN: Status Effects](https://last-day-on-earth-survival.fandom.com/wiki/Status_Effects).
  - Особая атака Ravager «ломает броню» — [EN: Enemies](https://last-day-on-earth-survival.fandom.com/wiki/Enemies)
- Порог «гиганта»: чтобы пережить удар Frenzied Giant (200 урона) со 100 HP, нужно не меньше 17 брони. При 118–120 HP хватает 12 брони — [EN: Armor and Armor Points](https://last-day-on-earth-survival.fandom.com/wiki/Armor_and_Armor_Points)
- Рецепты сетов идут по главам Survivor's Path:
  - «Neighborhood» — базовая одежда;
  - «Recycling» — Thick-сет;
  - «First Aid» — Reinforced;
  - «Northern Watchtower» — Tactical;
  - «SOS Signal» — Fur;
  - «New Home» — SWAT;
  - «Storehouse» — Kevlar;
  - «Laboratory» — Hazmat;
  - «Into the Unknown» — CBRN.
  
  [EN: Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints)
- Рюкзаки: у персонажа 10 «карманов» плюс слоты рюкзака.
  - Basic Backpack (Обычный рюкзак): +5 слотов, стартовый рецепт — 2 Rope + 3 Plant Fiber.
  - Military Backpack (Военный рюкзак): +10, всего 20 слотов.
  - Tactical Backpack (Тактический рюкзак): +15, всего 25 слотов, не крафтится (нужен Tungsten Bar).
  
  [EN: Basic Backpack](https://last-day-on-earth-survival.fandom.com/wiki/Basic_Backpack), [EN: Military Backpack](https://last-day-on-earth-survival.fandom.com/wiki/Military_Backpack), [EN: Tactical Backpack](https://last-day-on-earth-survival.fandom.com/wiki/Tactical_Backpack). По RU-вики Military Backpack крафтится из 10 Thick Fabric, 2 Steel Plate и 15 Rope — [RU: Военный рюкзак](https://last-day-on-earth-survival.fandom.com/ru/wiki/Военный_рюкзак)
- Навык Extra Pocket даёт второй слот быстрого доступа — [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills). Стили рюкзаков (Backpack styles) — десятки косметических скинов — [EN: Backpack styles](https://last-day-on-earth-survival.fandom.com/wiki/Backpack_styles)
- История брони:
  - В одном из ранних патчей прочность всей брони подняли (по замерам примерно на 30%).
  - 1.8.6 (08.06.2018): Power Armor в Sector 7 стала получать повреждения; чинят её модулем Gas Burner.
  - 1.14.3 (27.09.2019): появилась кевларовая броня.
  - 1.14.5 (25.10.2019): в Sector 7 увеличили прочность брони и оружия.
  - 1.19 (23.05.2022): первый улучшаемый наряд, который добавляет навыки.
  
  [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Противоречие: гайд BlueStacks (2018) утверждает, что 8 очков защиты снижают урон примерно на 8%, а последний сет — на 48%. Формула и таблица урона вики дают для 8 очков ≈32% — [BlueStacks](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html); против [EN: Armor and Armor Points](https://last-day-on-earth-survival.fandom.com/wiki/Armor_and_Armor_Points), [EN: Damage](https://last-day-on-earth-survival.fandom.com/wiki/Damage)

### Inferences
- Формула A/(A+k) с k = 16,7 — простой способ получить убывающую отдачу: первые очки брони ценнее последних. Её легко перенести в свою игру.
- Обувь как «слот скорости» (40–46) — тонкий рычаг. Fast Biter бегает со скоростью 43, поэтому в кедах (41) от него не убежать, а в тактических ботинках (43) уже можно уйти. Это делает обувь тактическим выбором, а не просто «ещё броней».
- Специальные сеты (мех, антирад, антиспоры) работают как «ключи» к биомам. Тот же принцип годится и для фермерской игры: например, одежда от холода для зимнего сезона или от болезней для зоны гниения.

### Gaps
- Эффект Ghillie-сета (маскировка) и бонусы «скиловых» нарядов 2022+ в собранных страницах не расписаны.
- Точная прочность новых сетов (CBRN, Raider's Battle, Assault) не указана.

## 3. Боевая механика: управление, прицеливание, скрытность и шум, агро, уклонение, криты; враги и их поведение

### Takeaway
Бой в LDoE — это экшен с видом сверху: виртуальный джойстик и одна кнопка атаки с автонаведением на ближайшую цель в радиусе. В ближнем бою персонаж сам подбегает к врагу, огнестрел стреляет с места. Ручной выбор цели тапом появился только в 1.53.0 (27.10.2026). Глубину бою дают стелс (кнопка «Красться», ×3 со спины), шум (огнестрел привлекает врагов, а в опасных зонах — неубиваемого «Громилу»), уклонение (навыки Roll и Sprint, кайтинг, «трюк со стеной») и разнообразие врагов с отличающимся поведением: медленные, быстрые, плюющиеся, взрывающиеся, бронированные, регенерирующие.

### Cited Findings

#### Управление и прицеливание
- По гайду BlueStacks отдельного боевого режима нет. Атака запускается кнопкой с изображением оружия, прицел наводится автоматически, когда враг в досягаемости. С холодным оружием герой подбегает и бьёт, огнестрел стреляет с места. Частое нажатие не помогает. Автобой возможен, но в нём теряется скрытная атака и привлекаются все враги вокруг — [BlueStacks](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html)
- Auto Mode — стартовое активное умение: персонаж сам собирает ресурсы и убивает врагов — [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- В 1.53.0 (27.10.2026) появился ручной выбор врага тапом; в патчноуте это названо «долгожданной функцией» — [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0)
- В ранних версиях добавили надевание и снятие оружия и брони двойным тапом, а также быструю смену оружия из Quick Slot — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)

#### Скрытность, шум, агро
- Режим Sneaking включается кнопкой в правом нижнем углу (в RU-гайде — «Красться»). В нём персонаж пригибается и может обходить врагов, не привлекая их. Работает только вне поля зрения врага: спереди он всё равно заметит. Открытие сундука поднимает тревогу. Олень не замечает крадущегося даже спереди — [EN: Sneaking](https://last-day-on-earth-survival.fandom.com/wiki/Sneaking), [BlueStacks](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html)
- В 1.17.1 (13.07.2020) появилась «возможность скрытно передвигаться и атаковать» — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version). Навык Quick Step ускоряет движение в режиме скрытности — [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- Чистоплотность (Cleanliness): при «красной» вони скрытность не работает, а враги замечают с большего расстояния. Плевки Toxic Spitter и мочеиспускание резко снижают чистоту; отмыться можно в душе — [EN: Cleanliness](https://last-day-on-earth-survival.fandom.com/wiki/Cleanliness), [EN: Status Effects](https://last-day-on-earth-survival.fandom.com/wiki/Status_Effects). В 1.54.2 (24.11.2026) добавили портативный душ, чтобы мыться вне базы — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Совет на загрузочном экране: огнестрел громкий и может привлечь лишнее внимание — [EN: Loading Screen](https://last-day-on-earth-survival.fandom.com/wiki/Loading_Screen). Лук описан как оружие, которое «помогает не привлекать много внимания» — [EN: Bow](https://last-day-on-earth-survival.fandom.com/wiki/Bow). У модов есть характеристика «Noise»: компенсаторы добавляют шум, глушитель снижает — [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications)
- The Big One (Громила) — босс и «мягкий ограничитель» времени на локации. Сильная тряска экрана означает, что он пришёл и пора уходить. У него почти самое высокое сопротивление урону в игре, бегает он быстрее игрока. Лучшее средство — собака с навыком «Верный друг». Встречается в каменных горах, редко в жёлтых и очень редко в зелёных зонах — [RU: Громила](https://last-day-on-earth-survival.fandom.com/ru/wiki/Громила). По гайду EN-вики (контекст около Beta 1.8.6) он «скорее всего появится», если стрелять из огнестрела без глушителя — [EN: Beginner's Guide](https://last-day-on-earth-survival.fandom.com/wiki/Beginner%27s_Guide)
- В рейдах на базы есть шкала шума: разбить мебель стоит 8 очков шума, при заполнении шкалы приходит The Big One — [EN: Workbench](https://last-day-on-earth-survival.fandom.com/wiki/Workbench), [EN: Honeycomb Base Design](https://last-day-on-earth-survival.fandom.com/wiki/Honeycomb_Base_Design). Навык Quiet Gunner снижает шум от убийств при рейде на 2% за уровень (максимум 10%), навык Careful снижает шум от ломания стен и мебели на 1% за уровень (максимум 10%) — [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)

#### Уклонение, кайтинг, «трюк со стеной», оглушение
- Активные навыки:
  - Roll — во время переката враги не могут нанести урон;
  - Sprint — +10 к скорости на несколько секунд; по старой RU-вики действует около 10 с с откатом около 2 мин;
  - Look Around — отдаляет камеру.
  
  [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills), [RU: Умения](https://last-day-on-earth-survival.fandom.com/ru/wiki/Умения). Навык Nerves of Steel сокращает оглушение на 10% за уровень (максимум 30%) — [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- «Трюк со стеной» (Wall trick) — давний баг, который Kefir! обыгрывает даже в промо как «глупость зомби». Враг пытается ударить через тонкую стену и не идёт в обход, пока игрок не отойдёт далеко. Игрок выскакивает, бьёт между вражескими атаками и прячется обратно. Так можно убить Frenzied Giant одним холодным оружием — [EN: Wall trick](https://last-day-on-earth-survival.fandom.com/wiki/Wall_trick)
- Кайтинг («ударил-отошёл») вики упоминает как навык игроков: в Bunker Alfa удобно водить кругами Exploder, Frozen Bloater и Frenzied Giant. ИИ-противники посложнее сами кайтят и отменяют анимации — [EN: Bunker Alfa](https://last-day-on-earth-survival.fandom.com/wiki/Bunker_Alfa), [EN: Beginner's Guide](https://last-day-on-earth-survival.fandom.com/wiki/Beginner%27s_Guide). Площадные атаки врагов ранят других врагов; в 1.8.1 (11.04.2018) урон зомби друг по другу снизили — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)

#### Криты
- Базовый урон крита — +50% к базовому урону, шанс крита поднимают моды. Скрытный удар — отдельный множитель ×3. Активное умение VSS «Atpial 2» даёт гарантированный крит — [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications), [EN: Sneaking](https://last-day-on-earth-survival.fandom.com/wiki/Sneaking)

#### Скорости движения (игрок против врагов)
- Обувь игрока даёт скорость 40–46: Sneakers 41, Work Boots 42, Tactical Boots 43, SWAT и Kevlar 44, Assault 46 — [EN: Armor and Armor Points](https://last-day-on-earth-survival.fandom.com/wiki/Armor_and_Armor_Points)
- Скорости врагов: Roaming Zombie — 14, Fast Biter — 43, волки — 45–57. Frenzied Giant в hard mode при HP ниже 150 бежит со скоростью 41 — [EN: Enemies](https://last-day-on-earth-survival.fandom.com/wiki/Enemies), [EN: Diseased Wolf](https://last-day-on-earth-survival.fandom.com/wiki/Diseased_Wolf), [EN: Frenzied Giant](https://last-day-on-earth-survival.fandom.com/wiki/Frenzied_Giant)

#### Враги: характеристики и поведение (HP; защита; урон по персонажу без брони; особая атака; XP)
| Враг (рус.) | HP | Защита | Урон | Особенность | XP | Источник |
|---|---|---|---|---|---|---|
| Roaming Zombie (Зомби) | 40 | 0 (15 в hard mode) | 6 | очень медленный (14); RU-вики советует просто убегать и не тратить оружие с уроном >20 | 50 (RU-вики: 40) | [Roaming Zombie](https://last-day-on-earth-survival.fandom.com/wiki/Roaming_Zombie), [RU: Зомби](https://last-day-on-earth-survival.fandom.com/ru/wiki/Зомби) |
| Crowd Zombie | 40 | 0 | 6 | толпа «Орды» раз в 24 ч идёт через базу | 1 (на странице The Horde — 10) | [Crowd Zombie](https://last-day-on-earth-survival.fandom.com/wiki/Crowd_Zombie), [The Horde](https://last-day-on-earth-survival.fandom.com/wiki/The_Horde) |
| Fast Biter (Бегун) | 80 | 0 | 6 | быстрый (43) | 100 | [Fast Biter](https://last-day-on-earth-survival.fandom.com/wiki/Fast_Biter) |
| Crawler (Ползун) | 80 | — | 6 | ползёт быстро (41) | 1 | [Crawler](https://last-day-on-earth-survival.fandom.com/wiki/Crawler) |
| Toxic Spitter (Токсичный зомби) | 80 | 0 | 6 | плевок конусом на 15 урона, «пачкает» (вонь ломает стелс) | — | [Toxic Spitter](https://last-day-on-earth-survival.fandom.com/wiki/Toxic_Spitter) |
| Floater Bloater (Толстяк) | 240 | 0 | 10 | удар по земле по площади на 30 | 250 | [Floater Bloater](https://last-day-on-earth-survival.fandom.com/wiki/Floater_Bloater) |
| Toxic Abomination (Токсичный толстяк) | 300 | 0 | 10 | сотрясение земли по площади на 30 | — | [Toxic Abomination](https://last-day-on-earth-survival.fandom.com/wiki/Toxic_Abomination) |
| Frenzied Giant (Яростный гигант) | 500 | 0 (10 в hard mode) | 200 | убивает с одного удара; в hard mode ускоряется при HP < 300 и < 150 | 400 | [Frenzied Giant](https://last-day-on-earth-survival.fandom.com/wiki/Frenzied_Giant), [RU: Яростный гигант](https://last-day-on-earth-survival.fandom.com/ru/wiki/Яростный_гигант) |
| Riot Zombie (Штурмовик) | 150 | 24 | 20–30 | толчок щитом на 25 | — | [Riot Zombie](https://last-day-on-earth-survival.fandom.com/wiki/Riot_Zombie) |
| Explosive Zombie (Сапёр) | 100–150 | 24 | 6–30 | взрыв на 400 | 100 | [Explosive Zombie](https://last-day-on-earth-survival.fandom.com/wiki/Explosive_Zombie) |
| Exploder | 300 | 20 | 45 | взрыв на 300 (hard mode Bunker Alfa) | 300 | [Exploder](https://last-day-on-earth-survival.fandom.com/wiki/Exploder) |
| Numb Zombie | 120 | 10 | 12 | лечится на 12 HP за каждый удар | — | [Numb Zombie](https://last-day-on-earth-survival.fandom.com/wiki/Numb_Zombie) |
| Frozen Bloater (Замерзший толстяк) | 300 | 10 | 15/30/50 | лечится, нанося урон | 250 | [Frozen Bloater](https://last-day-on-earth-survival.fandom.com/wiki/Frozen_Bloater) |
| Juggernaut | 200 | 30 | 30 | регенерирует при попаданиях по игроку | — | [Juggernaut](https://last-day-on-earth-survival.fandom.com/wiki/Juggernaut) |
| Brawler (Бугай) | 240 | 0 | 30 | крик по кругу | 100 | [Brawler](https://last-day-on-earth-survival.fandom.com/wiki/Brawler) |
| The Blind One (Слепой охотник) | 1000 | 150 в обычной стойке (−90% урона), 30 в оглушении | 50 | смертельная особая атака; hard mode Bunker Alfa | — | [The Blind One](https://last-day-on-earth-survival.fandom.com/wiki/The_Blind_One) |
| Witch (Ведьма) | 2000 | 10 | 30 | двойной взмах 70, удар по земле 65, призыв подкрепления | — | [Witch](https://last-day-on-earth-survival.fandom.com/wiki/Witch) |
| Ravager (Разоритель) | 500 (в таблице Enemies — 2000) | 0 | 20 | Gore Spit на 80, «ломает броню» | — | [Ravager](https://last-day-on-earth-survival.fandom.com/wiki/Ravager), [Enemies](https://last-day-on-earth-survival.fandom.com/wiki/Enemies) |
| Doctor Dread (Доктор Дредд), босс | 1000 | 15 | 200 | рёв по площади на 71 | 5000 | [Doctor Dread](https://last-day-on-earth-survival.fandom.com/wiki/Doctor_Dread) |
| Grey Wolf (Серый волк) | 40 | 0 | 4 | очень быстрый | — | [Grey Wolf](https://last-day-on-earth-survival.fandom.com/wiki/Grey_Wolf) |
| Rabid Wolf (Бешеный волк) | 60 | 0 | 8 | очень быстрый | — | [Rabid Wolf](https://last-day-on-earth-survival.fandom.com/wiki/Rabid_Wolf) |
| Diseased Wolf (Больной волк) | 100 | 0 | 30 | скорость 57 | 100 | [Diseased Wolf](https://last-day-on-earth-survival.fandom.com/wiki/Diseased_Wolf) |
| Bear | 150 (в таблице Enemies — «400?») | 0 | 20 | отбрасывание | — | [Bear](https://last-day-on-earth-survival.fandom.com/wiki/Bear) |
| Boar (Кабан) | 150 | 17 (0 в оглушении) | 15 | таран на 24 | — | [Boar](https://last-day-on-earth-survival.fandom.com/wiki/Boar) |
| Deer (Олень) / Fox (Лиса) / Wild Turkey (Дикая индейка) | 25 / 80 / 35 | — | не атакуют | убегают; олень не замечает крадущегося | 10 / 10 / — | [Deer](https://last-day-on-earth-survival.fandom.com/wiki/Deer), [Fox](https://last-day-on-earth-survival.fandom.com/wiki/Fox), [Wild Turkey](https://last-day-on-earth-survival.fandom.com/wiki/Wild_Turkey) |

- ИИ-выживший (AI Survivor) с версии 1.8 ведёт себя как игрок: атакует, охотится, убивает зомби, собирает ресурсы, убегает раненым и может лечиться. На мини-карте отображается быстрой красной меткой. Сложность и лут зависят от уровня угрозы зоны: в обычных зонах выпадает Basic Backpack и Hammer, в опасных — Glock 17, AK-47, Shotgun, M16 и даже VSS. Даёт 100 XP — [EN: AI Survivor](https://last-day-on-earth-survival.fandom.com/wiki/AI_Survivor)
- Raiders (Рейдеры) на некоторых локациях встречаются как враги и опасны снаряжением; в остальное время это фракция-торговец — [EN: Raiders](https://last-day-on-earth-survival.fandom.com/wiki/Raiders). В 1.53.0 (27.10.2026) добавили культистов: Cultist, Unarmed Cultist, Cultist Shooter, Cultist Arsonist, Cultist Thug, Cultist Preacher — [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0)
- Hard mode Bunker Alfa включается у Specialist. Зомби бьют сильнее, получают меньше урона и двигаются быстрее; появляются Exploder, Parasite и The Blind One. Из зомби выпадают Identification tags, Chevrons и Military Notebooks — за них Specialist даёт репутацию — [EN: Specialist](https://last-day-on-earth-survival.fandom.com/wiki/Specialist)
- Дропы. Roaming Zombie: Rope 0–2 (50%), Piece of Cloth 0–2 (25%), Ration Coupon (25%), ничего (25%). Fast Biter дополнительно: Expensive Watches (15%), CAC Cards (15%), Survival Kit Coupon (5%). Floater Bloater: Survival Kit Coupon (25%), в hard mode Military Notebook (5%). Grey Wolf: Raw Meat (50%), Animal Rawhide (25%). Toxic Spitter: Combat Gear Coupon (1%) — [EN: Creatures Items Drop Chance chart](https://last-day-on-earth-survival.fandom.com/wiki/Creatures_Items_Drop_Chance_chart)
- Пример расчёта дуэли из BlueStacks: Cleaver (17 × 1,4) против копья (10 × 1) при защите 8. Игрок убивает примерно за 6 ударов, враг — примерно за 12, и игрок теряет около 36 HP — [BlueStacks](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html)

### Inferences
- Петля «авто-цель + кнопка» делает бой доступным на телефоне. Решения игрока при этом сдвигаются с прицеливания на позицию и тайминг: откуда зайти (со спины ×3), когда отступить между замахами, какое оружие достать.
- Шум — главный «налог» на огнестрел, а неубиваемый «Громила» — элегантный таймер локации: можно задержаться, но риск растёт. Для кооперативной фермерской игры это подсказка: можно ограничивать вылазку не энергией, а «нарастающей угрозой» от шума.
- Ростер врагов строится на паре «характеристика + поведение»: медленный и толпой, быстрый, плюющийся и загрязняющий, взрывной, бронированный с уязвимым окном (стойка Blind One, оглушение кабана), регенерирующий. Так каждый тип требует своего оружия или приёма.

### Gaps
- Радиусы шума и агро, а также дальность автонаведения в числах вики не приводит.
- Деталей системы целей 1.53.0 нет: как переключаются цели и сохранилось ли автонаведение. Страница девблога Kefir рендерится через JavaScript и не загрузилась.
- Поведение культистов и региональных боссов 2026 г. (Alpha Irradiator, Leviathan) в собранных страницах не описано.

## 4. Показатели выживания: здоровье, голод, жажда, энергия (выносливость) и прочие статусы

### Takeaway
Ядро выживания — здоровье (100, навыком до 120), голод и жажда (0–100, примерно −1 каждые 10 с внутри локаций, на нуле −2 HP/с) и энергия (200) для быстрого перемещения по глобальной карте. Боевой выносливости нет. Лечат еда, бинты (40 HP) и аптечка (100 HP), причём лечение едой постепенное. Уровень повышения полностью восстанавливает здоровье. Поверх этого есть набор статусов: вонь, нужда, холод, радиация, споры, яд, кровотечение, электризация. К 2026 г. добавлены кухня с баффами и отдельная система баффов.

### Cited Findings
- Здоровье:
  - максимум 100, навык Bruiser даёт +2 за уровень, до 120;
  - смерть наступает на нуле;
  - лечат бинты, аптечка и еда;
  - при повышении уровня и при возрождении здоровье восстанавливается полностью;
  - броня здоровье не прибавляет, а только снижает урон.
  
  [EN: Health](https://last-day-on-earth-survival.fandom.com/wiki/Health)
- Голод (Hunger) и жажда (Thirst):
  - шкала 0–100, убывает примерно на 1 каждые 10 с (замерено стоя, на бегу разницы не заметили);
  - предупреждение появляется на 20;
  - на нуле персонаж теряет 2 HP/с, и при одновременном нуле голода и жажды урон не складывается;
  - в режиме глобальной карты шкалы не убывают;
  - при возрождении восстанавливаются полностью.
  
  [EN: Hunger](https://last-day-on-earth-survival.fandom.com/wiki/Hunger), [EN: Thirst](https://last-day-on-earth-survival.fandom.com/wiki/Thirst), [EN: Health](https://last-day-on-earth-survival.fandom.com/wiki/Health). Противоречие: страница Status Effects пишет «теряет 5 здоровья» — [EN: Status Effects](https://last-day-on-earth-survival.fandom.com/wiki/Status_Effects)
- Сколько восстанавливают еда и лекарства (HP / голод / жажда):
  - Baked Beans (Бобы в соусе) — 15/25/5;
  - Bottle of Water (Бутылка с водой) — 0/0/50, из Rain Catcher;
  - Berry (Ягода) — 5/2/1;
  - Raw Meat (Сырое мясо) и рыба — 7/5/5;
  - Juicy Steak — 20/30/5, на костре;
  - Jerky (Вяленое мясо) — 20/40/5, из Meat Dryer;
  - Carrot (Морковь) и Corn (Кукуруза) — 15/25/5, с грядки;
  - Carrot Stew (Морковное рагу) — 20/25/5;
  - Berry Tea (Компот из ягод) — 0/5/30;
  - Roasted Turkey — 100/80/5;
  - Beer (Пиво) — 0/0/20, сразу вызывает нужду;
  - Strong alcohol (Крепкий алкоголь) — 0/0/30;
  - Bandages (Бинты) — 40 HP;
  - First Aid Kit (Аптечка) — 100 HP.
  
  [EN: Health](https://last-day-on-earth-survival.fandom.com/wiki/Health)
- Рецепты лекарств: Bandages — 5 Piece of Cloth, First Aid Kit — 2 Alcohol + 3 Bandages. Sterile bandage (Стерильный бинт) лечит 70 HP; он добавлен в 1.17.1 и есть только в мультиплеере и Кратере — [RU: Бинты](https://last-day-on-earth-survival.fandom.com/ru/wiki/Бинты), [RU: Аптечка](https://last-day-on-earth-survival.fandom.com/ru/wiki/Аптечка), [RU: Стерильный бинт](https://last-day-on-earth-survival.fandom.com/ru/wiki/Стерильный_бинт)
- С Beta 1.16.5 лечение едой не мгновенное, а растянуто на несколько секунд. В Кратере лечение идёт со временем — [EN: Health](https://last-day-on-earth-survival.fandom.com/wiki/Health)
- Навыки выживания:
  - Homebody — на базе персонаж лечится до максимума за 10 мин, на каждом следующем уровне быстрее, до 2 мин;
  - Self-Healing (активный) — 10 HP/с до 11 «зарядов»; откат идёт даже вне игры;
  - Medic — бинты лечат на 2% больше за уровень, до 10%;
  - Glutton — еда лечит на 2% больше за уровень, до 10%;
  - Camel — жажда растёт на 2% медленнее за уровень, до 20%;
  - Strict Diet — голод растёт на 2% медленнее за уровень, до 20%;
  - Hot-Blooded — замерзание на 2% медленнее за уровень, до 20%.
  
  [EN: Health](https://last-day-on-earth-survival.fandom.com/wiki/Health), [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- Временные баффы у Healer (60 мин):
  - «Seasoned» Meat — +10% урона огнестрела, усиливает и активные умения пушек;
  - Herbal Mix — +30% урона в рукопашной;
  - Infected Venison — +20% урона холодным оружием;
  - Strange Berries — +5% к шансу найти оружие;
  - Muscle Vines — восстанавливает энергию до 100%.
  
  [EN: "Seasoned" Meat](https://last-day-on-earth-survival.fandom.com/wiki/%22Seasoned%22_Meat), [EN: Herbal Mix](https://last-day-on-earth-survival.fandom.com/wiki/Herbal_Mix), [EN: Infected Venison](https://last-day-on-earth-survival.fandom.com/wiki/Infected_Venison), [EN: Strange Berries](https://last-day-on-earth-survival.fandom.com/wiki/Strange_Berries), [EN: Muscle Vines](https://last-day-on-earth-survival.fandom.com/wiki/Muscle_Vines), [EN: Weapon Modifications](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Modifications)
- 1.53.0 (27.10.2026):
  - новая система баффов: иконки под полоской здоровья, по тапу открывается подробное окно; временные баффы переживают смерть, возрождение и перезаход;
  - обновлённая кухня и Pouring Table — «десятки» рецептов, ресурсов и эффектов;
  - сырые плоды с грядки восстанавливают 5 HP;
  - изменены эффекты Carrot, Corn, Beer, Strong alcohol и Ripe Pumpkin.
  
  [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0)
- Энергия (Energy) — ресурс бега по глобальной карте, а не боевая выносливость:
  - максимум 200 (с 19.03.2020, версия 1.16.4; до этого 100);
  - +1 каждые 5 мин, от нуля до полной — 16 ч 40 мин;
  - реклама даёт +15 энергии, до 5 раз в день;
  - пополнить можно за рационы;
  - без энергии можно только идти пешком, а это реальное время: 2 энергии = 1 с бега против 1:40 пешком, 64 энергии = 35 с бега против 58:20 пешком;
  - навык Walker сокращает время пешего пути на 3% за уровень, до 15%;
  - на Chopper поездки стоят бензин.
  
  [EN: Energy](https://last-day-on-earth-survival.fandom.com/wiki/Energy), [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills). С 1.20.12 (26.09.2023) энергия восстанавливается «за рационы» — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Прочие статусы:
  - Cleanliness (вонь ломает стелс);
  - Urination — при «красной» нужде персонаж еле идёт, справить нужду значит потерять чистоту;
  - Temperature / Freezing — −50% к скорости и 5 урона/с; спасают мех, алкоголь, костры и обогреватели, Warming First Aid Kit;
  - Radiation — −10 к максимуму HP за уровень до −40 и урон со временем; защищают Hazmat и CBRN, лечат AntiRad и Anti-radiation Pills;
  - Spore — HP и прочность брони тают, персонаж кашляет и замирает; лечит Inhaler;
  - Poison — 10 HP/с в течение 5 с;
  - Bleeding — по Status Effects 10 HP/с в течение 5 с, по отдельной странице 20/с × 6 = 120, броню игнорирует;
  - Electrification — больше получаемого урона, вода бьёт на 30 и оглушает.
  
  [EN: Status Effects](https://last-day-on-earth-survival.fandom.com/wiki/Status_Effects), [EN: Freezing](https://last-day-on-earth-survival.fandom.com/wiki/Freezing), [EN: Radiation](https://last-day-on-earth-survival.fandom.com/wiki/Radiation), [EN: Bleeding](https://last-day-on-earth-survival.fandom.com/wiki/Bleeding)
- Голод и жажду добавили в Sector 7 в версии 1.14.1 (29.08.2019) — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)

### Inferences
- Голод и жажда тикают только «в поле», а не на глобальной карте. Это превращает их в таймер вылазки, а не в фоновую рутину. Для фермерской игры друзей это хороший прецедент: дома шкалы не давят, давят только в походе.
- Лечение едой медленное, бинты и аптечка — быстрые и «боевые». Отсюда естественное разделение: еда лечит между боями, медицина — в бою.
- Связка «урожай → кухня → бафф к урону или поиску оружия» в LDoE уже есть (баффы Healer, кухня 1.53.0). Её стоит взять как мост между фермой и боёвкой.

### Gaps
- Боевой выносливости (стамины на удары или бег) я не нашёл ни в вики, ни в гайде. Похоже, её нет: энергия касается только карты. Скорости убывания голода и жажды измерены фанатами («стоя») и могли измениться.
- Подробностей новой системы баффов 1.53.0 нет: источники, длительности, стакание.

## 5. Смерть и потеря имущества: что выпадает, тело/контейнер, правила возврата, защищённые предметы

### Takeaway
Смерть в LDoE жёсткая: выпадает всё, что было при персонаже, включая надетое. Персонаж возрождается дома с полными шкалами. Вещи можно забрать с последнего тела, если локация ещё не сбросилась. Вещи на базе в безопасности. С 1.52.0 (14.09.2026) снаряжение можно восстановить за 100 монет или рекламу (раз в 24 ч), а с 1.53.0 временные баффы переживают смерть.

### Cited Findings
- После смерти (HP = 0):
  - все предметы при игроке выпадают;
  - голод, жажда, здоровье, чистота и нужда сбрасываются;
  - персонаж возрождается на домашней локации, у коврика, если он поставлен.
  
  [EN: Death](https://last-day-on-earth-survival.fandom.com/wiki/Death)
- По гайду BlueStacks (2018) теряется всё надетое и всё из инвентаря. Вещи на базе сохраняются, других штрафов нет — [BlueStacks](https://www.bluestacks.com/ru/blog/game-guides/last-day-on-earth-survival/last-day-on-earth-survival-how-to-fight.html)
- Возврат лута:
  - с последнего тела можно забрать вещи, только если локация не истекла и не сбросилась;
  - ресурсные зоны (Limestone Cliffs, Pine Grove) сбрасываются при выходе, а смерть — это тоже выход;
  - бункеры, Airdrop и локации по дискетам исчезают по таймеру;
  - если умереть после подъёма по лестнице в канализации у пирса, лут не вернуть;
  - при смерти на нижних этажах Bunker Alfa живые зомби возвращаются на исходные позиции.
  
  [EN: Death](https://last-day-on-earth-survival.fandom.com/wiki/Death)
- Восстановление: за 100 монет или просмотр рекламы (раз в 24 ч) возвращается инвентарь вместе с вещами из Chopper или ATV — [EN: Death](https://last-day-on-earth-survival.fandom.com/wiki/Death). Новый экран после смерти с этой опцией появился в 1.52.0 (14.09.2026), в патчноуте: «воскрешение за монеты, чтобы не терять ценный лут» — [EN: Version/1.52.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.52.0), [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- С 1.53.0 (27.10.2026) временные баффы сохраняются после смерти, возрождения и перезахода — [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0)
- «Утешительные призы» за смерть: на 5-й смерти дают Machete («Тяжело? Возьми мачете»), на 100-й — Glock 17, оба раза однократно. Смертью пользуются и как мгновенным телепортом домой со сбросом шкал, например на ивентах с торговцем — [EN: Death](https://last-day-on-earth-survival.fandom.com/wiki/Death), [EN: Machete](https://last-day-on-earth-survival.fandom.com/wiki/Machete)
- В 1.41.0 (22.10.2025) добавили предупреждение о безвозвратной потере ресурсов на локации — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version)
- Как игроки управляют риском:
  - не стреляют в зелёных и жёлтых зонах — ходят с холодным оружием;
  - берегут огнестрел для гигантов и пользуются трюком со стеной;
  - уходят с локации, когда пришёл «Громила»;
  - держат запас на базе: сундук вмещает 25 стаков, сундуков до 40; оружейная стойка — 3 × 20.
  
  [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17), [RU: Громила](https://last-day-on-earth-survival.fandom.com/ru/wiki/Громила), [EN: Chest](https://last-day-on-earth-survival.fandom.com/wiki/Chest), [EN: Weapon Rack](https://last-day-on-earth-survival.fandom.com/wiki/Weapon_Rack)

### Inferences
- Модель «всё при тебе выпадает, база в безопасности, тело можно вернуть до сброса локации» создаёт классическое «напряжение рейда». Кооперативу друзей это даёт естественную задачу: сходить за телом товарища.
- В 2026 г. Kefir! смягчили потери платным или рекламным откатом. Для некоммерческой игры друзей ту же роль может сыграть, например, страховой предмет, который крафтится на ферме.

### Gaps
- Сколько живёт тело на локациях без сброса и выпадает ли оно в Кратере или PvP, не уточнено.
- Защищённых слотов или предметов, которые не выпадают, вики не упоминает. Исключение — восстановление за монеты или рекламу.

## 6. Прогрессия персонажа: опыт и уровни, навыки и перки, что открывается с уровнем

### Takeaway
XP даётся за убийства (от 1 за ползуна до 5000 за босса Doctor Dread), а также за квесты и прочие действия. Каждый уровень даёт одно очко навыка: игрок выбирает 1 из 3 случайных навыков (система с 1.11.5, 30.01.2019), выбор можно перебросить за 10 монет. Повышение уровня полностью лечит. Раньше рецепты оружия открывались по уровню и «очкам крафта» (например, Machete с 52-го уровня). С 1.20.9 (16.08.2023) их открывают квесты Survivor's Path или Genesis Collection. Ещё одна параллельная прогрессия — сезоны (батл-пасс).

### Cited Findings
- XP за убийства:
  - Crawler — 1;
  - Crowd Zombie — 1 (на другой странице — 10);
  - Deer и Fox — 10;
  - Roaming Zombie — 50;
  - Fast Biter, Explosive Zombie, Diseased Wolf, Brawler, AI Survivor — 100;
  - Floater Bloater и Frozen Bloater — 250;
  - Exploder — 300;
  - Frenzied Giant — 400;
  - Demolisher — 500;
  - Foreman — 600;
  - Doctor Dread — 5000.
  
  [EN: Fast Biter](https://last-day-on-earth-survival.fandom.com/wiki/Fast_Biter), [EN: Floater Bloater](https://last-day-on-earth-survival.fandom.com/wiki/Floater_Bloater), [EN: Frenzied Giant](https://last-day-on-earth-survival.fandom.com/wiki/Frenzied_Giant), [EN: Doctor Dread](https://last-day-on-earth-survival.fandom.com/wiki/Doctor_Dread), [EN: Roaming Zombie](https://last-day-on-earth-survival.fandom.com/wiki/Roaming_Zombie), [EN: AI Survivor](https://last-day-on-earth-survival.fandom.com/wiki/AI_Survivor), [EN: Crowd Zombie](https://last-day-on-earth-survival.fandom.com/wiki/Crowd_Zombie)
- Система навыков с 1.11.5:
  - каждый уровень даёт 1 очко, игрок выбирает 1 из 3 случайных навыков;
  - прокачанные до максимума навыки больше не выпадают;
  - переброс выбора стоит 10 монет без лимита, с 1.12.2;
  - Auto Mode и Sneaking доступны с 1-го уровня;
  - кап уровня по девблогу 1.11.5 подняли до 200.
  
  [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- Активные навыки (7): Auto Mode, Animal Friend, Look Around, Self-Healing, Sneaking, Sprint, Roll.
- Пассивные навыки, полезные в бою:
  - Bruiser — +2 HP за уровень, до +20;
  - Impregnable — −5% урона от взрывов за уровень, до −20%;
  - Nerves of Steel — −10% к длительности оглушения за уровень, до −30%;
  - Good Memory — временные баффы длятся на 6% дольше за уровень, до 30%;
  - Quick Learner — +5% опыта за уровень, до 15%;
  - Lucky — 2% за уровень на редкий лут из сундуков, до 10%;
  - Burglar — 3 уровня отмычек;
  - Hacker — терминалы;
  - Extra Pocket — второй быстрый слот;
  - Quick Step — быстрее движение в стелсе;
  - Lungs of Steel — −5% урона от газа за уровень;
  - Neat Freak — плевки Toxic Spitter прилипают на 4% реже за уровень.
- Остальные пассивки — собирательство, рыбалка, транспорт, собаки.

[EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- Противоречие о капе: в той же статье сказано, что на версию 1.15 для всех навыков нужно 208 очков, а «максимальный уровень = 209». Актуальный кап на 2026 г. не подтверждён — [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- История навыков:
  - В 1.8.2 (26.04.2018) появился «опыт исследования» (XXP) по шести типам зон: сосна, камень, дуб, север, бункер, база. За 100% в зоне крутилась рулетка с одним из шести навыков этой зоны — [EN: Exploration Experience](https://last-day-on-earth-survival.fandom.com/wiki/Exploration_Experience).
  - В 1.11.5 систему заменили. Навыки Motorcycle Driver, ATV Driver и Cold Survival убрали. Игрокам начислили очки по их уровню (уровень 99 → 98 очков), а потерявшим навыки — компенсацию — [EN: Removed Old Skills System](https://last-day-on-earth-survival.fandom.com/wiki/Removed_Old_Skills_System), [EN: New Skills](https://last-day-on-earth-survival.fandom.com/wiki/New_Skills)
- Открытие рецептов по уровню (исторически). Рецепты требовали уровень и «очки крафта» (Craft Points). К версии 1.16.4 очков было 178 в сумме; удалены в Beta 1.18.14 — [EN: Craft Points](https://last-day-on-earth-survival.fandom.com/wiki/Craft_Points). Примеры уровней со страниц предметов:

  | Уровень | Что открывалось |
  |---|---|
  | 10 | Bow |
  | 14 | Iron Hatchet и Iron Pickaxe |
  | 18 | Cleaver и Spike Trap |
  | 22 | Crowbar |
  | 28 | Workbench и Nail Board |
  | 34 | Zip Gun, Metal Pipe, Shovel, Spiked Devastator, Gunsmith Bench |
  | 40 | Glock 17 |
  | 46 | Skull Crusher |
  | 52 | Machete |
  | 58 | VSS |
  | 64 | Military Backpack и Saw Blade Mace |
  | 70 | Shotgun |
  | 82 | AK-47 |
  | 94 | M16 |
  | 130 | The Dragunov |
  | 140 | Tactical Backpack |

  [EN: Bow](https://last-day-on-earth-survival.fandom.com/wiki/Bow), [EN: Machete](https://last-day-on-earth-survival.fandom.com/wiki/Machete), [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17), [EN: M16](https://last-day-on-earth-survival.fandom.com/wiki/M16), [EN: Military Backpack](https://last-day-on-earth-survival.fandom.com/wiki/Military_Backpack), [EN: Tactical Backpack](https://last-day-on-earth-survival.fandom.com/wiki/Tactical_Backpack), [RU: Стол оружейника](https://last-day-on-earth-survival.fandom.com/ru/wiki/Стол_оружейника)
- Текущая система — Survivor's Path (с 1.20.9 / 1.20.10, 16.08.2023): многоглавая цепочка квестов с бесплатной и премиум-дорожками. Главы: New beginning, True friend, Powershot, Iron Warrior, North, Off To New Shore и другие. Рецепты выдаются за квесты (см. раздел 1). Подписки Ultra и Ultra Plus дают +10% и +20% XP — [EN: Survivor's Path](https://last-day-on-earth-survival.fandom.com/wiki/Survivor%27s_Path), [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version), [EN: Blueprints](https://last-day-on-earth-survival.fandom.com/wiki/Blueprints)
- Ускорители: Boosts за монеты дают +100% ко всему опыту — 1 день за 100 монет, 3 дня за 250, 7 дней за 600, 14 дней примерно за 1000 — [EN: Boosts](https://last-day-on-earth-survival.fandom.com/wiki/Boosts)
- Сезоны: сезонный опыт поднимает уровень сезона, за уровни дают награды, в том числе оружие и чертежи модов. Season 100 шёл 03–23.11.2026 — [EN: Season experience](https://last-day-on-earth-survival.fandom.com/wiki/Season_experience), [EN: Season 100](https://last-day-on-earth-survival.fandom.com/wiki/Season_100)
- Репутация у Specialist: 115 очков на уровень. Identification tag даёт 1 очко, Chevron — 2, Military Notebook — 3. Награды — см. раздел 1 — [EN: Specialist](https://last-day-on-earth-survival.fandom.com/wiki/Specialist)
- Другие слои прогрессии:
  - боссы доступны с 25-го уровня (1.11.3, 28.12.2018);
  - перки внутри забега по Лаборатории (1.17.11, 31.03.2021; новые перки в 1.18.3, 12.07.2021);
  - улучшаемый наряд с навыками (1.19, 23.05.2022);
  - новая система баффов (1.53.0, 27.10.2026).
  
  [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version), [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0)

### Inferences
- Kefir! дважды отходили от «чистой прокачки уровнем». Сначала открытие по уровню заменили квестами Survivor's Path, чтобы вести игрока за руку. Затем прибавку силы перенесли в моды, сезоны и баффы. Уровень персонажа теперь даёт в основном случайные навыки — мелкие проценты.
- «1 из 3 случайных навыков» с платным перебросом — дешёвый в разработке и «роглайковый» способ сделать каждого персонажа немного разным. Хорошо подходит для кооператива: друзья естественно специализируются (медик, взломщик, рыбак).

### Gaps
- Кривая опыта по уровням и XP за крафт и сбор в собранных источниках не найдены.
- Актуальный кап уровня на 2026 г. (200 или 209, или выше) не подтверждён.

## 7. Значимые изменения боя и оружия по годам (2017 — ноябрь 2026)

### Takeaway
Эволюция шла от «простого зомби-слэшера с крафтом» (2017) через модификации (2018–2019) и стелс (2020) к квестовой прогрессии (2023), переработке ремонта и типам урона под регионы (2024–2025). В 2026 г. добавились портативные турели, региональное оружие, восстановление снаряжения после смерти, ручной выбор цели и система баффов.

### Cited Findings
Источник всех пунктов, если не указано иное, — [EN: Version](https://last-day-on-earth-survival.fandom.com/wiki/Version).

**2017**
- 1.5 (24.07.2017): новые зомби и оружие; Frenzied Giant появился в Beta 1.5 — [EN: Frenzied Giant](https://last-day-on-earth-survival.fandom.com/wiki/Frenzied_Giant).
- 1.6.9 (26.11.2017): спасение Specialist, hard mode, The Blind One, а также FN SCAR, Dual Berettas и многозарядный гранатомёт; первая модификация оружия — через репутацию у военных.
- 1.6.12 (16.12.2017): праздничное оружие и броня.

**2018**
- 1.7 (05.01.2018): рейды на чужие базы.
- 1.7.3 (03.02.2018): новые оружие и броня «воина».
- 1.7.12 (22.03.2018): собаки-компаньоны.
- 1.8.1 (11.04.2018): зомби меньше ранят друг друга.
- 1.8.2 (26.04.2018): навыки за «опыт исследования»; Gunsmith Bench временно отключён, его роль выполняет Recycler.
- 1.8.6 (08.06.2018): Power Armor получает урон.
- 1.9 (06.07.2018): кастомизация оружия и чертежи модов; новые ресурсы Spring, Adhesive, Carbon Composite, Factory Parts; фиксированные «обвесы» убраны.
- 1.9.4 (14.08.2018): моды на стабильность автоматов усилены.
- 1.9.6 (31.08.2018): полицейские и тюремные зомби, бронированный зомби со щитом.
- 1.9.8 (28.09.2018): моды для Winchester.
- 1.11.1 (18.12.2018): Mini Uzi.

**2019**
- 1.11.4 (21.01.2019): моды с активными умениями (замедление, крит, урон) и пресеты.
- 1.11.5 (30.01.2019): за каждый уровень — навык.
- 1.11.6 (19.02.2019): граната.
- 1.11.7 (04.03.2019): сет и оружие для заражённых зон.
- 1.11.8 (18.03.2019): ещё активные умения.
- 1.11.12 (26.04.2019): наёмники.
- 1.12.1–1.12.3 (июнь–июль 2019): оружие и щиты в Sector 7, «улучшение баланса», изменены рецепты оружия и брони.
- 1.14.3 (27.09.2019): кевлар.
- 1.14.5 (25.10.2019): HK416.

**2020**
- 1.16.4 (16.03.2020): энергия 100 → 200 (с 19.03.2020) — [EN: Energy](https://last-day-on-earth-survival.fandom.com/wiki/Energy).
- 1.16.5 (22.04.2020): «стелс или штурм со взрывчаткой», новые оружие и броня; еда лечит постепенно — [EN: Health](https://last-day-on-earth-survival.fandom.com/wiki/Health).
- 1.17.1 (13.07.2020): скрытное передвижение и атака.
- 1.17.6 (23.12.2020): Glock 17 стал крафтовым; рецепт Repair Station изменён — [EN: Glock 17](https://last-day-on-earth-survival.fandom.com/wiki/Glock_17), [EN: Repair Station](https://last-day-on-earth-survival.fandom.com/wiki/Repair_Station).

**2021–2022**
- 1.17.9 (24.02.2021): PvP-локации.
- 1.17.11 (31.03.2021): Лаборатория с перками и новыми боссами.
- 1.18.3 (12.07.2021): бронированные зомби в hard mode.
- 1.18.12 (29.01.2022): Guandao и церемониальная броня.
- 1.18.14: удалены очки крафта — [EN: Craft Points](https://last-day-on-earth-survival.fandom.com/wiki/Craft_Points).
- 1.19 (23.05.2022): первый наряд, добавляющий навыки.
- 1.19.2 (12.07.2022): огнемёт как приз квестов.

**2023**
- 1.20.9 (16.08.2023): Survivor's Path; СВД заявлена как «новое оружие» (исторический рецепт существовал ещё в 2018 г.).
- 1.20.12 (26.09.2023): энергия восстанавливается за рационы.
- 1.20.16 (20.12.2023): Scorcher, Molotov, оружие с зажигательными боеприпасами. Страницы Molotov и Scorcher относят их к 1.30.1 и Северному региону — противоречие, см. раздел 1.

**2024**
- 1.22.0 (13.03.2024): изменён рецепт Gunsmith Bench.
- 1.26.0 (30.07.2024): автозамена сломанного оружия.
- 1.30.1 (02.12.2024): Северный регион; ремонтный верстак с новым рецептом и обликом, чертёж в Genesis Collection; новое оружие и броня; изменён эффект замерзания — [EN: Freezing](https://last-day-on-earth-survival.fandom.com/wiki/Freezing), [EN: Repair Station](https://last-day-on-earth-survival.fandom.com/wiki/Repair_Station).

**2025**
- 1.35.0 (10.05.2025): антиспоровые винтовка, пистолет и снайперка.
- 1.41.0 (22.10.2025): предупреждение о потере ресурсов на локации.
- 1.43.0 (15.12.2025): Weapon Rack.

**2026**
- 1.47.0 (18.03.2026): три больших постоянных локации с точками интереса, лутом и врагами.
- 1.51.1 (13.08.2026): Boggy Region с радиацией, боссы Alpha Irradiator и Leviathan, региональное оружие и снаряжение, портативные турели, новые уровни верстаков; Chainsaw — [EN: Chainsaw](https://last-day-on-earth-survival.fandom.com/wiki/Chainsaw).
- 1.52.0 (14.09.2026): восстановление снаряжения после смерти за монеты или рекламу — [EN: Version/1.52.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.52.0).
- 1.53.0 (27.10.2026) — [EN: Version/1.53.0](https://last-day-on-earth-survival.fandom.com/wiki/Version/1.53.0):
  - выбор цели тапом;
  - система баффов, баффы переживают смерть;
  - оборона базы от волн зомби с новыми защитными постройками;
  - культисты;
  - моды Occult Blade, Bullet и Shell;
  - деревянную стену теперь ломают 7 ударов Iron Hatchet.
- 1.54.2 (24–26.11.2026): портативный душ (вне базы).

### Inferences
- Боевую систему развивали в основном «вширь»: новые слои модов, умений, баффов и типов урона. Базовую схему «джойстик + автоатака + стелс» не трогали до 2026 г., когда добавили выбор цели.
- Изменения 2026 г. (восстановление снаряжения, сохранение баффов) идут к смягчению наказаний, видимо, для удержания игроков. Это вывод, а не заявление разработчика.

### Gaps
- Девблог Kefir (kefirgames.com/dev-blog) не загрузился (страница на JavaScript), поэтому подробностей 1.51–1.53 сверх вики нет.
- Дата удаления очков крафта (Beta 1.18.14) в собранных данных не указана. Судя по нумерации, это после 29.01.2022 (1.18.12).
- Дата первого релиза 2017 г. и самые ранние версии до 1.5 в собранных страницах детально не описаны.
