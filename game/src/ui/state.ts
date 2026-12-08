// Состояние HUD убежища. Пока заглушка: числа и записи из макета r3_hud / r3_hud_open.
// Потом сюда подключится игра (герой, кредиты, часы, задания, очереди станков).
// Тексты черновые — финальные даст копирайтер (design/Голос игры.md).
import type { IconName } from './icons';

export type FeedRight = { kind: 'hand'; text: string } | { kind: 'timer'; text: string };

export interface FeedEntry {
  id: string;
  icon: IconName;
  title: string;
  sub: string;
  /** готово к сбору — зелёная галка и счёт в «Готово N» */
  ready?: boolean;
  right?: FeedRight;
  /** полная фраза для экранного диктора */
  label: string;
  /** миниатюра предмета вместо значка (art/export/icons) */
  img?: string;
  /** чья запись: постройка, из которой забирать */
  building?: string;
}

export interface HudState {
  level: number;
  credits: number;
  night: boolean;
  /** «47 мин» — до ночи днём, до утра ночью */
  timeLeft: string;
  /** null — цели нет, плашка спрятана */
  goal: { icon: IconName; title: string; have: number; need: number; label: string } | null;
  feed: FeedEntry[];
}

export const hudState: HudState = {
  level: 12,
  credits: 100,
  night: false,
  timeLeft: '47 мин',
  goal: { icon: 'plank', title: 'Станок', have: 34, need: 60, label: 'Цель: построить станок, доски 34 из 60. Открыть задания' },
  feed: [
    { id: 'water', icon: 'can', title: 'Грядки политы.', sub: 'Помощь: Ваня', right: { kind: 'hand', text: 'только что' }, label: 'Грядки политы. Помощь: Ваня' },
    { id: 'iron', icon: 'iron', title: 'Железо', sub: 'плавильня', right: { kind: 'timer', text: '6 мин' }, label: 'Плавильня: железо, 6 минут' },
    { id: 'potato', icon: 'potato', title: 'Картофель', sub: 'созрел', ready: true, label: 'Грядки: картофель созрел' },
    { id: 'axe', icon: 'axe', title: 'Топор', sub: 'готов', ready: true, label: 'Верстак: топор готов' },
  ],
};
