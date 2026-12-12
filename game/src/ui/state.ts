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
  /** плитка «Работники»: станок построен; сколько стоит без батареи */
  workers?: { open: boolean; stopped: number };
  /** плитка «Задания»: открыта после обучения; сколько наград можно забрать */
  tasks?: { open: boolean; claim: number };
}

/** Начальное состояние до первых данных из sim и stations. */
export const hudState: HudState = { level: 1, credits: 0, night: false, timeLeft: '', goal: null, feed: [] };
