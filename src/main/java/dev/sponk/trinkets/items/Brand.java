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
public record Brand(String id, String packName, String cigaretteName, String tagline, TextColor color, int defaultPackSize) {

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

    public static final Map<String, Brand> ALL = new LinkedHashMap<>();

    static {
        ALL.put(DARKVALE_CLASSIC.id(), DARKVALE_CLASSIC);
        ALL.put(PALADIN_RATION.id(), PALADIN_RATION);
        ALL.put(NUECLIPSE_SLIMS.id(), NUECLIPSE_SLIMS);
        ALL.put(BRICKTON_FAMILY.id(), BRICKTON_FAMILY);
    }

    public static Brand byId(String id) {
        return id == null ? null : ALL.get(id);
    }
}
