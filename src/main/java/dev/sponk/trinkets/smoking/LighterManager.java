package dev.sponk.trinkets.smoking;

import dev.sponk.trinkets.SponkTrinkets;
import dev.sponk.trinkets.items.TrinketItems;
import dev.sponk.trinkets.items.TrinketItems.LighterState;
import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.NamespacedKey;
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
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.scheduler.BukkitRunnable;

import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Set;
import java.util.Iterator;
import java.util.Map;
import java.util.UUID;

/**
 * Everything the flip lighter does over time:
 * - tricks: see {@link LighterTricks} (a floating copy of the lighter flies around the player)
 * - the moving light: a light block at the player's head while the flame is on.
 *   lighter.server-light: true  = a real light block in the world (everyone sees it, mobs don't spawn in it).
 *     Only air or still water is ever replaced, and it is put back as soon as the light moves on. Each placed
 *     light is also noted in the chunk's own data, so one left behind by a crash is removed when the chunk loads.
 *   lighter.server-light: false = a fake light only players' clients see; nothing is placed in the world.
 * - flame particles, and putting the flame out when the lighter leaves the player's hands
 */
public final class LighterManager extends BukkitRunnable implements Listener {

    private static final double VIEW_RANGE_SQ = 64 * 64;

    private final SponkTrinkets plugin;
    private final TrinketItems items;
    private final LighterTricks tricks;
    /** A light we put somewhere: where, and whether it's a real block (true) or only sent to clients (false). */
    private record Light(Location loc, boolean real) { }

    private final Map<UUID, Light> lights = new HashMap<>();
    private final NamespacedKey chunkKey;
    private long tick;

    public LighterManager(SponkTrinkets plugin) {
        this.plugin = plugin;
        this.items = plugin.items();
        this.tricks = new LighterTricks(plugin);
        this.chunkKey = new NamespacedKey(plugin, "lighter_lights");
    }

    // ------------------------------------------------------------------ tricks

    public boolean isTricking(Player p) {
        return tricks.isTricking(p);
    }

    /** Swap-hand key with a lighter in the main hand. */
    public void startTrick(Player p) {
        tricks.start(p);
    }

    public void cancelTrick(Player p) {
        tricks.cancel(p);
    }

    // ------------------------------------------------------------------ flame on / off

    public void strike(Player p, EquipmentSlot hand, ItemStack lighter) {
        items.setLighterState(lighter, LighterState.LIT);
        p.getInventory().setItem(hand, lighter);
        Location at = SmokeFx.handTip(p, hand);
        p.getWorld().playSound(at, Sound.ITEM_FLINTANDSTEEL_USE, SoundCategory.PLAYERS, 0.6f, 1.4f);
        p.getWorld().spawnParticle(Particle.SMALL_FLAME, at, 3, 0.03, 0.03, 0.03, 0.01);
        MythicEffects.strike(items.lighterVariant(lighter), at);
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
            tricks.tick(p);

            if (tick % 10 == 0) extinguishStowed(p);

            boolean lit = hasLitLighterInHand(p);
            if (lit) {
                updateLight(p, tick % 20 == 0);
                if (tick % 3 == 0 && !tricks.isTricking(p)) flameParticles(p);   // no hand flame while it is in the air
            } else if (lights.containsKey(p.getUniqueId())) {
                removeLight(p);
            }
        }
        Iterator<Map.Entry<UUID, Light>> it = lights.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<UUID, Light> e = it.next();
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
            ItemStack held = p.getInventory().getItem(hand);
            if (items.isLighterLit(held)) {
                Location at = SmokeFx.handTip(p, hand).add(0, 0.12, 0);
                MythicEffects.flame(items.lighterVariant(held), at);
            }
        }
    }

    // ------------------------------------------------------------------ moving light

    private void updateLight(Player p, boolean refresh) {
        int level = plugin.settings().lighterLightLevel();
        boolean real = plugin.settings().serverLight();
        Light current = lights.get(p.getUniqueId());
        if (level <= 0) {
            if (current != null) removeLight(p);
            return;
        }
        Location target = current != null && current.real() == real && stillOurs(current) && nearby(p, current.loc())
                ? keepOrMove(p, current.loc()) : lightSpot(p);
        if (target == null) {
            if (current != null) removeLight(p);
            return;
        }
        boolean moved = current == null || current.real() != real || !sameBlock(current.loc(), target);
        if (moved && current != null) revert(current);
        if (real) {
            if (moved) {
                place(target, level);
                lights.put(p.getUniqueId(), new Light(target, true));
            }
        } else if (moved || refresh) {
            send(target, lightData(target.getBlock(), level));
            lights.put(p.getUniqueId(), new Light(target, false));
        }
    }

    /** The light stays where it is while the player's head (or feet) is still in that block. */
    private static Location keepOrMove(Player p, Location current) {
        Block head = p.getEyeLocation().getBlock();
        Block feet = p.getLocation().getBlock();
        if (sameBlock(head.getLocation(), current)) return current;
        if (canHoldLight(head)) return head.getLocation();
        if (sameBlock(feet.getLocation(), current)) return current;
        if (canHoldLight(feet)) return feet.getLocation();
        return null;
    }

    private static boolean nearby(Player p, Location loc) {
        return loc.getWorld() == p.getWorld() && loc.distanceSquared(p.getLocation()) < 9;
    }

    /** A real light is still ours if nobody replaced it (e.g. built a block there). */
    private static boolean stillOurs(Light l) {
        return !l.real() || (l.loc().isChunkLoaded() && l.loc().getBlock().getType() == Material.LIGHT);
    }

    public void removeLight(Player p) {
        Light old = lights.remove(p.getUniqueId());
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

    private void revert(Light l) {
        Location loc = l.loc();
        if (loc.getWorld() == null || !loc.isChunkLoaded()) return;     // a real one is cleaned up when the chunk loads
        if (l.real()) {
            Block b = loc.getBlock();
            if (b.getType() == Material.LIGHT) b.setBlockData(original(b.getBlockData()), false);
            forget(loc);
        } else {
            send(loc, loc.getBlock().getBlockData());
        }
    }

    /** What a light block of ours goes back to: still water if it was waterlogged, otherwise air. */
    private static BlockData original(BlockData light) {
        return light instanceof Waterlogged w && w.isWaterlogged()
                ? Material.WATER.createBlockData() : Material.AIR.createBlockData();
    }

    private void place(Location loc, int level) {
        Block b = loc.getBlock();
        b.setBlockData(lightData(b, level), false);                      // no physics: observers and redstone don't notice
        remember(loc);
    }

    // ------------------------------------------------------------------ crash safety: placed lights noted per chunk

    private static String pos(Location l) {
        return l.getBlockX() + " " + l.getBlockY() + " " + l.getBlockZ();
    }

    private Set<String> noted(Chunk c) {
        String raw = c.getPersistentDataContainer().get(chunkKey, PersistentDataType.STRING);
        Set<String> out = new HashSet<>();
        if (raw != null && !raw.isEmpty()) out.addAll(Arrays.asList(raw.split(";")));
        return out;
    }

    private void save(Chunk c, Set<String> set) {
        if (set.isEmpty()) c.getPersistentDataContainer().remove(chunkKey);
        else c.getPersistentDataContainer().set(chunkKey, PersistentDataType.STRING, String.join(";", set));
    }

    private void remember(Location loc) {
        Chunk c = loc.getChunk();
        Set<String> set = noted(c);
        if (set.add(pos(loc))) save(c, set);
    }

    private void forget(Location loc) {
        Chunk c = loc.getChunk();
        Set<String> set = noted(c);
        if (set.remove(pos(loc))) save(c, set);
    }

    /** A chunk with lights noted that nobody is holding any more (server crashed or was killed): take them out. */
    @EventHandler
    public void onChunkLoad(ChunkLoadEvent event) {
        Chunk c = event.getChunk();
        if (!c.getPersistentDataContainer().has(chunkKey)) return;
        Set<String> keep = new HashSet<>();
        for (Light l : lights.values()) {
            if (l.real() && l.loc().getWorld() == c.getWorld()
                    && l.loc().getBlockX() >> 4 == c.getX() && l.loc().getBlockZ() >> 4 == c.getZ()) keep.add(pos(l.loc()));
        }
        Set<String> set = noted(c);
        for (String s : set) {
            if (keep.contains(s)) continue;
            String[] xyz = s.split(" ");
            if (xyz.length != 3) continue;
            try {
                Block b = c.getWorld().getBlockAt(Integer.parseInt(xyz[0]), Integer.parseInt(xyz[1]), Integer.parseInt(xyz[2]));
                if (b.getType() == Material.LIGHT) b.setBlockData(original(b.getBlockData()), false);
            } catch (NumberFormatException ignored) { }
        }
        save(c, keep);
    }

    private static boolean sameBlock(Location a, Location b) {
        return a.getWorld() == b.getWorld() && a.getBlockX() == b.getBlockX()
                && a.getBlockY() == b.getBlockY() && a.getBlockZ() == b.getBlockZ();
    }

    /** Shutdown: put back every real block and every lighter model. */
    public void shutdown() {
        lights.values().forEach(this::revert);
        lights.clear();
        tricks.cancelAll(Bukkit.getOnlinePlayers());
    }
}
