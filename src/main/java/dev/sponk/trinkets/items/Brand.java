package dev.sponk.trinkets.items;

import net.kyori.adventure.text.format.TextColor;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * A cigarette/cigar brand. Each brand has its own pack, cigarette and butt models,
 * named "<id>_pack", "<id>_cigarette", "<id>_cigarette_lit", "<id>_cigarette_75",
 * "<id>_cigarette_50", "<id>_cigarette_25", "<id>_butt" and "<id>_pack_open".
 * Add new brands to {@link #ALL}.
 */
public record Brand(String id, String packName, String cigaretteName, String tagline, TextColor color, int defaultPackSize,
                    SmokeStyle smoke, boolean cigar) {

    /** How a brand's smoke looks. COLOURFUL = pastel rainbow smoke and sparkles (unused for now);
     *  CLOUDY = puffy white cloud particles, and every exhale blows a little cloud that hangs in the air;
     *  CHAOS = pink and light blue smoke that shifts between the two;
     *  CIGAR = thick, slow, blue-grey cigar smoke;
     *  PIPE = soft round puffs of warm grey pipe smoke from the bowl;
     *  VAPE = Dork Bars: big white clouds tinted with the flavour's colour. */
    public enum SmokeStyle { NORMAL, COLOURFUL, CLOUDY, CHAOS, CIGAR, PIPE, VAPE }

    public Brand(String id, String packName, String cigaretteName, String tagline, TextColor color, int defaultPackSize) {
        this(id, packName, cigaretteName, tagline, color, defaultPackSize, SmokeStyle.NORMAL, false);
    }

    public Brand(String id, String packName, String cigaretteName, String tagline, TextColor color, int defaultPackSize,
                 SmokeStyle smoke) {
        this(id, packName, cigaretteName, tagline, color, defaultPackSize, smoke, false);
    }

    /** Dork Bars (disposable vapes): no pack, no lighter, never "lit"; they run out of juice instead of burning down. */
    public boolean vape() {
        return smoke == SmokeStyle.VAPE;
    }

    /** What one of these is called in messages. */
    public String itemWord() {
        return vape() ? "Dork Bar" : cigar ? "cigar" : "cigarette";
    }

    /** "box" for cigars, "pack" for cigarettes. */
    public String container() {
        return cigar ? "box" : "pack";
    }

    public static final Brand DARKVALE_CLASSIC = new Brand(
            "darkvale_classic",
            "Darkvale Classic 100s",
            "Darkvale Classic 100",
            "Black paper · Black filter · 100mm",
            TextColor.color(0xC8202A),
            20
    );

    public static final Brand PALADIN_RATION = new Brand(
            "paladin_ration",
            "Paladin Cigarette Ration",
            "Paladin Ration Cigarette",
            "GPO Standard Issue · Gold tip",
            TextColor.color(0xD6AC54),
            20
    );

    public static final Brand NUECLIPSE_SLIMS = new Brand(
            "nueclipse_slims",
            "NuEclipse Slims",
            "NuEclipse Slim",
            "Menthol 100's · Recessed filter",
            TextColor.color(0xFEA801),
            20
    );

    public static final Brand BRICKTON_FAMILY = new Brand(
            "brickton_family",
            "Brickton Family Cigarettes",
            "Brickton Family",
            "Family recipe · Regular",
            TextColor.color(0xD0604A),
            20
    );

    // ---- fantasy brands: Dragon Puff is styled after fancy Chinese packaging
    public static final Brand DRAGON_PUFF = new Brand("dragon_puff", "Dragon Puff", "Dragon Puff",
            "Golden scale blend · Breathes fire so you don't have to", TextColor.color(0xE0B050), 20);
    // ---- styled after classic American packs
    public static final Brand PANDAMONIUM = new Brand("pandamonium", "Pandamonium", "Pandamonium",
            "Bamboo blend · Bamboo filters", TextColor.color(0xE2C478), 20);
    public static final Brand KUNG_PUFF = new Brand("kung_puff", "Kung Puff", "Kung Puff 100",
            "Menthol kick · 100's · Hi-yah!", TextColor.color(0x22B5B5), 20);
    public static final Brand LUCKY_STROKE = new Brand("lucky_stroke", "Lucky Stroke", "Lucky Stroke",
            "It's toasty", TextColor.color(0xE04040), 20);
    /** "Clouds". The id stays holy_smokes so packs players already have keep working. */
    public static final Brand HOLY_SMOKES = new Brand("holy_smokes", "Clouds", "Cloud",
            "Blow your own clouds", TextColor.color(0xE8C060), 20, SmokeStyle.CLOUDY);

    public static final Brand CHAOS = new Brand("chaos", "Chaos", "Chaos",
            "Pink & blue chaos, lightly filtered", TextColor.color(0xFF8AC8), 20, SmokeStyle.CHAOS);

    // ---- cigars: 5 per box, last longer (smoking.cigar-length-multiplier), same controls
    public static final Brand DETECTIVE_RESERVE = new Brand("detective_reserve", "Detective Reserve Cigar Box",
            "Detective Reserve Cigar", "\u201cDa bestest\u201d \u2014 Bolumbo", TextColor.color(0xD8B060), 5, SmokeStyle.CIGAR, true);

    // ---- Dork Bars: disposable vapes, 7 flavours. Hold right-click to take a hit; no lighter needed.
    private static Brand dork(String flavour, String tagline, int rgb) {
        String id = "dork_" + flavour.toLowerCase(java.util.Locale.ROOT).replaceAll("[^a-z0-9]+", "_").replaceAll("_+$", "");
        return new Brand(id, "", flavour + " Dork Bar", tagline, TextColor.color(rgb), 1, SmokeStyle.VAPE, false);
    }

    public static final Brand DORK_ARCANE_DRAGON = dork("Arcane Dragon", "Dragonfruit with a hint of sorcery", 0xA45CFF);
    public static final Brand DORK_VINEYARD_GRAPE = dork("Vineyard Grape", "Deep purple grape, straight off the vine", 0x5B2A86);
    public static final Brand DORK_CHERRY_SURPRISE = dork("Cherry Surprise", "The surprise is more cherry", 0xE0213F);
    public static final Brand DORK_LACKA_LINGONBERRY = dork("Lacka Lingonberry", "Tart little forest berries", 0xFF4F7B);
    public static final Brand DORK_MELON_MASH = dork("Melon Mash", "Watermelon and honeydew, mashed together", 0x5ED46A);
    public static final Brand DORK_HASTEY_MINT = dork("Hastey Mint", "Icy mint in a hurry", 0x6FF0D8);
    public static final Brand DORK_LUNG_WRECKER = dork("Lung Wrecker 5000", "Not recommended by anyone", 0x7CFF2E);

    public static final Map<String, Brand> ALL = new LinkedHashMap<>();

    static {
        ALL.put(DARKVALE_CLASSIC.id(), DARKVALE_CLASSIC);
        ALL.put(PALADIN_RATION.id(), PALADIN_RATION);
        ALL.put(NUECLIPSE_SLIMS.id(), NUECLIPSE_SLIMS);
        ALL.put(BRICKTON_FAMILY.id(), BRICKTON_FAMILY);
        ALL.put(DRAGON_PUFF.id(), DRAGON_PUFF);
        ALL.put(PANDAMONIUM.id(), PANDAMONIUM);
        ALL.put(KUNG_PUFF.id(), KUNG_PUFF);
        ALL.put(LUCKY_STROKE.id(), LUCKY_STROKE);
        ALL.put(HOLY_SMOKES.id(), HOLY_SMOKES);
        ALL.put(CHAOS.id(), CHAOS);
        ALL.put(DETECTIVE_RESERVE.id(), DETECTIVE_RESERVE);
        for (Brand b : new Brand[]{DORK_ARCANE_DRAGON, DORK_VINEYARD_GRAPE, DORK_CHERRY_SURPRISE, DORK_LACKA_LINGONBERRY,
                DORK_MELON_MASH, DORK_HASTEY_MINT, DORK_LUNG_WRECKER}) ALL.put(b.id(), b);
    }

    public static Brand byId(String id) {
        return id == null ? null : ALL.get(id);
    }
}
