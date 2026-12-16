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

    private static final Color CIGAR_SMOKE = Color.fromRGB(150, 160, 175);
    private static final Color CIGAR_SMOKE_LIGHT = Color.fromRGB(196, 202, 212);
    private static final Color PIPE_SMOKE = Color.fromRGB(176, 170, 162);
    private static final Color PIPE_SMOKE_LIGHT = Color.fromRGB(214, 208, 198);
    private static final Color CHAOS_PINK = Color.fromRGB(255, 120, 196);
    private static final Color CHAOS_BLUE = Color.fromRGB(140, 206, 255);

    private SmokeFx() {}

    /** A pink or blue puff that fades into the other colour as it lives. */
    private static Particle.DustTransition chaos(float size) {
        boolean pink = ThreadLocalRandom.current().nextBoolean();
        return new Particle.DustTransition(pink ? CHAOS_PINK : CHAOS_BLUE, pink ? CHAOS_BLUE : CHAOS_PINK, size);
    }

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

    /**
     * Clouds exhale: a stream of white smoke from the mouth that gathers into a little puffy cloud in front of
     * the player. The cloud is respawned a few times so it hangs in the air for about a second and drifts up.
     */
    private static void cloudPuff(Player p, Location mouth, Vector dir, double dragSeconds) {
        World w = p.getWorld();
        ThreadLocalRandom r = ThreadLocalRandom.current();
        double size = 0.22 + dragSeconds * 0.09;                          // longer drag, bigger cloud
        Location centre = mouth.clone().add(dir.clone().multiply(0.9 + dragSeconds * 0.15)).add(0, 0.1, 0);
        for (int i = 0; i < 6; i++) {                                   // the stream
            Vector v = dir.clone().multiply(0.12).add(new Vector(r.nextGaussian() * 0.01, 0.01, r.nextGaussian() * 0.01));
            w.spawnParticle(Particle.WHITE_SMOKE, mouth, 0, v.getX(), v.getY(), v.getZ(), 1);
        }
        Vector flat = dir.clone().setY(0);
        if (flat.lengthSquared() < 1.0E-4) flat = new Vector(0, 0, 1);
        Vector right = flat.normalize().crossProduct(UP).normalize();
        // cloud silhouette: a few overlapping puffs side by side, the middle one tallest
        double[][] puffs = {{-0.9, 0.0, 0.45}, {-0.35, 0.25, 0.6}, {0.3, 0.18, 0.55}, {0.85, 0.0, 0.42}, {0.0, -0.15, 0.6}};
        org.bukkit.plugin.Plugin plugin = org.bukkit.plugin.java.JavaPlugin.getProvidingPlugin(SmokeFx.class);
        for (int wave = 0; wave < 4; wave++) {
            final int fw = wave;
            Runnable spawn = () -> {
                if (!p.isValid()) return;
                Location c = centre.clone().add(0, fw * 0.06, 0);       // drifts up
                int n = (int) (10 + dragSeconds * 6);
                for (int i = 0; i < n; i++) {
                    double[] pf = puffs[r.nextInt(puffs.length)];
                    double a = r.nextDouble() * Math.PI * 2, rr = Math.sqrt(r.nextDouble()) * pf[2];
                    double x = (pf[0] + Math.cos(a) * rr) * size, y = (pf[1] + Math.sin(a) * rr) * size;
                    Location at = c.clone().add(right.clone().multiply(x)).add(0, y, 0)
                            .add(dir.clone().multiply(r.nextGaussian() * 0.04));
                    w.spawnParticle(Particle.CLOUD, at, 0, 0, 1, 0, 0.004);
                }
            };
            if (wave == 0) spawn.run();
            else org.bukkit.Bukkit.getScheduler().runTaskLater(plugin, spawn, wave * 5L);
        }
    }

    /**
     * Pipe exhale: a soft, warm-grey puff. After a longer puff (1.5 s or more) you also blow a smoke ring that
     * drifts forward and widens for about a second.
     */
    private static void pipePuff(Player p, Location mouth, Vector dir, double dragSeconds) {
        World w = p.getWorld();
        ThreadLocalRandom r = ThreadLocalRandom.current();
        int puffs = 5 + (int) Math.round(dragSeconds * 5);
        for (int i = 0; i < puffs; i++) {
            double d = 0.12 + r.nextDouble() * (0.35 + dragSeconds * 0.15);
            Location at = mouth.clone().add(dir.clone().multiply(d))
                    .add(r.nextGaussian() * 0.05 * d * 3, r.nextGaussian() * 0.03 + d * 0.12, r.nextGaussian() * 0.05 * d * 3);
            w.spawnParticle(Particle.DUST, at, 1, 0.02, 0.02, 0.02, 0,
                    new Particle.DustOptions(r.nextBoolean() ? PIPE_SMOKE : PIPE_SMOKE_LIGHT, 1.0f + r.nextFloat() * 1.0f));
        }
        if (dragSeconds < 1.5) return;
        Vector fwd = dir.clone().normalize();
        Vector cross = fwd.clone().crossProduct(UP);
        final Vector side = (cross.lengthSquared() < 1.0E-4 ? new Vector(1, 0, 0) : cross).normalize();
        Vector up = side.clone().crossProduct(fwd).normalize();
        org.bukkit.plugin.Plugin plugin = org.bukkit.plugin.java.JavaPlugin.getProvidingPlugin(SmokeFx.class);
        for (int wave = 0; wave < 6; wave++) {
            final int fw = wave;
            Runnable ring = () -> {
                if (!p.isValid()) return;
                double radius = 0.12 + fw * 0.035;
                Location c = mouth.clone().add(fwd.clone().multiply(0.45 + fw * 0.16)).add(0, fw * 0.02, 0);
                int n = 16;
                for (int i = 0; i < n; i++) {
                    double a = i * Math.PI * 2 / n;
                    Location at = c.clone().add(side.clone().multiply(Math.cos(a) * radius)).add(up.clone().multiply(Math.sin(a) * radius));
                    w.spawnParticle(Particle.DUST, at, 1, 0, 0, 0, 0,
                            new Particle.DustOptions(PIPE_SMOKE_LIGHT, Math.max(0.4f, 0.9f - fw * 0.08f)));
                }
            };
            if (wave == 0) ring.run();
            else org.bukkit.Bukkit.getScheduler().runTaskLater(plugin, ring, wave * 3L);
        }
    }

    /**
     * Dork Bar exhale: a big, dense white cloud with a tint of the flavour's colour that rolls forward, spreads and
     * hangs in the air for a moment. Longer hits make bigger clouds.
     */
    static void vapeCloud(Player p, double dragSeconds, int rgb) {
        Location mouth = mouth(p);
        Vector dir = p.getEyeLocation().getDirection();
        World w = p.getWorld();
        ThreadLocalRandom r = ThreadLocalRandom.current();
        Color tint = Color.fromRGB(rgb);
        Color pale = Color.fromRGB((tint.getRed() + 255 * 2) / 3, (tint.getGreen() + 255 * 2) / 3, (tint.getBlue() + 255 * 2) / 3);
        int puffs = 10 + (int) Math.round(dragSeconds * 10);
        for (int i = 0; i < puffs; i++) {
            double d = 0.2 + r.nextDouble() * (0.6 + dragSeconds * 0.3);
            Location at = mouth.clone().add(dir.clone().multiply(d))
                    .add(r.nextGaussian() * 0.09 * d * 3, r.nextGaussian() * 0.05 + d * 0.08, r.nextGaussian() * 0.09 * d * 3);
            Color c = r.nextInt(4) == 0 ? pale : Color.fromRGB(236 + r.nextInt(20), 236 + r.nextInt(20), 240 + r.nextInt(16));
            w.spawnParticle(Particle.DUST, at, 1, 0.03, 0.03, 0.03, 0, new Particle.DustOptions(c, 1.6f + r.nextFloat() * 1.6f));
        }
        org.bukkit.plugin.Plugin plugin = org.bukkit.plugin.java.JavaPlugin.getProvidingPlugin(SmokeFx.class);
        for (int wave = 1; wave <= 3; wave++) {
            final int fw = wave;
            org.bukkit.Bukkit.getScheduler().runTaskLater(plugin, () -> {
                if (!p.isValid()) return;
                Location c = mouth.clone().add(dir.clone().multiply(0.8 + fw * 0.25 + dragSeconds * 0.2)).add(0, fw * 0.05, 0);
                for (int i = 0; i < 4 + (int) (dragSeconds * 2); i++) {
                    w.spawnParticle(Particle.DUST, c.clone().add(r.nextGaussian() * 0.25, r.nextGaussian() * 0.12, r.nextGaussian() * 0.25),
                            1, 0.05, 0.05, 0.05, 0, new Particle.DustOptions(i % 3 == 0 ? pale : Color.WHITE, 2.2f - fw * 0.35f));
                }
            }, wave * 4L);
        }
    }

    /** Glowing ember and a wisp, while drawing. */
    static void ember(Player p, SmokeStyle style) {
        Location tip = raisedTip(p);
        World w = p.getWorld();
        if (style == SmokeStyle.VAPE) return;                    // no ember: it's a vape
        if (style == SmokeStyle.PIPE) {
            // the bowl glows as you puff, and a curl of smoke rises from it
            w.spawnParticle(Particle.DUST, tip, 2, 0.03, 0.01, 0.03, 0, EMBER);
            if (ThreadLocalRandom.current().nextInt(4) == 0) w.spawnParticle(Particle.SMALL_FLAME, tip, 1, 0.01, 0.0, 0.01, 0.002);
            w.spawnParticle(Particle.DUST, tip.clone().add(0, 0.08, 0), 1, 0.02, 0.03, 0.02, 0,
                    new Particle.DustOptions(PIPE_SMOKE_LIGHT, 0.7f));
            return;
        }
        if (style == SmokeStyle.CHAOS) {
            w.spawnParticle(Particle.DUST_COLOR_TRANSITION, tip, 2, 0.02, 0.02, 0.02, 0, chaos(0.6f));
            return;
        }
        if (style == SmokeStyle.CLOUDY) {
            w.spawnParticle(Particle.DUST, tip, 1, 0.01, 0.01, 0.01, 0, EMBER);
            if (ThreadLocalRandom.current().nextInt(2) == 0) {
                w.spawnParticle(Particle.CLOUD, tip.clone().add(0, 0.04, 0), 0, 0, 1, 0, 0.012);   // drifts straight up
            }
            return;
        }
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
        if (style == SmokeStyle.CHAOS) {
            p.getWorld().spawnParticle(Particle.DUST_COLOR_TRANSITION, tip.clone().add(0, 0.06, 0), 1, 0.01, 0.03, 0.01, 0,
                    chaos(0.7f));
            return;
        }
        if (style == SmokeStyle.CLOUDY) {
            p.getWorld().spawnParticle(Particle.CLOUD, tip.clone().add(0, 0.06, 0), 0, 0, 1, 0, 0.01);
            return;
        }
        if (style == SmokeStyle.PIPE) {
            p.getWorld().spawnParticle(Particle.DUST, tip.clone().add(0, 0.1, 0), 1, 0.01, 0.04, 0.01, 0,
                    new Particle.DustOptions(PIPE_SMOKE_LIGHT, 0.8f));
            if (ThreadLocalRandom.current().nextInt(3) == 0) {
                p.getWorld().spawnParticle(Particle.SMOKE, tip.clone().add(0, 0.05, 0), 1, 0.01, 0.0, 0.01, 0.003);
            }
            return;
        }
        if (style == SmokeStyle.CIGAR) {
            p.getWorld().spawnParticle(Particle.DUST, tip.clone().add(0, 0.06, 0), 1, 0.01, 0.03, 0.01, 0,
                    new Particle.DustOptions(CIGAR_SMOKE_LIGHT, 0.9f));
            if (ThreadLocalRandom.current().nextInt(3) == 0) {
                p.getWorld().spawnParticle(Particle.DUST, tip, 1, 0.0, 0.0, 0.0, 0, EMBER);
            }
            return;
        }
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
        if (style == SmokeStyle.CLOUDY) {
            cloudPuff(p, mouth, dir, dragSeconds);
            return;
        }
        if (style == SmokeStyle.CHAOS) {
            // a swirling plume of pink and blue puffs that shift colour as they drift
            int puffs = 8 + (int) Math.round(dragSeconds * 8);
            for (int i = 0; i < puffs; i++) {
                double d = 0.15 + r.nextDouble() * (0.55 + dragSeconds * 0.25);
                double spin = d * 6 + r.nextDouble();
                Location at = mouth.clone().add(dir.clone().multiply(d))
                        .add(Math.cos(spin) * 0.12 * d * 2, Math.sin(spin) * 0.1 * d * 2 + d * 0.12, r.nextGaussian() * 0.05);
                w.spawnParticle(Particle.DUST_COLOR_TRANSITION, at, 1, 0.02, 0.02, 0.02, 0, chaos(1.0f + r.nextFloat() * 1.3f));
            }
            return;
        }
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
        if (style == SmokeStyle.PIPE) {
            pipePuff(p, mouth, dir, dragSeconds);
            return;
        }
        if (style == SmokeStyle.CIGAR) {
            // a thick, slow, blue-grey cigar plume that rolls forward and hangs in the air
            int puffs = 8 + (int) Math.round(dragSeconds * 8);
            for (int i = 0; i < puffs; i++) {
                double d = 0.15 + r.nextDouble() * (0.45 + dragSeconds * 0.2);
                Location at = mouth.clone().add(dir.clone().multiply(d))
                        .add(r.nextGaussian() * 0.07 * d * 3, r.nextGaussian() * 0.04 + d * 0.1, r.nextGaussian() * 0.07 * d * 3);
                w.spawnParticle(Particle.DUST, at, 1, 0.02, 0.02, 0.02, 0,
                        new Particle.DustOptions(r.nextBoolean() ? CIGAR_SMOKE : CIGAR_SMOKE_LIGHT, 1.4f + r.nextFloat() * 1.4f));
            }
            int lingering = 2 + (int) Math.round(dragSeconds * 1.5);
            for (int i = 0; i < lingering; i++) {
                Vector v = dir.clone().multiply(0.4).add(new Vector(0, 0.12, 0));
                w.spawnParticle(Particle.CAMPFIRE_COSY_SMOKE, mouth.clone().add(dir.clone().multiply(0.2 * i)),
                        0, v.getX(), v.getY(), v.getZ(), 0.01);
            }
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
