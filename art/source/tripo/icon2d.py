"""Вещи только для рюкзака и склада — значок 2D-картинкой, без 3D-модели.

Решение пользователя 2026-12-10 (Каталог 1.7, Стиль 2.3 правило 8). Мелькающие в руке —
ещё простая модель 150–300 треугольников, значок с неё не снимается. Гранаты (thr_) остаются в 3D.
Общее правило для build_docs.py и сайта ассетов (tools/assets_site/build.py).
"""
ICON_PRE = ('res_', 'col_', 'part_', 'token_', 'bat_', 'core_', 'card_', 'kit_', 'med_', 'food_', 'ammo_')
ICON_IDS = {'credit_chip', 'fuel_can', 'parcel', 'note', 'rent_tag', 'key_core',
            'seed_potato', 'seed_carrot', 'dye_raspberry', 'bp_fragment', 'ar_cloth_helm', 'ar_cloth_body',
            'ar_cloth_boots', 'ar_iron_helm', 'ar_iron_body', 'ar_iron_boots', 'cl_cap', 'cl_beanie',
            'cl_overalls', 'cl_travel_cloak', 'cl_travel_pants', 'cl_travel_boots'}
SIMPLE_PRE = ('med_', 'bat_', 'card_')


def icon2d(o):
    """0 — обычная 3D-модель; 1 — только значок 2D; 2 — значок 2D + простая модель для руки."""
    if o.get('kind') not in ('small', 'medfood'):
        return 0
    i = o['id']
    if not (i.startswith(ICON_PRE) or i in ICON_IDS):
        return 0
    return 2 if i.startswith(SIMPLE_PRE) else 1
