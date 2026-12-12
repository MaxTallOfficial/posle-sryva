// «Улучшить» в шапке окна постройки со своим окном (ящик, гардероб): вид как в окне станка, ведёт в окно постройки.
import { BUILDINGS, type BuildingId, type Shelter } from '../sim/index.ts';

/** пусто на последнем уровне, в том числе у постройки с одним уровнем */
export const upgradeButton = (s: Shelter, id: BuildingId): string =>
  (s.base.buildings[id]?.level ?? 0) < (BUILDINGS[id]?.length ?? 0) ? '<button type="button" class="sw-go sw-up" data-act="upgrade">Улучшить</button>' : '';
