package dev.sponk.trinkets.smoking;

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
public final class SmokeTask extends BukkitRunnable {

    public static final long PERIOD = 2L;

    private final SponkTrinkets plugin;
    private final TrinketItems items;
    private final Map<UUID, Drag> drags = new HashMap<>();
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
            boolean drawing = p.hasActiveItem() && items.isLit(p.getActiveItem());

            if (drawing) {
                if (drag == null) {
                    drag = new Drag(p.getActiveItemHand());
                    drags.put(p.getUniqueId(), drag);
                    p.getWorld().playSound(p.getLocation(), Sound.BLOCK_FIRE_AMBIENT, SoundCategory.PLAYERS, 0.25f, 1.9f);
                }
                drag.ticks += (int) PERIOD;
                if (drag.ticks % 4 == 0) SmokeFx.ember(p, style(p.getActiveItem()));

                ItemStack held = p.getInventory().getItem(drag.hand);
                double burnedIfStopped = items.isLit(held) ? items.burn(held) + drag.seconds() : 0;
                if (drag.seconds() >= s.maxDragSeconds() || burnedIfStopped >= s.totalDrawSeconds()) {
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

            if (secondTick) smoulder(p, s);
        }

        drags.keySet().removeIf(id -> Bukkit.getPlayer(id) == null);
    }

    /** End of a drag: exhale and shrink the cigarette. */
    private void finish(Player p, Drag drag) {
        ItemStack held = p.getInventory().getItem(drag.hand);
        if (!items.isLit(held)) return;
        SmokeFx.exhale(p, drag.seconds(), style(held));
        ItemStack after = items.addBurn(held, drag.seconds());
        p.getInventory().setItem(drag.hand, after);
        if (items.kind(after) == TrinketItems.Kind.BUTT) {
            p.getWorld().playSound(p.getLocation(), Sound.BLOCK_FIRE_EXTINGUISH, SoundCategory.PLAYERS, 0.2f, 2.0f);
        }
        int cooldown = plugin.settings().dragCooldownTicks();
        if (cooldown > 0) p.setCooldown(TrinketItems.BASE, cooldown);
    }

    /** Once a second: lit cigarettes held in either hand burn a little on their own. */
    private void smoulder(Player p, Settings s) {
        for (EquipmentSlot hand : new EquipmentSlot[]{EquipmentSlot.HAND, EquipmentSlot.OFF_HAND}) {
            ItemStack held = p.getInventory().getItem(hand);
            if (!items.isLit(held)) continue;
            SmokeFx.idleWisp(p, hand, style(held));
            if (s.idleBurnPerSecond() > 0) {
                p.getInventory().setItem(hand, items.addBurn(held, s.idleBurnPerSecond()));
            }
        }
    }

    private Brand.SmokeStyle style(ItemStack cigarette) {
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
    }
}
