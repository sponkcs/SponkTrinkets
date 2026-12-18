package dev.sponk.trinkets;

import dev.sponk.trinkets.items.Brand;
import org.bukkit.configuration.file.FileConfiguration;

import java.util.HashMap;
import java.util.Map;

public record Settings(
        double totalDrawSeconds,
        double maxDragSeconds,
        int dragCooldownTicks,
        double idleBurnPerSecond,
        Map<String, Integer> packSizes,
        int lighterLightLevel,
        double trickSpeed,
        boolean serverLight,
        double cigarLengthMultiplier,
        double vapeLengthMultiplier,
        double trickChance,
        double pipeLitMinutes
) {
    public static Settings load(FileConfiguration c) {
        Map<String, Integer> sizes = new HashMap<>();
        for (Brand brand : Brand.ALL.values()) {
            sizes.put(brand.id(), Math.max(1, Math.min(99, c.getInt("pack-sizes." + brand.id(), brand.defaultPackSize()))));
        }
        return new Settings(
                Math.max(1.0, c.getDouble("smoking.total-draw-seconds", 20.0)),
                Math.max(0.5, c.getDouble("smoking.max-drag-seconds", 3.0)),
                Math.max(0, c.getInt("smoking.drag-cooldown-ticks", 20)),
                Math.max(0.0, c.getDouble("smoking.idle-burn-per-second", 0.1)),
                Map.copyOf(sizes),
                Math.max(0, Math.min(15, c.getInt("lighter.light-level", 12))),
                Math.max(0.25, Math.min(4.0, c.getDouble("lighter.trick-speed", 1.0))),
                c.getBoolean("lighter.server-light", true),
                Math.max(1.0, c.getDouble("smoking.cigar-length-multiplier", 5.0)),
                Math.max(1.0, c.getDouble("smoking.vape-length-multiplier", 10.0)),
                Math.max(0.0, Math.min(1.0, c.getDouble("smoking.trick-chance", 0.05))),
                Math.max(0.1, c.getDouble("smoking.pipe-lit-minutes", 5.0))
        );
    }

    /** Cigarettes in a fresh pack of this brand. */
    public int packSize(Brand brand) {
        return packSizes.getOrDefault(brand.id(), brand.defaultPackSize());
    }
}
