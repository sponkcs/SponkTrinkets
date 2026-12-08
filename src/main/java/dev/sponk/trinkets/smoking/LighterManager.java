package dev.sponk.trinkets.smoking;

import dev.sponk.trinkets.SponkTrinkets;
import dev.sponk.trinkets.items.TrinketItems;
import dev.sponk.trinkets.items.TrinketItems.LighterState;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.block.data.Levelled;
import org.bukkit.block.data.Waterlogged;
import org.bukkit.entity.Player;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.UUID;

/**
 * Everything the flip lighter does over time:
 * - tricks: the server swaps the held lighter's model one frame per tick, so everyone nearby sees it
 * - the moving light: a fake (client-side) light block at the player's head while the flame is on.
 *   Nothing is placed in the world, so nothing is left behind after a crash.
 * - flame particles, and putting the flame out when the lighter leaves the player's hands
 */
public final class LighterManager extends BukkitRunnable {

    private static final double VIEW_RANGE_SQ = 64 * 64;

    private final SponkTrinkets plugin;
    private final TrinketItems items;
    private final Map<UUID, Trick> tricks = new HashMap<>();
    private final Map<UUID, Location> lights = new HashMap<>();
    private long tick;

    private static final class Trick {
        final String type;
        final int slot;          // hotbar slot the lighter was in
        final String lighterUid;
        final int length;
        int t;
        Trick(String type, int slot, String lighterUid, int length) {
            this.type = type; this.slot = slot; this.lighterUid = lighterUid; this.length = length;
        }
    }

    public LighterManager(SponkTrinkets plugin) {
        this.plugin = plugin;
        this.items = plugin.items();
    }

    // ------------------------------------------------------------------ tricks

    public boolean isTricking(Player p) {
        return tricks.containsKey(p.getUniqueId());
    }

    /** Starts a trick with the lighter in the main hand. type = "flip" or "spin". */
    public void startTrick(Player p, String type) {
        if (isTricking(p)) return;
        ItemStack held = p.getInventory().getItemInMainHand();
        if (!items.isLighter(held)) return;
        int length = type.equals("flip") ? plugin.settings().flipTicks() : plugin.settings().spinTicks();
        tricks.put(p.getUniqueId(), new Trick(type, p.getInventory().getHeldItemSlot(), items.uid(held), length));
        p.getWorld().playSound(p.getLocation(), type.equals("flip") ? Sound.ENTITY_ITEM_PICKUP : Sound.BLOCK_CHAIN_HIT,
                SoundCategory.PLAYERS, 0.35f, 1.8f);
        stepTrick(p, tricks.get(p.getUniqueId()));
    }

    /** Advances a trick by one tick. Returns false when it is over. */
    private boolean stepTrick(Player p, Trick trick) {
        PlayerInventory inv = p.getInventory();
        ItemStack item = inv.getItem(trick.slot);
        boolean sameLighter = items.isLighter(item) && trick.lighterUid != null && trick.lighterUid.equals(items.uid(item));
        if (!sameLighter || inv.getHeldItemSlot() != trick.slot || trick.t >= trick.length) {
            if (sameLighter) {
                items.clearLighterFrame(item);
                inv.setItem(trick.slot, item);
                if (trick.t >= trick.length && trick.type.equals("flip")) {
                    p.getWorld().playSound(p.getLocation(), Sound.BLOCK_CHAIN_PLACE, SoundCategory.PLAYERS, 0.4f, 1.9f);
                }
            }
            return false;
        }
        int frame = (int) ((long) trick.t * TrinketItems.TRICK_FRAMES / trick.length);
        items.setLighterFrame(item, trick.type, frame);
        inv.setItem(trick.slot, item);
        trick.t++;
        return true;
    }

    // ------------------------------------------------------------------ flame on / off

    public void strike(Player p, EquipmentSlot hand, ItemStack lighter) {
        items.setLighterState(lighter, LighterState.LIT);
        p.getInventory().setItem(hand, lighter);
        Location at = SmokeFx.handTip(p, hand);
        p.getWorld().playSound(at, Sound.ITEM_FLINTANDSTEEL_USE, SoundCategory.PLAYERS, 0.6f, 1.4f);
        p.getWorld().spawnParticle(Particle.SMALL_FLAME, at, 3, 0.03, 0.03, 0.03, 0.01);
    }

    public void putOut(Player p, EquipmentSlot hand, ItemStack lighter) {
        items.setLighterState(lighter, LighterState.OPEN);
        p.getInventory().setItem(hand, lighter);
        p.getWorld().playSound(p.getLocation(), Sound.BLOCK_CANDLE_EXTINGUISH, SoundCategory.PLAYERS, 0.6f, 1.3f);
        if (!hasLitLighterInHand(p)) removeLight(p);
    }

    public boolean hasLitLighterInHand(Player p) {
        return items.isLighterLit(p.getInventory().getItemInMainHand()) || items.isLighterLit(p.getInventory().getItemInOffHand());
    }

    // ------------------------------------------------------------------ tick

    @Override
    public void run() {
        tick++;
        for (Player p : Bukkit.getOnlinePlayers()) {
            Trick trick = tricks.get(p.getUniqueId());
            if (trick != null && !stepTrick(p, trick)) tricks.remove(p.getUniqueId());

            if (tick % 10 == 0) extinguishStowed(p);

            boolean lit = hasLitLighterInHand(p);
            if (lit) {
                updateLight(p, tick % 20 == 0);
                if (tick % 3 == 0) flameParticles(p);
            } else if (lights.containsKey(p.getUniqueId())) {
                removeLight(p);
            }
        }
        tricks.keySet().removeIf(id -> Bukkit.getPlayer(id) == null);
        Iterator<Map.Entry<UUID, Location>> it = lights.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<UUID, Location> e = it.next();
            if (Bukkit.getPlayer(e.getKey()) == null) {
                revert(e.getValue());
                it.remove();
            }
        }
    }

    /** A lit lighter put away in the inventory goes out (no hidden burning lighters). */
    private void extinguishStowed(Player p) {
        PlayerInventory inv = p.getInventory();
        int held = inv.getHeldItemSlot();
        ItemStack[] contents = inv.getStorageContents();
        for (int i = 0; i < contents.length; i++) {
            if (i == held) continue;
            if (items.isLighterLit(contents[i])) {
                items.setLighterState(contents[i], LighterState.OPEN);
                inv.setItem(i, contents[i]);
            }
        }
    }

    private void flameParticles(Player p) {
        for (EquipmentSlot hand : new EquipmentSlot[]{EquipmentSlot.HAND, EquipmentSlot.OFF_HAND}) {
            if (items.isLighterLit(p.getInventory().getItem(hand))) {
                Location at = SmokeFx.handTip(p, hand).add(0, 0.12, 0);
                p.getWorld().spawnParticle(Particle.SMALL_FLAME, at, 1, 0.005, 0.01, 0.005, 0.002);
            }
        }
    }

    // ------------------------------------------------------------------ moving light

    private void updateLight(Player p, boolean refresh) {
        int level = plugin.settings().lighterLightLevel();
        if (level <= 0) return;
        Location target = lightSpot(p);
        Location current = lights.get(p.getUniqueId());
        if (target == null) {
            if (current != null) removeLight(p);
            return;
        }
        boolean moved = current == null || !sameBlock(current, target);
        if (moved && current != null) revert(current);
        if (moved || refresh) {
            send(target, lightData(target.getBlock(), level));
            lights.put(p.getUniqueId(), target);
        }
    }

    public void removeLight(Player p) {
        Location old = lights.remove(p.getUniqueId());
        if (old != null) revert(old);
    }

    /** Head block if it's air or water, else the feet block. */
    private static Location lightSpot(Player p) {
        Block head = p.getEyeLocation().getBlock();
        if (canHoldLight(head)) return head.getLocation();
        Block feet = p.getLocation().getBlock();
        if (canHoldLight(feet)) return feet.getLocation();
        return null;
    }

    private static boolean canHoldLight(Block b) {
        Material m = b.getType();
        if (m.isAir()) return true;
        return m == Material.WATER && b.getBlockData() instanceof Levelled l && l.getLevel() == 0;
    }

    private static BlockData lightData(Block at, int level) {
        BlockData data = Material.LIGHT.createBlockData();
        ((Levelled) data).setLevel(level);
        if (at.getType() == Material.WATER) ((Waterlogged) data).setWaterlogged(true);
        return data;
    }

    private static void send(Location loc, BlockData data) {
        World w = loc.getWorld();
        for (Player viewer : w.getPlayers()) {
            if (viewer.getLocation().distanceSquared(loc) <= VIEW_RANGE_SQ) viewer.sendBlockChange(loc, data);
        }
    }

    private static void revert(Location loc) {
        if (loc.getWorld() == null || !loc.isChunkLoaded()) return;
        send(loc, loc.getBlock().getBlockData());
    }

    private static boolean sameBlock(Location a, Location b) {
        return a.getWorld() == b.getWorld() && a.getBlockX() == b.getBlockX()
                && a.getBlockY() == b.getBlockY() && a.getBlockZ() == b.getBlockZ();
    }

    /** Shutdown: put back every real block and every lighter model. */
    public void shutdown() {
        lights.values().forEach(LighterManager::revert);
        lights.clear();
        tricks.forEach((id, trick) -> {
            Player p = Bukkit.getPlayer(id);
            if (p == null) return;
            ItemStack item = p.getInventory().getItem(trick.slot);
            if (items.isLighter(item)) {
                items.clearLighterFrame(item);
                p.getInventory().setItem(trick.slot, item);
            }
        });
        tricks.clear();
    }
}
