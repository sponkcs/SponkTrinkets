# SponkTrinkets (Paper 26.2, Java 25)

Smokeables and other trinkets, all with 3D models: cigarette packs you open and pull cigarettes from, cigarettes that
burn down as you smoke them, and a steel flip lighter that lights up the area around you and does tricks.

![preview](preview.png)

## Build
No JDK 25 handy? Pushing to this repo runs `.github/workflows/build.yml`, which builds the jar and the resource pack
and attaches both to the run (Actions tab, artifacts `SponkTrinkets-jar` and `SponkTrinkets-resourcepack`).

    gradle build            # needs JDK 25; jar ends up in build/libs/

Drop the jar in `plugins/`.

## Resource pack
The built pack is committed at `resourcepack/sponktrinkets-resourcepack.zip`, and the default `config.yml` already
points at it on GitHub (`resource-pack.url` + `resource-pack.sha1`). The plugin sends its own pack when players join,
so it stacks with other plugins' packs; `/sponktrinkets pack [player]` resends it. Nothing goes in `server.properties`.

To change the models or textures:

    python3 tools/make_pack.py resourcepack/sponktrinkets-resourcepack   # needs Pillow + numpy; prints the sha1
                                                                         # and re-renders preview.png and docs/*.png
    python3 tools/preview_tricks.py resourcepack/sponktrinkets-resourcepack docs/lighter_tricks.gif   # slow

Commit the new zip, put the printed sha1 in `plugins/SponkTrinkets/config.yml`, and run `/sponktrinkets reload`.
The zip is built with fixed timestamps, so the same input always gives the same sha1.

Models are built from boxes in `tools/make_pack.py` (Paladin box in `tools/paladin.py`, NuEclipse in `tools/nueclipse.py`, Brickton in `tools/brickton.py`, the fancy packs in `tools/fancy.py`). How each item sits in first
person, third person, the inventory and item frames is the `*_DISPLAY` tables: change a rotation, nudge or scale and
re-run.

## Commands
    /sponktrinkets menu                                chest menu with Smokes and Lighters (op)
    /sponktrinkets list                                list every item id
    /sponktrinkets give <player> <item> [amount]       give an item (op; player = username)
    /sponktrinkets reload                              reload config.yml (op)
    /sponktrinkets pack [player]                       resend the resource pack (op)

The menu is a normal chest (no custom textures). **Smokes** has every cigarette pack and its cigarette, the cigar
box and cigar, and the pipes; **Lighters** has every lighter. Click takes one, shift-click takes a full stack.

Item ids: `flip_lighter`, `flip_lighter_purple`, the mythic lighters (`flip_lighter_inferno`, `flip_lighter_frostbite`,
`flip_lighter_voidheart`, `flip_lighter_soulfire`, `flip_lighter_stormcaller`), the pipes (`shire_pipe`, `cherry_pipe`),
and for each brand: `<brand>_pack`, `<brand>_cigarette`, `<brand>_butt`
(cigars: `<brand>_box`, `<brand>_cigar`, `<brand>_butt`, e.g. `detective_reserve_box`;
Dork Bars: `<flavour>_bar` and `<flavour>_dead`, e.g. `dork_arcane_dragon_bar`).
Messages show players by their `/nick` (display name); commands take usernames.

## Brands
- **Darkvale Classic 100s** (`darkvale_classic`): black flip-top pack, red wordmark, blood-moon emblem. 100mm
  cigarettes with a black filter, gold band and charcoal paper. 20 per pack.
- **Paladin Cigarette Ration** (`paladin_ration`): flat dark red and gold tuck-top ration box, "CIGARETTE RATION",
  "GPO STANDARD ISSUE". Regular cigarettes with a gold tip and red paper. 20 per box.
- **NuEclipse Slims** (`nueclipse_slims`): gold (#FEA801) flip-top pack with a recessed purple (#522659) panel,
  gold diagonal and eclipse badge, "MENTHOL 100's", "RECESSED FILTER". Slim 100s with a purple recessed filter and
  gold paper. 20 per pack.

![NuEclipse Slims](docs/nueclipse.png)

- **Brickton Family Cigarettes** (`brickton_family`): flip-top pack clad in Minecraft's own brick texture (taken from
  each player's game, so it matches their texture pack; nothing of Mojang's is copied into this pack), with a cream
  "BRICKTON / FAMILY CIGARETTES" label just under the lid. Regular cigarettes with a cork tip and light red paper; the label reads "20 · FAMILY RECIPE".
  20 per pack. (The preview uses a stand-in brick texture from `tools/standins`.)

![Brickton Family Cigarettes](docs/brickton.png)

- **Fancy packs**, silly fantasy brands. 20 per pack:
  - **Dragon Puff** (`dragon_puff`): in the style of fancy Chinese packaging. Lacquer red and gold foil, a coiled
    dragon chasing a pearl, 龙烟. "Breathes fire so you don't have to." Cork tip, gold band.
  - **Pandamonium** (`pandamonium`): classic tan pack with a round badge logo: a bold, flat panda in a little gold
    tiara, smoking a bamboo stalk, with the name around the ring. "Bamboo filters". Light green filters.
  - **Kung Puff** (`kung_puff`): white menthol pack with a big teal swoosh. "Menthol kick", 100s.
  - **Lucky Stroke** (`lucky_stroke`): white pack with a red-and-navy bullseye roundel. "It's toasty."
  - **Clouds** (`holy_smokes`): off-white pack with a cream top and a gold cloud outline as the logo. Its own
    smoke: white cloud wisps while you hold or drag it, and every exhale blows a little puffy cloud that hangs in
    the air and drifts up. (The id is still `holy_smokes`, its old name, so packs players already have keep
    working.)
  - **Chaos** (`chaos`): pink-to-light-blue gradient pack with a purple dragon ouroboros (biting its own tail)
    around a glittery pink ball. Pink filter, lighter pink paper, light blue band. Its smoke comes out pink and
    light blue, each puff fading into the other colour.

![fancy packs](docs/fancy_packs.png)

## Cigars
- **Detective Reserve** (`detective_reserve`): a dark polished wooden cigar box with the outline of a magnifying
  glass carved into the lid, a brass clasp and "DETECTIVE RESERVE" stamped in gold on the front. Inside the lid is a
  cream label. 5 cigars per box. Brown leaf cigars with a gold band carrying the same magnifying glass. Thick,
  slow, blue-grey cigar smoke.

![Detective Reserve](docs/detective_reserve.png)

Cigar boxes work exactly like packs (right-click opens / closes, left-click takes a cigar out), and cigars are
lit and smoked exactly like cigarettes. They just last longer: `smoking.cigar-length-multiplier` (default 5, so
five times as long as a cigarette).

Pack sizes are under `pack-sizes:` in `config.yml`. New brands go in `items/Brand.java` plus models in `tools/`.

## Packs
Right-click opens / closes the pack (open shows the cigarettes inside). Left-click while open takes a cigarette out.

## Cigarettes
Right-click to light: needs a lighter somewhere in your inventory. Unlit cigarettes stack and can't be smoked; lit
ones don't stack. Hold right-click to take a drag (raised to the face, ember glows), let go to exhale a cloud of
smoke. It gets shorter at 75 / 50 / 25 % and ends as a butt. A lit cigarette that's just held smoulders slowly.

You can also light someone else's cigarette: right-click them with a lit lighter or your own lit cigarette, cigar or pipe.

Settings under `smoking:` in `config.yml`.

## Dork Bars
Disposable vapes with a big curved-look screen across the top, a glossy two-tone shell and **DORK** running down
the side. 7 flavours: Arcane Dragon (`dork_arcane_dragon`), Vineyard Grape (`dork_vineyard_grape`), Cherry Surprise
(`dork_cherry_surprise`), Lacka Lingonberry (`dork_lacka_lingonberry`), Melon Mash (`dork_melon_mash`), Hastey Mint
(`dork_hastey_mint`) and Lung Wrecker 5000 (`dork_lung_wrecker_5000`).

![Dork Bars](docs/dork_bars.png)

No lighter needed: hold right-click to take a hit, let go to blow a big cloud tinted with the flavour's colour.
The screen's battery and juice go down 100 / 75 / 50 / 25 %, then it's a dead Dork Bar. One lasts
`smoking.vape-length-multiplier` (default 10) times as long as a cigarette, and it doesn't run down while you just
hold it.

## Smoke tricks
Every Dork Bar hit is a smoke trick, and a cigarette or cigar exhale has a `smoking.trick-chance` (default 5%)
chance of being one instead of a normal puff. The smoker sees the trick's name on the action bar; everyone nearby
sees the smoke, in the brand's own smoke colours (a Dork Bar's is white tinted with its flavour). The 10 tricks:

- **O-Rings**: three rings, one after another, drifting forward and widening
- **Ghost**: a ball of smoke pushed out of the mouth, then snapped back in
- **French Inhale**: smoke rolls out of the mouth and curls back up into the nose
- **Dragon**: two jets blasting out of the nostrils, down and forward
- **Waterfall**: smoke pours out of the mouth to the floor and spreads out
- **Tornado**: a spinning funnel standing on the ground in front of you
- **Jellyfish**: a pulsing dome drifting forward with wavy tentacles under it
- **Bullet**: a fast, tight jet shot straight ahead that bursts at the end
- **Heart**: a heart traced in smoke, floating forward and up
- **Halo**: a ring that rises over your head and settles there

## Pipes
- **Shire Pipe** (`shire_pipe`): a long-stemmed pipe in one-piece polished orange wood, with a small round bowl and
  a stem that rises gently to the mouthpiece.
- **Cherrywood Pipe** (`cherry_pipe`): a classic bent pipe with a deep red cherrywood bowl and shank and a black stem.

![pipes](docs/pipes.png)

Right-click to light (needs a lighter somewhere in your inventory, nothing else). Hold right-click to puff, then let
go to blow out a soft puff of smoke; puff for 1.5 seconds or more and you also blow a smoke ring. A lit pipe never
burns down: it stays lit for `smoking.pipe-lit-minutes` (default 5, real time, also while you're offline), then goes
out and can be lit again. You can light someone else's pipe the same way as a cigarette.

## Flip lighters
Steel (`flip_lighter`) and purple (`flip_lighter_purple`, #522659). Both work the same:

- Right-click: open / close the lid (closing puts the flame out).
- Left-click while open: flame on / off. While lit it lights up the area around you and the light follows you
  (a real light block that everyone sees and mobs can't spawn in; only air or still water is replaced, it's put
  back as soon as you move, and any left behind by a crash are removed when the chunk loads. Set
  `lighter.server-light: false` for the old client-only light that places nothing in the world).
- Swap-hand key (F): a random trick (never the same twice in a row): **high toss** (flips end over end above your
  head), **orbit** (circles you at chest height), **around the back** (behind you and over your head), **roll**
  (up your arm, across your shoulders, down the other arm). The lighter leaves your hand and a floating copy of it
  (a display entity) flies around you, so everyone nearby sees it. The copy is never saved to the world.
  `lighter.trick-speed` in `config.yml` speeds them up or slows them down.

![lighter tricks](docs/lighter_tricks.gif)

### Mythic lighters
Five flip lighters with their own case art, coloured flame and particles (at the flame, a burst when struck, and a
trail behind every trick), an enchanted glint, and "✦ MYTHIC ✦" lore. Same controls as the others.

| Lighter | id | Flame | Particles |
|---|---|---|---|
| Inferno Drake | `flip_lighter_inferno` | crimson | embers, lava drips |
| Frostbite | `flip_lighter_frostbite` | icy white | snowflakes, frost |
| Voidheart | `flip_lighter_voidheart` | violet | portal swirl |
| Soulfire | `flip_lighter_soulfire` | soul-blue | soul flames, rising souls |
| Stormcaller | `flip_lighter_stormcaller` | white-gold | electric sparks |

![mythic lighters](docs/mythic_lighters.png)

Case art and flames: `tools/mythic.py`. Particles and sounds: `smoking/MythicEffects.java`.
- A lit lighter goes out when you put it away in your inventory, drop it or log out.

Settings under `lighter:` in `config.yml`.
