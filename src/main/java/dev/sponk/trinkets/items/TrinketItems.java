package dev.sponk.trinkets.items;

import dev.sponk.trinkets.SponkTrinkets;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.Consumable;
import io.papermc.paper.datacomponent.item.consumable.ItemUseAnimation;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataContainer;
import org.bukkit.persistence.PersistentDataType;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Builds and reads every SponkTrinkets item.
 * All items are PAPER with a custom item_model from the resource pack (namespace "sponktrinkets").
 * Lit cigarettes get a long "consumable" component with the SPYGLASS animation, so holding right-click
 * raises them to the face like a spyglass, without the zoom or scope overlay. Unlit ones have no
 * consumable, so they can't be raised or smoked.
 */
@SuppressWarnings("UnstableApiUsage")
public final class TrinketItems {

    public static final String NAMESPACE = "sponktrinkets";
    public static final Material BASE = Material.PAPER;
    /** An empty model: the lighter "leaves" the hand while a trick flies it around the player. */
    public static final String EMPTY_MODEL = "empty";

    /** Lighter finishes. id = give id and model prefix (models <id>_closed / _open / _lit). */
    public enum LighterVariant {
        STEEL("flip_lighter", "Steel Flip Lighter", 0xFFFFFF, null),
        PURPLE("flip_lighter_purple", "Purple Flip Lighter", 0xB073C0, null),
        // mythic: own case art, coloured flame, particles (MythicEffects), enchant glint
        INFERNO("flip_lighter_inferno", "Inferno Drake", 0xFF5A1F, "Forged in dragonfire. Its flame never cools."),
        FROSTBITE("flip_lighter_frostbite", "Frostbite", 0x9FE3FF, "A flame so cold it burns."),
        VOIDHEART("flip_lighter_voidheart", "Voidheart", 0xC77DFF, "Lit from the far side of the End."),
        SOULFIRE("flip_lighter_soulfire", "Soulfire", 0x4FE3EC, "Every spark is a soul that got away."),
        STORMCALLER("flip_lighter_stormcaller", "Stormcaller", 0xFFD84A, "Strike it and the sky answers.");

        public final String id;
        public final String displayName;
        public final TextColor color;
        /** Flavour text; null for the plain lighters. */
        public final String flavor;
        LighterVariant(String id, String displayName, int rgb, String flavor) {
            this.id = id; this.displayName = displayName; this.color = TextColor.color(rgb); this.flavor = flavor;
        }

        public boolean mythic() {
            return flavor != null;
        }

        public static LighterVariant byId(String id) {
            for (LighterVariant v : values()) if (v.id.equals(id)) return v;
            return null;
        }
    }

    /** Pipes. id = give id and model prefix (models <id> and <id>_lit). Reusable: they go out, never burn down. */
    public enum PipeVariant {
        SHIRE("shire_pipe", "Shire Pipe", 0xE08A3C, "A long-stemmed pipe for long afternoons."),
        CHERRY("cherry_pipe", "Cherrywood Pipe", 0xB0303A, "Classic bent cherrywood. Smooth and dependable.");

        public final String id;
        public final String displayName;
        public final TextColor color;
        public final String flavor;
        PipeVariant(String id, String displayName, int rgb, String flavor) {
            this.id = id; this.displayName = displayName; this.color = TextColor.color(rgb); this.flavor = flavor;
        }

        public static PipeVariant byId(String id) {
            for (PipeVariant v : values()) if (v.id.equals(id)) return v;
            return null;
        }
    }

    public enum Kind { PACK, CIGARETTE, BUTT, LIGHTER, PIPE }

    public enum LighterState {
        CLOSED("_closed"), OPEN("_open"), LIT("_lit");
        final String suffix;
        LighterState(String suffix) { this.suffix = suffix; }
    }

    private final SponkTrinkets plugin;
    private final NamespacedKey kindKey;
    private final NamespacedKey brandKey;
    private final NamespacedKey countKey;
    private final NamespacedKey openKey;
    private final NamespacedKey litKey;
    private final NamespacedKey burnKey;
    private final NamespacedKey uidKey;
    private final NamespacedKey lighterStateKey;
    private final NamespacedKey variantKey;
    private final NamespacedKey pipeKey;
    private final NamespacedKey litUntilKey;

    public TrinketItems(SponkTrinkets plugin) {
        this.plugin = plugin;
        this.kindKey = new NamespacedKey(plugin, "kind");
        this.brandKey = new NamespacedKey(plugin, "brand");
        this.countKey = new NamespacedKey(plugin, "count");
        this.openKey = new NamespacedKey(plugin, "open");
        this.litKey = new NamespacedKey(plugin, "lit");
        this.burnKey = new NamespacedKey(plugin, "burn");
        this.uidKey = new NamespacedKey(plugin, "uid");
        this.lighterStateKey = new NamespacedKey(plugin, "lighter_state");
        this.variantKey = new NamespacedKey(plugin, "lighter_variant");
        this.pipeKey = new NamespacedKey(plugin, "pipe_variant");
        this.litUntilKey = new NamespacedKey(plugin, "lit_until");
    }

    // ------------------------------------------------------------------ builders

    public ItemStack pack(Brand brand, int count) {
        ItemStack stack = new ItemStack(BASE);
        stack.editMeta(meta -> {
            tag(meta, Kind.PACK, brand);
            meta.setMaxStackSize(1);
            meta.getPersistentDataContainer().set(countKey, PersistentDataType.INTEGER, count);
            meta.getPersistentDataContainer().set(openKey, PersistentDataType.BOOLEAN, false);
        });
        refreshPack(stack);
        return stack;
    }

    public ItemStack cigarette(Brand brand) {
        ItemStack stack = new ItemStack(BASE);
        stack.editMeta(meta -> {
            tag(meta, Kind.CIGARETTE, brand);
            meta.setMaxStackSize(20);
            meta.getPersistentDataContainer().set(litKey, PersistentDataType.BOOLEAN, false);
            meta.getPersistentDataContainer().set(burnKey, PersistentDataType.DOUBLE, 0.0);
        });
        if (brand.vape()) {          // a Dork Bar is ready to use straight away: no lighter
            light(stack);
            return stack;
        }
        refreshCigarette(stack);
        return stack;
    }

    public ItemStack butt(Brand brand) {
        ItemStack stack = new ItemStack(BASE);
        stack.editMeta(meta -> {
            tag(meta, Kind.BUTT, brand);
            meta.setMaxStackSize(64);
            meta.setItemModel(model(brand.id() + "_butt"));
            meta.itemName(Component.text(brand.vape() ? "Dead " + brand.cigaretteName() : brand.cigaretteName() + " Butt",
                    NamedTextColor.GRAY));
            meta.lore(List.of(line(brand.vape() ? "Out of juice." : brand.cigar() ? "Smoked down to the band." : "Smoked to the filter.",
                    NamedTextColor.DARK_GRAY)));
        });
        return stack;
    }

    public ItemStack lighter(LighterVariant variant) {
        ItemStack stack = new ItemStack(BASE);
        stack.editMeta(meta -> {
            tag(meta, Kind.LIGHTER, null);
            meta.getPersistentDataContainer().set(variantKey, PersistentDataType.STRING, variant.name());
            meta.setMaxStackSize(1);
            meta.getPersistentDataContainer().set(lighterStateKey, PersistentDataType.STRING, LighterState.CLOSED.name());
            meta.getPersistentDataContainer().set(uidKey, PersistentDataType.STRING, UUID.randomUUID().toString());
            meta.itemName(variant.mythic()
                    ? Component.text(variant.displayName, variant.color).decoration(TextDecoration.BOLD, true)
                    : Component.text(variant.displayName, variant.color));
            if (variant.mythic()) meta.setEnchantmentGlintOverride(true);
        });
        refreshLighter(stack);
        return stack;
    }

    public ItemStack pipe(PipeVariant variant) {
        ItemStack stack = new ItemStack(BASE);
        stack.editMeta(meta -> {
            tag(meta, Kind.PIPE, null);
            meta.setMaxStackSize(1);
            PersistentDataContainer pdc = meta.getPersistentDataContainer();
            pdc.set(pipeKey, PersistentDataType.STRING, variant.name());
            pdc.set(litKey, PersistentDataType.BOOLEAN, false);
            pdc.set(uidKey, PersistentDataType.STRING, UUID.randomUUID().toString());
        });
        refreshPipe(stack);
        return stack;
    }

    // ------------------------------------------------------------------ reading

    public Kind kind(ItemStack stack) {
        if (stack == null || stack.getType() != BASE || !stack.hasItemMeta()) return null;
        String raw = stack.getItemMeta().getPersistentDataContainer().get(kindKey, PersistentDataType.STRING);
        if (raw == null) return null;
        try {
            return Kind.valueOf(raw);
        } catch (IllegalArgumentException e) {
            return null;
        }
    }

    public boolean isTrinket(ItemStack stack) {
        return kind(stack) != null;
    }

    public boolean isLighter(ItemStack stack) {
        return kind(stack) == Kind.LIGHTER;
    }

    public Brand brand(ItemStack stack) {
        if (!isTrinket(stack)) return null;
        return Brand.byId(stack.getItemMeta().getPersistentDataContainer().get(brandKey, PersistentDataType.STRING));
    }

    public int packCount(ItemStack stack) {
        return stack.getItemMeta().getPersistentDataContainer().getOrDefault(countKey, PersistentDataType.INTEGER, 0);
    }

    public boolean isPackOpen(ItemStack stack) {
        return stack.getItemMeta().getPersistentDataContainer().getOrDefault(openKey, PersistentDataType.BOOLEAN, false);
    }

    /** A lit cigarette or cigar (burns down). Pipes are separate: see {@link #isPipeLit}. */
    public boolean isLit(ItemStack stack) {
        return kind(stack) == Kind.CIGARETTE && stack.getItemMeta().getPersistentDataContainer()
                .getOrDefault(litKey, PersistentDataType.BOOLEAN, false);
    }

    public boolean isPipe(ItemStack stack) {
        return kind(stack) == Kind.PIPE;
    }

    public boolean isPipeLit(ItemStack stack) {
        return isPipe(stack) && stack.getItemMeta().getPersistentDataContainer()
                .getOrDefault(litKey, PersistentDataType.BOOLEAN, false);
    }

    /** Anything that can be drawn on right now: a lit cigarette / cigar or a lit pipe. */
    public boolean isSmokeable(ItemStack stack) {
        return isLit(stack) || isPipeLit(stack);
    }

    /** When a lit pipe goes out (epoch millis); 0 if it isn't lit. */
    public long pipeLitUntil(ItemStack stack) {
        return stack.getItemMeta().getPersistentDataContainer().getOrDefault(litUntilKey, PersistentDataType.LONG, 0L);
    }

    public PipeVariant pipeVariant(ItemStack stack) {
        String raw = stack.getItemMeta().getPersistentDataContainer().get(pipeKey, PersistentDataType.STRING);
        try {
            return raw == null ? PipeVariant.CHERRY : PipeVariant.valueOf(raw);
        } catch (IllegalArgumentException e) {
            return PipeVariant.CHERRY;
        }
    }

    public double burn(ItemStack stack) {
        return stack.getItemMeta().getPersistentDataContainer().getOrDefault(burnKey, PersistentDataType.DOUBLE, 0.0);
    }

    /** Seconds of drawing this cigarette or cigar lasts (cigars last longer). */
    public double totalBurn(ItemStack cigarette) {
        Brand brand = brand(cigarette);
        double total = plugin.settings().totalDrawSeconds();
        if (brand == null) return total;
        if (brand.vape()) return total * plugin.settings().vapeLengthMultiplier();
        return brand.cigar() ? total * plugin.settings().cigarLengthMultiplier() : total;
    }

    public LighterState lighterState(ItemStack stack) {
        if (!isLighter(stack)) return null;
        String raw = stack.getItemMeta().getPersistentDataContainer().get(lighterStateKey, PersistentDataType.STRING);
        try {
            return raw == null ? LighterState.CLOSED : LighterState.valueOf(raw);
        } catch (IllegalArgumentException e) {
            return LighterState.CLOSED;
        }
    }

    public LighterVariant lighterVariant(ItemStack stack) {
        String raw = stack.getItemMeta().getPersistentDataContainer().get(variantKey, PersistentDataType.STRING);
        try {
            return raw == null ? LighterVariant.STEEL : LighterVariant.valueOf(raw);
        } catch (IllegalArgumentException e) {
            return LighterVariant.STEEL;
        }
    }

    public boolean isLighterLit(ItemStack stack) {
        return lighterState(stack) == LighterState.LIT;
    }

    // ------------------------------------------------------------------ changing

    public void setPackOpen(ItemStack pack, boolean open) {
        pack.editMeta(meta -> meta.getPersistentDataContainer().set(openKey, PersistentDataType.BOOLEAN, open));
        refreshPack(pack);
    }

    /** Takes one cigarette out of a pack. Returns false if the pack is empty. */
    public boolean takeFromPack(ItemStack pack) {
        int count = packCount(pack);
        if (count <= 0) return false;
        pack.editMeta(meta -> meta.getPersistentDataContainer().set(countKey, PersistentDataType.INTEGER, count - 1));
        refreshPack(pack);
        return true;
    }

    /** Lights a single cigarette (amount must be 1). Unique id so lit ones never stack; becomes smokeable. */
    public void light(ItemStack cigarette) {
        cigarette.editMeta(meta -> {
            PersistentDataContainer pdc = meta.getPersistentDataContainer();
            pdc.set(litKey, PersistentDataType.BOOLEAN, true);
            pdc.set(uidKey, PersistentDataType.STRING, UUID.randomUUID().toString());
            meta.setMaxStackSize(1);
        });
        cigarette.setData(DataComponentTypes.CONSUMABLE, Consumable.consumable()
                .consumeSeconds(100_000f)              // never finishes; SmokeTask cuts each drag short
                .animation(ItemUseAnimation.SPYGLASS)  // raised to the face
                .sound(Key.key("minecraft", "intentionally_empty"))
                .hasConsumeParticles(false)
                .build());
        refreshCigarette(cigarette);
    }

    /**
     * Adds burn time to a lit cigarette and returns the item that should now be in the hand:
     * the same cigarette (shorter), or a butt when it is finished.
     */
    public ItemStack addBurn(ItemStack cigarette, double seconds) {
        double total = totalBurn(cigarette);
        double burn = Math.min(total, burn(cigarette) + seconds);
        if (burn >= total) {
            return butt(brand(cigarette));
        }
        cigarette.editMeta(meta -> meta.getPersistentDataContainer().set(burnKey, PersistentDataType.DOUBLE, burn));
        refreshCigarette(cigarette);
        return cigarette;
    }

    /** Lights a pipe for the configured time (smoking.pipe-lit-minutes). Puffed with the same raise-to-face as cigarettes. */
    public void lightPipe(ItemStack pipe) {
        long until = System.currentTimeMillis() + (long) (plugin.settings().pipeLitMinutes() * 60_000);
        pipe.editMeta(meta -> {
            meta.getPersistentDataContainer().set(litKey, PersistentDataType.BOOLEAN, true);
            meta.getPersistentDataContainer().set(litUntilKey, PersistentDataType.LONG, until);
        });
        pipe.setData(DataComponentTypes.CONSUMABLE, Consumable.consumable()
                .consumeSeconds(100_000f)
                .animation(ItemUseAnimation.SPYGLASS)
                .sound(Key.key("minecraft", "intentionally_empty"))
                .hasConsumeParticles(false)
                .build());
        refreshPipe(pipe);
    }

    /** The pipe has gone out: back to unlit, ready to be lit again. */
    public void putOutPipe(ItemStack pipe) {
        pipe.editMeta(meta -> {
            meta.getPersistentDataContainer().set(litKey, PersistentDataType.BOOLEAN, false);
            meta.getPersistentDataContainer().remove(litUntilKey);
        });
        pipe.unsetData(DataComponentTypes.CONSUMABLE);
        refreshPipe(pipe);
    }

    public void setLighterState(ItemStack lighter, LighterState state) {
        lighter.editMeta(meta -> meta.getPersistentDataContainer().set(lighterStateKey, PersistentDataType.STRING, state.name()));
        refreshLighter(lighter);
    }

    /** Makes the lighter in the hand invisible while a trick flies a copy of it around the player. */
    public void hideInHand(ItemStack lighter) {
        lighter.editMeta(meta -> meta.setItemModel(model(EMPTY_MODEL)));
    }

    /** Puts the lighter back on its normal model (after a trick). */
    public void showInHand(ItemStack lighter) {
        refreshLighter(lighter);
    }

    public String uid(ItemStack stack) {
        return stack == null || !stack.hasItemMeta() ? null
                : stack.getItemMeta().getPersistentDataContainer().get(uidKey, PersistentDataType.STRING);
    }

    // ------------------------------------------------------------------ visuals

    private void refreshPack(ItemStack stack) {
        Brand brand = brand(stack);
        int count = packCount(stack);
        boolean open = isPackOpen(stack);
        stack.editMeta(meta -> {
            meta.setItemModel(model(brand.id() + (open ? "_pack_open" : "_pack")));
            meta.itemName(Component.text(brand.packName(), brand.color()));
            List<Component> lore = new ArrayList<>();
            lore.add(line(brand.tagline(), NamedTextColor.GRAY));
            lore.add(Component.empty());               // no count shown: packs still run out, it's just not displayed
            lore.add(line("Right-click to " + (open ? "close." : "open."), NamedTextColor.DARK_GRAY));
            if (open) lore.add(line(count > 0 ? "Left-click to take one out." : "Empty.", NamedTextColor.DARK_GRAY));
            meta.lore(lore);
        });
    }

    private void refreshCigarette(ItemStack stack) {
        Brand brand = brand(stack);
        boolean lit = isLit(stack);
        double fraction = burn(stack) / totalBurn(stack);
        String modelName;
        if (!lit) modelName = "_cigarette";
        else if (fraction < 0.25) modelName = "_cigarette_lit";
        else if (fraction < 0.50) modelName = "_cigarette_75";
        else if (fraction < 0.75) modelName = "_cigarette_50";
        else modelName = "_cigarette_25";

        if (brand.vape()) {
            stack.editMeta(meta -> {
                meta.setItemModel(model(brand.id() + modelName));
                meta.itemName(Component.text(brand.cigaretteName(), brand.color()));
                meta.lore(List.of(line(brand.tagline(), NamedTextColor.GRAY), bar(1.0 - fraction),
                        line("Hold right-click to take a hit.", NamedTextColor.DARK_GRAY)));
            });
            return;
        }
        stack.editMeta(meta -> {
            meta.setItemModel(model(brand.id() + modelName));
            meta.itemName(lit
                    ? Component.text(brand.cigaretteName() + " (Lit)", NamedTextColor.GOLD)
                    : Component.text(brand.cigaretteName(), NamedTextColor.WHITE));
            List<Component> lore = new ArrayList<>();
            lore.add(line(brand.tagline(), NamedTextColor.GRAY));
            if (lit) {
                lore.add(bar(1.0 - fraction));
                lore.add(line("Hold right-click to take a drag.", NamedTextColor.DARK_GRAY));
            } else {
                lore.add(line("Right-click to light (needs a lighter).", NamedTextColor.DARK_GRAY));
            }
            meta.lore(lore);
        });
    }

    private void refreshPipe(ItemStack stack) {
        PipeVariant variant = pipeVariant(stack);
        boolean lit = isPipeLit(stack);
        stack.editMeta(meta -> {
            meta.setItemModel(model(variant.id + (lit ? "_lit" : "")));
            meta.itemName(lit ? Component.text(variant.displayName + " (Lit)", NamedTextColor.GOLD)
                    : Component.text(variant.displayName, variant.color));
            List<Component> lore = new ArrayList<>();
            lore.add(Component.text(variant.flavor, NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, true));
            if (lit) {
                lore.add(line("Hold right-click to take a puff.", NamedTextColor.DARK_GRAY));
                lore.add(line("Stays lit for " + minutes(plugin.settings().pipeLitMinutes()) + ".", NamedTextColor.DARK_GRAY));
            } else {
                lore.add(line("Right-click to light (needs a lighter).", NamedTextColor.DARK_GRAY));
            }
            meta.lore(lore);
        });
    }

    private static String minutes(double m) {
        return m == Math.rint(m) ? (long) m + (m == 1 ? " minute" : " minutes") : m + " minutes";
    }

    private void refreshLighter(ItemStack stack) {
        LighterState state = lighterState(stack);
        LighterVariant variant = lighterVariant(stack);
        stack.editMeta(meta -> {
            meta.setItemModel(model(variant.id + state.suffix));
            List<Component> lore = new ArrayList<>();
            if (variant.mythic()) {
                lore.add(Component.text("✦ MYTHIC ✦", variant.color).decoration(TextDecoration.ITALIC, false)
                        .decoration(TextDecoration.BOLD, true));
                lore.add(Component.text(variant.flavor, NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, true));
                lore.add(Component.empty());
            }
            lore.add(line(switch (state) {
                case CLOSED -> "Closed";
                case OPEN -> "Open";
                case LIT -> "Lit";
            }, state == LighterState.LIT ? NamedTextColor.GOLD : NamedTextColor.GRAY));
            lore.add(line("Right-click to open/close.", NamedTextColor.DARK_GRAY));
            lore.add(line("Left-click (open) to strike / put out.", NamedTextColor.DARK_GRAY));
            lore.add(line("Swap-hand key (F): do a trick.", NamedTextColor.DARK_GRAY));
            meta.lore(lore);
        });
    }

    private static Component bar(double left) {
        int cells = 10;
        int full = (int) Math.ceil(Math.max(0, left) * cells);
        return line("Left: ", NamedTextColor.GRAY)
                .append(Component.text("|".repeat(full), NamedTextColor.GOLD))
                .append(Component.text("|".repeat(cells - full), NamedTextColor.DARK_GRAY));
    }

    private void tag(ItemMeta meta, Kind kind, Brand brand) {
        meta.getPersistentDataContainer().set(kindKey, PersistentDataType.STRING, kind.name());
        if (brand != null) meta.getPersistentDataContainer().set(brandKey, PersistentDataType.STRING, brand.id());
    }

    private static NamespacedKey model(String path) {
        return new NamespacedKey(NAMESPACE, path);
    }

    private static Component line(String text, NamedTextColor color) {
        return Component.text(text, color).decoration(TextDecoration.ITALIC, false);
    }
}
