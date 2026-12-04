# Meme Polar Bear — Forge 1.20.1 (47.x)

Urso polar com **dois modelos**, trocados automaticamente:

| Estado | Modelo | Animação |
|---|---|---|
| Parado (idle) | urso sentado (meme) | respiração, cabeça e pata esticada balançando |
| Andando (walk) | urso quadrúpede | marcha diagonal com joelhos, balanço do corpo e da cabeça |

A troca é decidida no servidor (`MemePolarBear`): troca para o quadrúpede após 4 ticks andando e volta a
sentar após 30 ticks (1,5 s) parado. Na troca sai uma nuvem de partículas `POOF`.
O estado é sincronizado via `SynchedEntityData`.

## Versão filhote (baby)
Entidade separada `memebear:meme_polar_bear_baby` (ovo próprio no menu de ovos de geração), mesma lógica/animações do adulto:
corpo a 2/3 do tamanho, cabeça ~1,4× maior em proporção (mais redonda, focinho mais curto) e olhos grandes com brilho.
- Assets: `mesh/meme_polar_bear_baby(.bin|_walk.bin)` e `textures/entity/meme_polar_bear_baby(.png|_walk.png)`.
- Gerados a partir dos assets do adulto por `python3 tools/make_baby.py` (numpy, pillow, scipy). Parâmetros no topo do script:
  `SB` (escala do corpo), `HEAD_RATIO` (cabeça vs corpo), `HEAD_ANISO`, `MUZZLE_K` (focinho), `EYE_R` (tamanho do olho) e,
  por modelo, `back`/`up`/`half` (posição dos olhos no rosto).
- Hitbox `.sized(0.9F, 0.95F)` e vida 15 em `MemeBearMod.java`; sombra 0,6 em `ClientEvents.java`.

## Compilar
1. JDK 17.
2. Copie `gradlew`, `gradlew.bat` e a pasta `gradle/` do MDK oficial do Forge 1.20.1
   (ou deixe o GitHub Actions compilar: `.github/workflows/build.yml`).
3. `./gradlew build` → `build/libs/memebear-1.0.0.jar` (teste: `./gradlew runClient`)

## Usar
Ovos de geração → *Urso Polar Meme*, ou `/summon memebear:meme_polar_bear`.

## Ajustes
- Tempos da troca: constantes `START_WALK_TICKS` / `STOP_WALK_TICKS` em `MemePolarBear.java`
- Amplitudes e ritmo: `MemeBearModel.java` (`animateIdle`, `animateWalk`, `legs`)
- Hitbox: `.sized(1.3F, 1.35F)` em `MemeBearMod.java`

## Regerar os assets a partir dos OBJ (pasta `tools/`)
- `python3 tools/export_sit.py <pasta_obj_sentado> <saida>` 
- `python3 tools/export_walk.py <pasta_obj_quadrupede> <saida>`  
  (o OBJ do quadrúpede tem 3,2 mi de triângulos: o script decima para ~16k, monta um atlas de
  células 8×8 e assa a textura em 1024×1024. Precisa de numpy, pandas, pillow, scipy, trimesh,
  fast_simplification e awk.)
Copie os `.bin` para `assets/memebear/mesh/` e os `.png` para `assets/memebear/textures/entity/`.
