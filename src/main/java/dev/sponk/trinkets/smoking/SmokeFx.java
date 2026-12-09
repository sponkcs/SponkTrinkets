package dev.sponk.trinkets.smoking;

import dev.sponk.trinkets.items.Brand.SmokeStyle;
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

    /** Holy Smokes palette: gold, jade, rose, lilac, sky. */
    private static final Color[] COLOURFUL = {
            Color.fromRGB(255, 214, 102), Color.fromRGB(110, 230, 170), Color.fromRGB(255, 140, 190),
            Color.fromRGB(196, 150, 255), Color.fromRGB(120, 200, 255)};

    private SmokeFx() {}

    private static Particle.DustOptions colourful(float size) {
        Color c = COLOURFUL[ThreadLocalRandom.current().nextInt(COLOURFUL.length)];
        return new Particle.DustOptions(c, size);
    }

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
    static void ember(Player p, SmokeStyle style) {
        Location tip = raisedTip(p);
        World w = p.getWorld();
        if (style == SmokeStyle.COLOURFUL) {
            w.spawnParticle(Particle.DUST, tip, 2, 0.02, 0.02, 0.02, 0, colourful(0.5f));
            if (ThreadLocalRandom.current().nextInt(3) == 0) w.spawnParticle(Particle.WAX_ON, tip, 1, 0.03, 0.03, 0.03, 0);
            return;
        }
        w.spawnParticle(Particle.DUST, tip, 2, 0.015, 0.015, 0.015, 0, EMBER);
        if (ThreadLocalRandom.current().nextInt(3) == 0) {
            w.spawnParticle(Particle.SMOKE, tip, 1, 0.01, 0.01, 0.01, 0.005);
        }
    }

    /** Thin smoke rising from a lit cigarette held at the side. */
    static void idleWisp(Player p, EquipmentSlot hand, SmokeStyle style) {
        Location tip = handTip(p, hand);
        if (style == SmokeStyle.COLOURFUL) {
            p.getWorld().spawnParticle(Particle.DUST, tip.clone().add(0, 0.05, 0), 1, 0.01, 0.02, 0.01, 0, colourful(0.6f));
            return;
        }
        p.getWorld().spawnParticle(Particle.SMOKE, tip, 1, 0.01, 0.0, 0.01, 0.004);
        if (ThreadLocalRandom.current().nextInt(4) == 0) {
            p.getWorld().spawnParticle(Particle.DUST, tip, 1, 0.0, 0.0, 0.0, 0, EMBER);
        }
    }

    /** A cloud blown forward from the mouth. Bigger after a longer drag. */
    static void exhale(Player p, double dragSeconds, SmokeStyle style) {
        Location mouth = mouth(p);
        Vector dir = p.getEyeLocation().getDirection();
        World w = p.getWorld();
        ThreadLocalRandom r = ThreadLocalRandom.current();
        if (style == SmokeStyle.COLOURFUL) {
            // a drifting cloud of pastel puffs with a few sparkles, spread forward from the mouth
            int puffs = 6 + (int) Math.round(dragSeconds * 7);
            for (int i = 0; i < puffs; i++) {
                double d = 0.15 + r.nextDouble() * (0.5 + dragSeconds * 0.25);
                Location at = mouth.clone().add(dir.clone().multiply(d))
                        .add(r.nextGaussian() * 0.08 * d * 3, r.nextGaussian() * 0.05 + d * 0.15, r.nextGaussian() * 0.08 * d * 3);
                w.spawnParticle(Particle.DUST, at, 1, 0.02, 0.02, 0.02, 0, colourful(1.0f + r.nextFloat() * 1.2f));
            }
            w.spawnParticle(Particle.END_ROD, mouth.clone().add(dir.clone().multiply(0.4)), 2 + (int) dragSeconds,
                    0.15, 0.1, 0.15, 0.01);
            return;
        }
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
