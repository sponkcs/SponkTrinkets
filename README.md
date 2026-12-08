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
                                                                         # and re-renders preview.png / docs/paladin.png

Commit the new zip, put the printed sha1 in `plugins/SponkTrinkets/config.yml`, and run `/sponktrinkets reload`.
The zip is built with fixed timestamps, so the same input always gives the same sha1.

Models are built from boxes in `tools/make_pack.py` (Paladin box in `tools/paladin.py`). How each item sits in first
person, third person, the inventory and item frames is the `*_DISPLAY` tables: change a rotation, nudge or scale and
re-run.

## Commands
    /sponktrinkets list                                list every item id
    /sponktrinkets give <player> <item> [amount]       give an item (op; player = username)
    /sponktrinkets reload                              reload config.yml (op)
    /sponktrinkets pack [player]                       resend the resource pack (op)

Item ids: `flip_lighter`, and for each brand: `<brand>_pack`, `<brand>_cigarette`, `<brand>_butt`.
Messages show players by their `/nick` (display name); commands take usernames.

## Brands
- **Darkvale Classic 100s** (`darkvale_classic`): black flip-top pack, red wordmark, blood-moon emblem. 100mm
  cigarettes with a black filter, gold band and charcoal paper. 20 per pack.
- **Paladin Cigarette Ration** (`paladin_ration`): flat dark red and gold tuck-top ration box, "CIGARETTE RATION",
  "GPO STANDARD ISSUE". Regular cigarettes with a gold tip and red paper. 20 per box.

Pack sizes are under `pack-sizes:` in `config.yml`. New brands go in `items/Brand.java` plus models in `tools/`.

## Packs
Right-click opens / closes the pack (open shows the cigarettes inside). Left-click while open takes a cigarette out.

## Cigarettes
Right-click to light: needs a lighter somewhere in your inventory. Unlit cigarettes stack and can't be smoked; lit
ones don't stack. Hold right-click to take a drag (raised to the face, ember glows), let go to exhale a cloud of
smoke. It gets shorter at 75 / 50 / 25 % and ends as a butt. A lit cigarette that's just held smoulders slowly.

You can also light someone else's cigarette: right-click them with a lit lighter or your own lit cigarette.

Settings under `smoking:` in `config.yml`.

## Steel Flip Lighter
- Right-click: open / close the lid (closing puts the flame out).
- Left-click while open: flame on / off. While lit it lights up the area around you and the light follows you
  (a client-side light block, so nothing is placed in the world).
- Swap-hand key (F): toss and flip. Sneak + F: double spin. The server plays the tricks frame by frame, so everyone
  nearby sees them.
- A lit lighter goes out when you put it away in your inventory, drop it or log out.

Settings under `lighter:` in `config.yml`.
