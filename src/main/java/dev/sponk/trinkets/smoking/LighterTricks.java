package dev.sponk.trinkets.smoking;

import dev.sponk.trinkets.SponkTrinkets;
import dev.sponk.trinkets.items.TrinketItems;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.MainHand;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Lighter tricks: the lighter leaves the hand (its held model goes invisible) and a floating copy of it
 * (an item display entity) flies a path around the player, then lands back in the hand.
 * The server moves the copy every tick and the game smooths it between ticks, so everyone sees a fluid trick.
 * The copy is never saved to the world, so nothing is left behind after a crash.
 *
 * Paths are in the player's own frame: x = to their right, y = up from the feet, z = forward.
 * They follow where the player's body faces, so they move and turn with the player.
 */
public final class LighterTricks {

    public enum Type {
        HIGH_TOSS(26, "high toss"),
        ORBIT(32, "orbit"),
        AROUND_THE_BACK(30, "around the back"),
        ROLL(34, "roll");
        final int ticks;
        final String label;
        Type(int ticks, String label) { this.ticks = ticks; this.label = label; }
    }

    /** Where the lighter sits in the (right) hand, in the player's frame. */
    private static final Vector HAND = new Vector(0.36, 0.95, 0.30);
    private static final float SCALE = 0.6f;

    private final SponkTrinkets plugin;
    private final TrinketItems items;
    private final Map<UUID, Active> active = new HashMap<>();
    private final Map<UUID, Type> last = new HashMap<>();

    private static final class Active {
        final Type type;
        final int slot;
        final String uid;
        final ItemDisplay display;
        final int length;
        final TrinketItems.LighterVariant variant;
        int t;
        Active(Type type, int slot, String uid, ItemDisplay display, int length, TrinketItems.LighterVariant variant) {
            this.type = type; this.slot = slot; this.uid = uid; this.display = display; this.length = length;
            this.variant = variant;
        }
    }

    public LighterTricks(SponkTrinkets plugin) {
        this.plugin = plugin;
        this.items = plugin.items();
    }

    public boolean isTricking(Player p) {
        return active.containsKey(p.getUniqueId());
    }

    /** Starts a random trick (never the same one twice in a row) with the lighter in the main hand. */
    public void start(Player p) {
        if (isTricking(p)) return;
        PlayerInventory inv = p.getInventory();
        ItemStack held = inv.getItemInMainHand();
        if (!items.isLighter(held)) return;

        Type[] all = Type.values();
        Type type;
        do {
            type = all[ThreadLocalRandom.current().nextInt(all.length)];
        } while (type == last.get(p.getUniqueId()));
        last.put(p.getUniqueId(), type);

        int length = Math.max(8, (int) Math.round(type.ticks / plugin.settings().trickSpeed()));
        ItemStack copy = held.clone();
        items.showInHand(copy);
        final Type t0 = type;
        ItemDisplay display = p.getWorld().spawn(place(p, t0, 0), ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.setItemStack(copy);
            d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
            d.setBillboard(Display.Billboard.FIXED);
            d.setTeleportDuration(2);
            d.setInterpolationDelay(0);
            d.setInterpolationDuration(2);
            d.setTransformation(spin(t0, 0));
        });

        items.hideInHand(held);
        inv.setItemInMainHand(held);
        active.put(p.getUniqueId(), new Active(type, inv.getHeldItemSlot(), items.uid(held), display, length, items.lighterVariant(held)));
        p.getWorld().playSound(p.getLocation(), Sound.ENTITY_PLAYER_ATTACK_SWEEP, SoundCategory.PLAYERS, 0.25f, 1.9f);
    }

    /** Called every tick. */
    public void tick(Player p) {
        Active a = active.get(p.getUniqueId());
        if (a == null) return;
        PlayerInventory inv = p.getInventory();
        ItemStack item = inv.getItem(a.slot);
        boolean ok = p.isValid() && a.display.isValid() && a.display.getWorld() == p.getWorld()
                && inv.getHeldItemSlot() == a.slot && items.isLighter(item) && a.uid != null && a.uid.equals(items.uid(item));
        a.t++;
        if (!ok || a.t >= a.length) {
            finish(p, a, ok);
            return;
        }
        double prog = (double) a.t / a.length;
        a.display.setInterpolationDelay(0);
        a.display.setTransformation(spin(a.type, prog));
        Location at = place(p, a.type, prog);
        a.display.teleport(at);
        MythicEffects.trail(a.variant, at);           // mythic lighters leave a trail
    }

    /** Ends a trick early (quit, death, shutdown) and puts the lighter back in view. */
    public void cancel(Player p) {
        Active a = active.get(p.getUniqueId());
        if (a != null) finish(p, a, false);
    }

    public void cancelAll(Iterable<? extends Player> players) {
        for (Player p : players) cancel(p);
        active.values().forEach(a -> a.display.remove());
        active.clear();
    }

    private void finish(Player p, Active a, boolean caught) {
        active.remove(p.getUniqueId());
        a.display.remove();
        // put the lighter back in view, wherever it ended up in the inventory
        PlayerInventory inv = p.getInventory();
        for (int i = 0; i < inv.getSize(); i++) {
            ItemStack s = inv.getItem(i);
            if (items.isLighter(s) && a.uid != null && a.uid.equals(items.uid(s))) {
                items.showInHand(s);
                inv.setItem(i, s);
            }
        }
        if (caught) p.getWorld().playSound(p.getLocation(), Sound.BLOCK_CHAIN_PLACE, SoundCategory.PLAYERS, 0.4f, 1.9f);
    }

    // ------------------------------------------------------------------ paths

    /** World position of the lighter at progress 0..1. */
    private static Location place(Player p, Type type, double prog) {
        Vector local = path(type, prog);
        if (p.getMainHand() == MainHand.LEFT) local.setX(-local.getX());
        float yaw = p.getBodyYaw();
        double r = Math.toRadians(yaw);
        Vector forward = new Vector(-Math.sin(r), 0, Math.cos(r));
        Vector right = new Vector(-Math.cos(r), 0, -Math.sin(r));
        Location loc = p.getLocation().clone()
                .add(right.multiply(local.getX()))
                .add(0, local.getY(), 0)
                .add(forward.multiply(local.getZ()));
        loc.setYaw(yaw);
        loc.setPitch(0);
        return loc;
    }

    private static Vector path(Type type, double p) {
        return switch (type) {
            // straight up above the head and back down, a real parabola
            case HIGH_TOSS -> HAND.clone().add(new Vector(0, 4 * p * (1 - p) * 2.1, 0));
            case ORBIT -> spline(p,
                    HAND, v(0.75, 1.15, 0.05), v(0.05, 1.22, -0.75), v(-0.75, 1.15, 0.0),
                    v(-0.05, 1.12, 0.75), v(0.5, 1.02, 0.55), HAND);
            case AROUND_THE_BACK -> spline(p,
                    HAND, v(0.48, 0.9, -0.15), v(0.0, 0.88, -0.5), v(-0.48, 0.92, -0.15),
                    v(-0.4, 1.4, 0.25), v(-0.05, 2.25, 0.2), v(0.3, 1.55, 0.35), HAND);
            // up the arm, across the shoulders behind the neck, down the other arm, tossed back across
            case ROLL -> spline(p,
                    HAND, v(0.42, 1.2, 0.15), v(0.38, 1.47, 0.0), v(0.16, 1.5, -0.3), v(-0.16, 1.5, -0.3),
                    v(-0.38, 1.47, 0.0), v(-0.42, 1.2, 0.15), v(-0.36, 0.95, 0.3), v(0.0, 1.4, 0.45), HAND);
        };
    }

    /** How the lighter turns on its way round. */
    private static Transformation spin(Type type, double p) {
        float a = (float) (Math.PI * 2 * p);
        Quaternionf q = switch (type) {
            case HIGH_TOSS -> new Quaternionf().rotateX(-2 * a);                 // two flips end over end
            case ORBIT -> new Quaternionf().rotateY(3 * a);                      // spins as it circles
            case AROUND_THE_BACK -> new Quaternionf().rotateY(a).rotateZ(2 * a);
            case ROLL -> new Quaternionf().rotateZ(-3 * a);                      // rolls across the shoulders
        };
        return new Transformation(new Vector3f(), q, new Vector3f(SCALE, SCALE, SCALE), new Quaternionf());
    }

    private static Vector v(double x, double y, double z) {
        return new Vector(x, y, z);
    }

    /** Smooth curve through the points (Catmull-Rom), p = 0..1 over the whole path. */
    private static Vector spline(double p, Vector... pts) {
        int segs = pts.length - 1;
        double u = Math.min(segs - 1e-9, Math.max(0, p * segs));
        int i = (int) Math.floor(u);
        double t = u - i;
        Vector p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(segs, i + 2)];
        double t2 = t * t, t3 = t2 * t;
        return new Vector(
                cr(p0.getX(), p1.getX(), p2.getX(), p3.getX(), t, t2, t3),
                cr(p0.getY(), p1.getY(), p2.getY(), p3.getY(), t, t2, t3),
                cr(p0.getZ(), p1.getZ(), p2.getZ(), p3.getZ(), t, t2, t3));
    }

    private static double cr(double a, double b, double c, double d, double t, double t2, double t3) {
        return 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
    }
}
