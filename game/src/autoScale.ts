// Авто-понижение разрешения: если кадры держатся заметно ниже нужной частоты, рисуем чуть мельче.
// Только вниз и только пока помогает: не помогло (тормозит не GPU) — возвращаем как было и больше не трогаем.

const WINDOW = 90; // кадров в одном замере
const SLOW = 1.25; // «не тянет»: типичный кадр длиннее нужного на четверть
const GAIN = 0.92; // понижение помогло, если кадр стал короче хотя бы на 8 %
const SKIP_MS = 250; // такие паузы — загрузка или скрытая вкладка, не скорость игры
const WARM = 180; // кадры после запуска: компиляция шейдеров и догрузка

/** steps — плотности пикселей от лучшей к худшей; targetMs — длина кадра при нужной частоте */
export function createAutoScale(steps: number[], targetMs: number) {
  let at = 0;
  let warm = WARM;
  let slow = 0;
  let before = 0; // длина кадра до последнего понижения
  let done = false;
  let list: number[] = [];
  /** длина очередного кадра, мс; вернёт новую плотность, когда её пора сменить */
  return (dt: number): number | null => {
    if (done || dt > SKIP_MS) return null;
    if (warm > 0) { warm--; return null; }
    list.push(dt);
    if (list.length < WINDOW) return null;
    const med = list.sort((a, b) => a - b)[WINDOW >> 1];
    list = [];
    if (before) {
      const helped = med < before * GAIN;
      before = 0;
      warm = WINDOW;
      if (!helped) {
        done = true;
        return steps[--at];
      }
    }
    // два замера подряд: разовый провал (открыли окно, догрузилась модель) не в счёт
    slow = med > targetMs * SLOW ? slow + 1 : 0;
    if (slow < 2 || at >= steps.length - 1) return null;
    slow = 0;
    before = med;
    warm = 30;
    return steps[++at];
  };
}
