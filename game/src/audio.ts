// Звук на движке Babylon (ТЗ этапа 2, раздел 6). Движок поднимается по «Играть»; файлов пока нет —
// событие без файлов молчит. Новый звук: файл в public/audio, строка в SOURCES.md и в sounds.json.
import { CreateAudioBusAsync, CreateAudioEngineAsync, CreateSoundAsync, CreateStreamingSoundAsync, type AbstractSound, type AudioBus, type AudioEngineV2, type StaticSound } from '@babylonjs/core/AudioV2';
import sounds from '../content/core/sounds.json';
import { device } from './device';
import { onPrefs, prefs } from './ui/prefs';
import { admit, busGain, silent, VOICES, type Voice } from './sound';

export type SoundId = keyof typeof sounds;
interface Def { files: string[]; bus: string; prio: number; max: number; loop?: boolean; db?: number; pitch?: number }
type Sound = AbstractSound;
type Active = Voice & { sound: Sound };

const DEFS = sounds as Record<SoundId, Def>;
let engine: AudioEngineV2 | null = null;
const buses: Partial<Record<string, AudioBus>> = {};
const loaded = new Map<string, Promise<Sound>>();
let active: Active[] = [];

function volumes() {
  if (!engine) return;
  engine.volume = silent(prefs, document.hidden) ? 0 : busGain(prefs, 'master');
  for (const [name, bus] of Object.entries(buses)) bus!.volume = busGain(prefs, name as 'music' | 'sfx' | 'voice');
}

/** Звать из обработчика клика: без жеста браузер звук не включит. */
export async function initAudio(): Promise<void> {
  if (engine) return;
  engine = await CreateAudioEngineAsync({ disableDefaultUI: true });
  await engine.unlockAsync();
  for (const name of ['music', 'sfx', 'voice']) buses[name] = await CreateAudioBusAsync(name, {}, engine);
  onPrefs(volumes);
  document.addEventListener('visibilitychange', volumes);
  document.addEventListener('pointerup', (e) => { if ((e.target as Element).closest?.('button')) void play('ui_tap'); });
}

function load(file: string, def: Def): Promise<Sound> {
  let p = loaded.get(file);
  if (!p) {
    const options = { loop: !!def.loop, maxInstances: def.max, outBus: buses[def.bus] };
    const url = `${import.meta.env.BASE_URL}audio/${file}`;
    // музыка — потоком: 3-минутная петля в памяти больше 60 МБ
    p = def.bus === 'music' ? CreateStreamingSoundAsync(file, url, options, engine!) : CreateSoundAsync(file, url, options, engine!);
    loaded.set(file, p);
  }
  return p;
}

export async function play(id: SoundId): Promise<void> {
  const def = DEFS[id];
  if (!engine || !def.files.length || silent(prefs, document.hidden)) return;
  const sound = await load(def.files[Math.floor(Math.random() * def.files.length)], def);
  const next: Active = { id, prio: def.prio, at: performance.now(), sound };
  const { play: ok, stop } = admit(active, next, device.touch ? VOICES.touch : VOICES.desktop, def.max);
  if (!ok) return;
  if (stop) {
    // stop() глушит все голоса этого файла: для очередей из коротких звуков этого хватает
    stop.sound.stop();
    active = active.filter((v) => v.sound !== stop.sound);
  }
  active.push(next);
  sound.onEndedObservable.addOnce(() => { active = active.filter((v) => v.sound !== sound); });
  sound.volume = 10 ** ((def.db ?? 0) / 20);
  if (def.pitch && def.bus !== 'music') (sound as StaticSound).playbackRate = 1 + (Math.random() * 2 - 1) * def.pitch / 100;
  sound.play();
}
