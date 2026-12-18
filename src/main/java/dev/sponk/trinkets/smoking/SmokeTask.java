package dev.sponk.trinkets.smoking;

import org.bukkit.Color;
import java.util.concurrent.ThreadLocalRandom;
import dev.sponk.trinkets.SponkTrinkets;
import dev.sponk.trinkets.Settings;
import dev.sponk.trinkets.items.Brand;
import dev.sponk.trinkets.items.TrinketItems;
import org.bukkit.Bukkit;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.entity.Player;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Watches everyone holding a lit cigarette.
 * Holding right-click = a drag: ember particles, burn time adds up. Letting go (or hitting the
 * max drag length) = exhale, and the cigarette is swapped for its next, shorter model.
 * A lit cigarette that is just held smoulders slowly and gives off a thin wisp.
 */
public final class SmokeTask extends BukkitRunnable implements Listener {

    public static final long PERIOD = 2L;

    private final SponkTrinkets plugin;
    private final TrinketItems items;
    private final Map<UUID, Drag> drags = new HashMap<>();
    /**
     * Burn time not yet written to the cigarette, by cigarette id. Rewriting the item makes Minecraft pop its name
     * up over the hotbar, so the item is only rewritten when it visibly shrinks (or is put away / dropped / logged out).
     */
    private final Map<String, Double> pending = new HashMap<>();
    private long tick;

    private static final class Drag {
        final EquipmentSlot hand;
        int ticks;
        Drag(EquipmentSlot hand) { this.hand = hand; }
        double seconds() { return ticks / 20.0; }
    }

    public SmokeTask(SponkTrinkets plugin) {
        this.plugin = plugin;
        this.items = plugin.items();
    }

    @Override
    public void run() {
        tick += PERIOD;
        Settings s = plugin.settings();
        boolean secondTick = tick % 20 == 0;

        for (Player p : Bukkit.getOnlinePlayers()) {
            Drag drag = drags.get(p.getUniqueId());
            boolean drawing = p.hasActiveItem() && items.isSmokeable(p.getActiveItem());

            if (drawing) {
                if (drag == null) {
                    drag = new Drag(p.getActiveItemHand());
                    drags.put(p.getUniqueId(), drag);
                    p.getWorld().playSound(p.getLocation(), Sound.BLOCK_FIRE_AMBIENT, SoundCategory.PLAYERS, 0.25f, 1.9f);
                }
                drag.ticks += (int) PERIOD;
                if (drag.ticks % 4 == 0) SmokeFx.ember(p, style(p.getActiveItem()));

                ItemStack held = p.getInventory().getItem(drag.hand);
                if (items.isPipeLit(held)) {
                    if (drag.seconds() >= s.maxDragSeconds()) {
                        p.clearActiveItem();
                        finish(p, drag);
                        drags.remove(p.getUniqueId());
                    }
                    continue;
                }
                double burnedIfStopped = items.isLit(held) ? items.burn(held) + pendingFor(held) + drag.seconds() : 0;
                if (drag.seconds() >= s.maxDragSeconds() || (items.isLit(held) && burnedIfStopped >= items.totalBurn(held))) {
                    p.clearActiveItem();
                    finish(p, drag);
                    drags.remove(p.getUniqueId());
                }
                continue;
            }

            if (drag != null) {
                finish(p, drag);
                drags.remove(p.getUniqueId());
            }

            if (secondTick) {
                smoulder(p, s);
                flushStowed(p);
            }
        }

        if (tick % 20 == 0) {
            for (Player p : Bukkit.getOnlinePlayers()) pipesGoOut(p);
        }

        drags.keySet().removeIf(id -> Bukkit.getPlayer(id) == null);
    }

    /** End of a drag: exhale and shrink the cigarette. */
    private void finish(Player p, Drag drag) {
        ItemStack held = p.getInventory().getItem(drag.hand);
        if (items.isPipeLit(held)) {
            SmokeFx.exhale(p, drag.seconds(), Brand.SmokeStyle.PIPE);
            int cooldown = plugin.settings().dragCooldownTicks();
            if (cooldown > 0) p.setCooldown(TrinketItems.BASE, cooldown);
            return;
        }
        if (!items.isLit(held)) return;
        Brand heldBrand = items.brand(held);
        if (heldBrand != null && heldBrand.vape()) {
            // every Dork Bar hit is a smoke trick
            SmokeTricks.play(plugin, p, SmokeTricks.random(), trickPalette(heldBrand));
        } else if (ThreadLocalRandom.current().nextDouble() < plugin.settings().trickChance()) {
            SmokeTricks.play(plugin, p, SmokeTricks.random(), trickPalette(heldBrand));
        } else {
            SmokeFx.exhale(p, drag.seconds(), style(held));
        }
        burn(p, drag.hand, held, drag.seconds());
        int cooldown = plugin.settings().dragCooldownTicks();
        if (cooldown > 0) p.setCooldown(TrinketItems.BASE, cooldown);
    }

    /** Once a second: lit cigarettes held in either hand burn a little on their own. */
    private void smoulder(Player p, Settings s) {
        for (EquipmentSlot hand : new EquipmentSlot[]{EquipmentSlot.HAND, EquipmentSlot.OFF_HAND}) {
            ItemStack held = p.getInventory().getItem(hand);
            if (items.isPipeLit(held)) {
                SmokeFx.idleWisp(p, hand, Brand.SmokeStyle.PIPE);
                continue;
            }
            if (!items.isLit(held)) continue;
            Brand heldBrand = items.brand(held);
            if (heldBrand != null && heldBrand.vape()) continue;          // a Dork Bar does nothing until you hit it
            SmokeFx.idleWisp(p, hand, style(held));
            if (s.idleBurnPerSecond() > 0) burn(p, hand, held, s.idleBurnPerSecond());
        }
    }

    /** Lit pipes anywhere in the inventory go out once their time is up (time keeps running while offline). */
    private void pipesGoOut(Player p) {
        long now = System.currentTimeMillis();
        PlayerInventory inv = p.getInventory();
        for (int i = 0; i < inv.getSize(); i++) {
            ItemStack s = inv.getItem(i);
            if (!items.isPipeLit(s) || items.pipeLitUntil(s) > now) continue;
            if (p.hasActiveItem() && s.equals(p.getActiveItem())) p.clearActiveItem();
            items.putOutPipe(s);
            inv.setItem(i, s);
            p.getWorld().playSound(p.getLocation(), Sound.BLOCK_FIRE_EXTINGUISH, SoundCategory.PLAYERS, 0.15f, 1.8f);
            p.sendActionBar(net.kyori.adventure.text.Component.text("Your " + items.pipeVariant(s).displayName
                    + " has gone out. Right-click to light it again.", net.kyori.adventure.text.format.NamedTextColor.GRAY));
        }
    }

    // ---------------------------------------------------------------- burn bookkeeping

    private double pendingFor(ItemStack cigarette) {
        String uid = items.uid(cigarette);
        return uid == null ? 0 : pending.getOrDefault(uid, 0.0);
    }

    /** 0..4: which model the cigarette shows (full, 75, 50, 25, butt). */
    private static int stage(double burned, double total) {
        return (int) Math.min(4, Math.floor(burned / total * 4));
    }

    /** Adds burn; only rewrites the item (and so only pops its name up) when it changes stage. */
    private void burn(Player p, EquipmentSlot hand, ItemStack held, double seconds) {
        String uid = items.uid(held);
        double stored = items.burn(held);
        double pend = (uid == null ? 0 : pending.getOrDefault(uid, 0.0)) + seconds;
        double total = items.totalBurn(held);
        if (uid != null && stage(stored, total) == stage(stored + pend, total)) {
            pending.put(uid, pend);
            return;
        }
        if (uid != null) pending.remove(uid);
        ItemStack after = items.addBurn(held, pend);
        p.getInventory().setItem(hand, after);
        if (items.kind(after) == TrinketItems.Kind.BUTT) {
            p.getWorld().playSound(p.getLocation(), Sound.BLOCK_FIRE_EXTINGUISH, SoundCategory.PLAYERS, 0.2f, 2.0f);
        }
    }

    /** Writes the pending burn onto a stack (may turn it into a butt). */
    private ItemStack flush(ItemStack cigarette) {
        String uid = items.uid(cigarette);
        Double pend = uid == null ? null : pending.remove(uid);
        return pend == null ? cigarette : items.addBurn(cigarette, pend);
    }

    /** Lit cigarettes put away in the inventory get their burn saved. */
    private void flushStowed(Player p) {
        PlayerInventory inv = p.getInventory();
        ItemStack[] contents = inv.getStorageContents();
        for (int i = 0; i < contents.length; i++) {
            if (i == inv.getHeldItemSlot() || !items.isLit(contents[i])) continue;
            if (pendingFor(contents[i]) > 0) inv.setItem(i, flush(contents[i]));
        }
    }

    private void flushAll(Player p) {
        PlayerInventory inv = p.getInventory();
        for (int i = 0; i < inv.getSize(); i++) {
            ItemStack s = inv.getItem(i);
            if (items.isLit(s) && pendingFor(s) > 0) inv.setItem(i, flush(s));
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        Drag drag = drags.remove(event.getPlayer().getUniqueId());
        if (drag != null) finish(event.getPlayer(), drag);
        flushAll(event.getPlayer());
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onDrop(PlayerDropItemEvent event) {
        ItemStack stack = event.getItemDrop().getItemStack();
        if (items.isLit(stack) && pendingFor(stack) > 0) event.getItemDrop().setItemStack(flush(stack));
    }

    /** Smoke-trick colours: the brand's own smoke, or for a Dork Bar white with a tint of the flavour. */
    private static SmokeTricks.Palette trickPalette(Brand brand) {
        Brand.SmokeStyle style = brand == null ? Brand.SmokeStyle.NORMAL : brand.smoke();
        return switch (style) {
            case VAPE -> {
                Color t = Color.fromRGB(brand.color().value());
                yield SmokeTricks.Palette.of(Color.fromRGB(245, 245, 250),
                        Color.fromRGB((t.getRed() + 255) / 2, (t.getGreen() + 255) / 2, (t.getBlue() + 255) / 2));
            }
            case CHAOS -> new SmokeTricks.Palette(Color.fromRGB(255, 120, 196), Color.fromRGB(140, 206, 255), true);
            case CLOUDY -> SmokeTricks.Palette.of(Color.fromRGB(250, 250, 252), Color.fromRGB(230, 234, 240));
            case CIGAR -> SmokeTricks.Palette.of(Color.fromRGB(150, 160, 175), Color.fromRGB(196, 202, 212));
            default -> SmokeTricks.Palette.of(Color.fromRGB(214, 214, 218), Color.fromRGB(180, 180, 186));
        };
    }

    private Brand.SmokeStyle style(ItemStack cigarette) {
        if (items.isPipe(cigarette)) return Brand.SmokeStyle.PIPE;
        Brand brand = items.brand(cigarette);
        return brand == null ? Brand.SmokeStyle.NORMAL : brand.smoke();
    }

    /** Called on shutdown so nobody loses a drag mid-way. */
    public void finishAll() {
        drags.forEach((id, drag) -> {
            Player p = Bukkit.getPlayer(id);
            if (p != null) finish(p, drag);
        });
        drags.clear();
        Bukkit.getOnlinePlayers().forEach(this::flushAll);
    }
}
