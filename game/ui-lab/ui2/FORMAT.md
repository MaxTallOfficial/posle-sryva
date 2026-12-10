# Формат артборда (.dc.html) для холста Claude Design

Один артборд = один самодостаточный файл. Скелет (копируй точно, строку support.js не меняй):

```html
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Короткое имя экрана</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link href="https://fonts.googleapis.com/css2?family=ТВОИ+ШРИФТЫ&display=swap" rel="stylesheet">
<style>
body{margin:0}
</style>
</helmet>
<div style="width: 844px; height: 390px; position: relative; overflow: hidden; font-family: Rubik, sans-serif">
  ... разметка ...
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":844,"height":390}}'>
class Component extends DCLogic {
  renderVals() { return {}; }
}
</script>
</body>
</html>
```

Правила (каждое ломается молча):
- Корень фиксированного размера: телефон 844×390, ПК 1280×720. `$preview` = тот же размер.
- Закрывай каждый не-пустой тег, бери все атрибуты в кавычки.
- Стили — инлайн `style="…"` (их правит панель свойств). В `<helmet><style>` только база: body, шрифты, `a`, правила с `url(...)` картинок, псевдоэлементы. `<helmet>` ≤ 25 строк кроме шрифтов.
- Раскладка — flex/grid с `gap`; для экрана поверх мира можно `position: absolute`.
- `{{hole}}` — только поиск по имени из `renderVals()`, без выражений. Тексты пиши прямо в разметке, не через props.
- Никакого JS, строящего DOM (`innerHTML`, `appendChild`). Скрипт — только `class Component extends DCLogic` с `renderVals()`, классический JS без import.
- Сеть: только одна ссылка Google Fonts css2 (свои семейства с кириллицей) и url ассетов `/_blob/...` из BRIEF.md. Никаких data: URI, iframe, эмодзи.
- Значки без ассета — inline `<svg>` (декор с `aria-hidden="true"`).
- Настоящие `<button>` для кнопок, `aria-label` у кнопок-значков.
- Размер файла — до ~15 000 знаков (kit — до 25 000), не раздувай.
- Статичные макеты, без интерактива (если делаешь интерактив — скажи в отчёте).
