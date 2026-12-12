// Эффекты здоровья на экране (ТЗ боя §3): серый мир и пульсирующие красные края. Только читает sim.
// Фильтр на канвасе не трогает HUD (он в DOM); кольцо цели белое и от обесцвечивания не меняется.
import { screenHealth, type Health } from './sim/index.ts';

export class HealthFx {
  private readonly edge = document.createElement('div');
  private shown = 1;
  private bleeding = false;

  private readonly canvas: HTMLCanvasElement;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.edge.className = 'bleed-edge';
    this.edge.hidden = true;
    canvas.after(this.edge); // раньше HUD в документе — значит под ним
  }

  update(h: Health): void {
    const s = screenHealth(h);
    const sat = Math.round(s.saturation * 100) / 100;
    if (sat !== this.shown) {
      this.shown = sat;
      this.canvas.style.filter = sat < 1 ? `saturate(${sat})` : '';
    }
    if (s.bleeding !== this.bleeding) {
      this.bleeding = s.bleeding;
      this.edge.hidden = !s.bleeding;
    }
  }
}
