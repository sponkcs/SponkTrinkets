package dev.sponk.trinkets.smoking;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.World;
import org.bukkit.entity.Player;
import org.bukkit.plugin.Plugin;
import org.bukkit.scheduler.BukkitRunnable;
import org.bukkit.util.Vector;

import java.util.concurrent.ThreadLocalRandom;

/**
 * Smoke tricks: short particle animations everyone nearby can see, played instead of a normal exhale.
 * Every Dork Bar hit is a trick; cigarettes and cigars have a small chance (smoking.trick-chance).
 * Each runs as its own short task (at most about 1.5 s) and stops early if the player leaves.
 */
public final class SmokeTricks {

    public enum Trick {
        O_RINGS("O-Rings"), GHOST("Ghost"), FRENCH_INHALE("French Inhale"), DRAGON("Dragon"),
        WATERFALL("Waterfall"), TORNADO("Tornado"), JELLYFISH("Jellyfish"), BULLET("Bullet"),
        HEART("Heart"), HALO("Halo");

        public final String displayName;

        Trick(String displayName) {
            this.displayName = displayName;
        }
    }

    /** The two colours a trick's smoke is drawn in (picked at random per particle), or a pink/blue shift for Chaos. */
    public record Palette(Color a, Color b, boolean shifting) {
        public static Palette of(Color a, Color b) {
            return new Palette(a, b, false);
        }
    }

    private SmokeTricks() { }

    public static Trick random() {
        Trick[] all = Trick.values();
        return all[ThreadLocalRandom.current().nextInt(all.length)];
    }

    /** Plays a trick from the player's mouth and tells them which one it was. */
    public static void play(Plugin plugin, Player p, Trick trick, Palette pal) {
        p.sendActionBar(Component.text("✦ " + trick.displayName + " ✦", TextColor.color(pal.a().asRGB())));
        Location mouth = SmokeFx.mouth(p);
        Vector look = p.getEyeLocation().getDirection().normalize();
        Vector fwd = look.clone().setY(0);
        if (fwd.lengthSquared() < 1.0E-4) fwd = new Vector(0, 0, 1);
        fwd.normalize();
        Vector side = fwd.clone().crossProduct(new Vector(0, 1, 0)).normalize();
        Vector up = new Vector(0, 1, 0);
        Frame f = new Frame(p, mouth, look, fwd, side, up, pal);
        int length = switch (trick) {
            case O_RINGS -> 26;
            case GHOST -> 20;
            case FRENCH_INHALE -> 22;
            case DRAGON -> 18;
            case WATERFALL -> 28;
            case TORNADO -> 32;
            case JELLYFISH -> 30;
            case BULLET -> 12;
            case HEART -> 26;
            case HALO -> 30;
        };
        new BukkitRunnable() {
            int t = 0;

            @Override
            public void run() {
                if (!p.isValid() || t >= length) {
                    cancel();
                    return;
                }
                switch (trick) {
                    case O_RINGS -> oRings(f, t);
                    case GHOST -> ghost(f, t);
                    case FRENCH_INHALE -> frenchInhale(f, t);
                    case DRAGON -> dragon(f, t);
                    case WATERFALL -> waterfall(f, t);
                    case TORNADO -> tornado(f, t);
                    case JELLYFISH -> jellyfish(f, t);
                    case BULLET -> bullet(f, t);
                    case HEART -> heart(f, t);
                    case HALO -> halo(f, t);
                }
                t++;
            }
        }.runTaskTimer(plugin, 0L, 1L);
    }

    /** Where the trick started and which way the player was facing. */
    private record Frame(Player p, Location mouth, Vector look, Vector fwd, Vector side, Vector up, Palette pal) {
        World w() {
            return mouth.getWorld();
        }

        Location at(Location base, double f, double s, double u) {
            return base.clone().add(look.clone().multiply(f)).add(side.clone().multiply(s)).add(up.clone().multiply(u));
        }
    }

    // ------------------------------------------------------------------ drawing

    private static void puff(Frame f, Location at, float size) {
        ThreadLocalRandom r = ThreadLocalRandom.current();
        Palette pal = f.pal();
        if (pal.shifting()) {
            boolean a = r.nextBoolean();
            f.w().spawnParticle(Particle.DUST_COLOR_TRANSITION, at, 1, 0.01, 0.01, 0.01, 0,
                    new Particle.DustTransition(a ? pal.a() : pal.b(), a ? pal.b() : pal.a(), size));
        } else {
            f.w().spawnParticle(Particle.DUST, at, 1, 0.01, 0.01, 0.01, 0,
                    new Particle.DustOptions(r.nextInt(3) == 0 ? pal.b() : pal.a(), size));
        }
    }

    /** A ring facing the way the player looked. */
    private static void ring(Frame f, Location centre, double radius, int points, float size) {
        Vector ringUp = f.side().clone().crossProduct(f.look()).normalize();
        for (int i = 0; i < points; i++) {
            double a = i * Math.PI * 2 / points;
            puff(f, centre.clone().add(f.side().clone().multiply(Math.cos(a) * radius))
                    .add(ringUp.clone().multiply(Math.sin(a) * radius)), size);
        }
    }

    // ------------------------------------------------------------------ the ten tricks

    /** Three smoke rings, one after another, drifting forward and widening. */
    private static void oRings(Frame f, int t) {
        for (int k = 0; k < 3; k++) {
            int age = t - k * 6;
            if (age < 0 || age > 14) continue;
            Location c = f.at(f.mouth(), 0.35 + age * 0.13, 0, age * 0.01);
            ring(f, c, 0.1 + age * 0.016, 16, Math.max(0.5f, 1.0f - age * 0.03f));
        }
    }

    /** A ball of smoke pushed out of the mouth, then snapped back in. */
    private static void ghost(Frame f, int t) {
        double dist = t < 10 ? 0.25 + t * 0.045 : 0.7 - (t - 10) * 0.07;
        double radius = t < 10 ? 0.05 + t * 0.018 : Math.max(0.03, 0.23 - (t - 10) * 0.022);
        Location c = f.at(f.mouth(), Math.max(0.12, dist), 0, 0);
        ThreadLocalRandom r = ThreadLocalRandom.current();
        for (int i = 0; i < 10; i++) {
            Vector v = new Vector(r.nextGaussian(), r.nextGaussian(), r.nextGaussian()).normalize().multiply(radius * r.nextDouble(0.6, 1.0));
            puff(f, c.clone().add(v), 1.1f);
        }
    }

    /** Smoke rolls out of the mouth and curls back up into the nose. */
    private static void frenchInhale(Frame f, int t) {
        Location mouth = SmokeFx.mouth(f.p());
        Vector look = f.p().getEyeLocation().getDirection().normalize();
        for (int i = 0; i < 6; i++) {
            double s = ((t * 0.06) + i * 0.17) % 1.0;                     // 0 = mouth, 1 = nose
            double out = Math.sin(s * Math.PI) * 0.22;
            Location at = mouth.clone().add(look.clone().multiply(0.05 + out)).add(0, s * 0.14 + Math.sin(s * Math.PI) * 0.05, 0);
            puff(f, at, 0.7f);
        }
    }

    /** Two jets of smoke blasting out of the nostrils, down and forward. */
    private static void dragon(Frame f, int t) {
        Location nose = SmokeFx.mouth(f.p()).add(0, 0.12, 0);
        Vector look = f.p().getEyeLocation().getDirection().normalize();
        ThreadLocalRandom r = ThreadLocalRandom.current();
        for (int jet : new int[]{-1, 1}) {
            Vector dir = look.clone().add(f.side().clone().multiply(jet * 0.35)).add(new Vector(0, -0.55, 0)).normalize();
            for (int i = 0; i < 5; i++) {
                double s = r.nextDouble() * Math.min(1.2, 0.2 + t * 0.08);
                Location at = nose.clone().add(f.side().clone().multiply(jet * 0.04)).add(dir.clone().multiply(s))
                        .add(r.nextGaussian() * 0.03 * s * 3, r.nextGaussian() * 0.03 * s * 3, r.nextGaussian() * 0.03 * s * 3);
                puff(f, at, 0.7f + (float) s * 0.6f);
            }
        }
    }

    /** Smoke pours out of the mouth, falls to the floor and spreads out. */
    private static void waterfall(Frame f, int t) {
        Location lip = f.at(f.mouth(), 0.2, 0, 0);
        double feet = f.p().getLocation().getY();
        double drop = lip.getY() - feet;
        ThreadLocalRandom r = ThreadLocalRandom.current();
        for (int i = 0; i < 6; i++) {
            double s = Math.min(1.0, r.nextDouble() * (t * 0.06));
            Location at = lip.clone().add(f.fwd().clone().multiply(0.1 + s * 0.15)).subtract(0, s * drop, 0)
                    .add(r.nextGaussian() * 0.04, 0, r.nextGaussian() * 0.04);
            puff(f, at, 0.9f);
        }
        if (t > 12) {                                                     // pooling at the bottom
            Location pool = lip.clone().add(f.fwd().clone().multiply(0.25));
            pool.setY(feet + 0.1);
            double rad = Math.min(0.9, (t - 12) * 0.06);
            for (int i = 0; i < 8; i++) {
                double a = r.nextDouble() * Math.PI * 2, d = r.nextDouble() * rad;
                puff(f, pool.clone().add(Math.cos(a) * d, 0, Math.sin(a) * d), 1.2f);
            }
        }
    }

    /** A spinning funnel of smoke standing on the ground in front of you. */
    private static void tornado(Frame f, int t) {
        Location base = f.p().getLocation().add(f.fwd().clone().multiply(1.6));
        double grow = Math.min(1.0, t / 10.0);
        for (int i = 0; i < 14; i++) {
            double h = i / 13.0 * 1.8 * grow;
            double rad = 0.08 + h * 0.3;
            double a = t * 0.55 + i * 0.9;
            puff(f, base.clone().add(Math.cos(a) * rad, h, Math.sin(a) * rad), 0.8f + (float) h * 0.4f);
        }
    }

    /** A smoke dome drifting forward with wavy tentacles trailing under it. */
    private static void jellyfish(Frame f, int t) {
        Location c = f.at(f.mouth(), 0.5 + t * 0.06, 0, 0.1 + t * 0.012);
        double rad = 0.18 + Math.min(0.12, t * 0.008) + Math.sin(t * 0.6) * 0.03;      // it pulses
        for (int i = 0; i < 12; i++) {
            double a = i * Math.PI * 2 / 12;
            for (double lat : new double[]{0.0, 0.5, 0.9}) {
                double r = rad * Math.cos(lat);
                puff(f, c.clone().add(Math.cos(a) * r, rad * Math.sin(lat) * 0.8, Math.sin(a) * r), 0.7f);
            }
        }
        for (int k = 0; k < 5; k++) {
            double a = k * Math.PI * 2 / 5;
            for (int s = 1; s <= 4; s++) {
                double wave = Math.sin(t * 0.5 + s * 0.9 + k) * 0.05;
                puff(f, c.clone().add(Math.cos(a) * rad * 0.7 + wave, -s * 0.1, Math.sin(a) * rad * 0.7 + wave), 0.5f);
            }
        }
    }

    /** A fast, tight jet of smoke shot straight ahead. */
    private static void bullet(Frame f, int t) {
        for (int i = 0; i < 8; i++) {
            double d = 0.3 + t * 0.45 + i * 0.06;
            puff(f, f.at(f.mouth(), d, 0, 0), 0.9f);
        }
        if (t == 11) {                                                    // a little burst where it ends
            Location end = f.at(f.mouth(), 0.3 + 12 * 0.45, 0, 0);
            ThreadLocalRandom r = ThreadLocalRandom.current();
            for (int i = 0; i < 12; i++) puff(f, end.clone().add(r.nextGaussian() * 0.15, r.nextGaussian() * 0.15, r.nextGaussian() * 0.15), 1.4f);
        }
    }

    /** A heart drawn in smoke, floating forward and up. */
    private static void heart(Frame f, int t) {
        Location c = f.at(f.mouth(), 0.8 + t * 0.03, 0, 0.05 + t * 0.01);
        double size = 0.022 + Math.min(0.006, t * 0.0005);
        int drawn = Math.min(40, 8 + t * 3);                              // traced out, then held
        for (int i = 0; i < drawn; i += 2) {
            double a = i * Math.PI * 2 / 40;
            double x = 16 * Math.pow(Math.sin(a), 3);
            double y = 13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a);
            puff(f, c.clone().add(f.side().clone().multiply(x * size)).add(0, y * size, 0), 0.8f);
        }
    }

    /** A ring that rises up over your head and settles there as a halo. */
    private static void halo(Frame f, int t) {
        Location eye = f.p().getEyeLocation();
        Location c;
        double rad;
        if (t < 14) {
            double k = t / 13.0;
            c = SmokeFx.mouth(f.p()).add(0, k * 0.65, 0).add(eye.getDirection().setY(0).multiply(0.3 * (1 - k)));
            rad = 0.1 + k * 0.22;
        } else {
            c = eye.clone().add(0, 0.55, 0);
            rad = 0.32;
        }
        for (int i = 0; i < 18; i++) {
            double a = i * Math.PI * 2 / 18 + t * 0.08;
            puff(f, c.clone().add(Math.cos(a) * rad, 0, Math.sin(a) * rad), 0.75f);
        }
    }
}
