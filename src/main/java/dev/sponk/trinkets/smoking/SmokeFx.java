package dev.sponk.trinkets.smoking;

import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.World;
import org.bukkit.entity.Player;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.MainHand;
import org.bukkit.util.Vector;

import java.util.concurrent.ThreadLocalRandom;

/** Particle positions and effects for smoking. */
final class SmokeFx {

    private static final Particle.DustOptions EMBER = new Particle.DustOptions(Color.fromRGB(255, 104, 24), 0.45f);
    private static final Vector UP = new Vector(0, 1, 0);

    private SmokeFx() {}

    /** Just in front of the mouth. */
    static Location mouth(Player p) {
        Location eye = p.getEyeLocation();
        return eye.clone().add(eye.getDirection().multiply(0.3)).subtract(0, 0.13, 0);
    }

    /** The burning tip while the cigarette is raised to the face. */
    static Location raisedTip(Player p) {
        Location eye = p.getEyeLocation();
        return eye.clone().add(eye.getDirection().multiply(0.62)).subtract(0, 0.18, 0);
    }

    /** Roughly where the tip is while the cigarette is just held at the side. */
    static Location handTip(Player p, EquipmentSlot hand) {
        Location eye = p.getEyeLocation();
        Vector dir = eye.getDirection();
        Vector flat = dir.clone().setY(0);
        if (flat.lengthSquared() < 1.0E-4) flat = new Vector(0, 0, 1);
        Vector right = flat.normalize().crossProduct(UP).normalize();
        boolean rightHanded = p.getMainHand() == MainHand.RIGHT;
        boolean onRight = (hand == EquipmentSlot.HAND) == rightHanded;
        return eye.clone()
                .add(dir.multiply(0.45))
                .add(right.multiply(onRight ? 0.38 : -0.38))
                .subtract(0, 0.55, 0);
    }

    /** Glowing ember and a wisp, while drawing. */
    static void ember(Player p) {
        Location tip = raisedTip(p);
        World w = p.getWorld();
        w.spawnParticle(Particle.DUST, tip, 2, 0.015, 0.015, 0.015, 0, EMBER);
        if (ThreadLocalRandom.current().nextInt(3) == 0) {
            w.spawnParticle(Particle.SMOKE, tip, 1, 0.01, 0.01, 0.01, 0.005);
        }
    }

    /** Thin smoke rising from a lit cigarette held at the side. */
    static void idleWisp(Player p, EquipmentSlot hand) {
        Location tip = handTip(p, hand);
        p.getWorld().spawnParticle(Particle.SMOKE, tip, 1, 0.01, 0.0, 0.01, 0.004);
        if (ThreadLocalRandom.current().nextInt(4) == 0) {
            p.getWorld().spawnParticle(Particle.DUST, tip, 1, 0.0, 0.0, 0.0, 0, EMBER);
        }
    }

    /** A cloud blown forward from the mouth. Bigger after a longer drag. */
    static void exhale(Player p, double dragSeconds) {
        Location mouth = mouth(p);
        Vector dir = p.getEyeLocation().getDirection();
        World w = p.getWorld();
        ThreadLocalRandom r = ThreadLocalRandom.current();
        int puffs = 4 + (int) Math.round(dragSeconds * 5);
        for (int i = 0; i < puffs; i++) {
            Vector v = dir.clone().add(new Vector(r.nextGaussian() * 0.12, 0.08 + r.nextGaussian() * 0.06, r.nextGaussian() * 0.12));
            // count 0 = the offset is used as a direction and "extra" as speed
            w.spawnParticle(Particle.WHITE_SMOKE, mouth, 0, v.getX(), v.getY(), v.getZ(), 0.06 + r.nextDouble() * 0.05);
        }
        int lingering = 1 + (int) Math.round(dragSeconds);
        for (int i = 0; i < lingering; i++) {
            Vector v = dir.clone().multiply(0.6).add(new Vector(0, 0.15, 0));
            w.spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, mouth.clone().add(dir.clone().multiply(0.2 * i)),
                    0, v.getX(), v.getY(), v.getZ(), 0.015);
        }
    }
}
