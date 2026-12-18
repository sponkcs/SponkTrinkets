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
 * Smoke tricks: a simple shape blown in smoke (ring, heart, star...) that everyone nearby can see, played instead
 * of a normal exhale.
 * Every Dork Bar hit is a trick; cigarettes and cigars have a small chance (smoking.trick-chance).
 * Each runs as its own short task (at most about 1.5 s) and stops early if the player leaves.
 */
public final class SmokeTricks {

    public enum Trick {
        RING("Ring"), HEART("Heart"), STAR("Star"), SMILEY("Smiley"), DIAMOND("Diamond"),
        TRIANGLE("Triangle"), MOON("Moon"), SPIRAL("Spiral"), INFINITY("Infinity"), LIGHTNING("Lightning Bolt");

        public final String displayName;

        Trick(String displayName) {
            this.displayName = displayName;
        }

        /** The outline, in a box about 2 wide and 2 tall centred on 0,0 (x = right, y = up). Built once. */
        double[][] points() {
            return SHAPES.computeIfAbsent(this, Shapes::of);
        }
    }

    private static final java.util.Map<Trick, double[][]> SHAPES = new java.util.concurrent.ConcurrentHashMap<>();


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

    private static final int LENGTH = 26;            // ticks the shape hangs in the air
    private static final double SCALE = 0.28;        // half the shape's width, in blocks

    /** Blows a smoke shape from the player's mouth and tells them which one it was. */
    public static void play(Plugin plugin, Player p, Trick trick, Palette pal) {
        p.sendActionBar(Component.text("✦ " + trick.displayName + " ✦", TextColor.color(pal.a().asRGB())));
        Location mouth = SmokeFx.mouth(p);
        Vector look = p.getEyeLocation().getDirection().normalize();
        Vector fwd = look.clone().setY(0);
        if (fwd.lengthSquared() < 1.0E-4) fwd = new Vector(0, 0, 1);
        fwd.normalize();
        Vector side = fwd.clone().crossProduct(new Vector(0, 1, 0)).normalize().multiply(-1);   // the smoker's right
        Frame f = new Frame(p, mouth, look, fwd, side, new Vector(0, 1, 0), pal);
        new BukkitRunnable() {
            int t = 0;

            @Override
            public void run() {
                if (!p.isValid() || t >= LENGTH) {
                    cancel();
                    return;
                }
                shape(f, trick, t);
                t++;
            }
        }.runTaskTimer(plugin, 0L, 1L);
    }

    /** The shape puffs out in front of the face, then drifts away and up, growing a little as it thins out. */
    private static void shape(Frame f, Trick trick, int t) {
        double k = t / (double) LENGTH;
        Location c = f.at(f.mouth(), 0.55 + Math.min(0.35, t * 0.08) + t * 0.02, 0, 0.12 + t * 0.012);
        double scale = SCALE * (Math.min(1.0, 0.35 + t * 0.22) + k * 0.25);
        float size = (float) (1.0 - k * 0.45);
        boolean thin = t > LENGTH * 0.6;
        double[][] pts = trick.points();
        for (int i = 0; i < pts.length; i++) {
            if (thin && (i + t) % 2 == 0) continue;                       // breaking up at the end
            double[] q = pts[i];
            // the shape faces the player who blew it (drawn in the plane across their view)
            puff(f, c.clone().add(f.side().clone().multiply(q[0] * scale)).add(new Vector(0, q[1] * scale, 0)), size);
        }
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

    // ------------------------------------------------------------------ the shapes

    private static final class Shapes {
        static double[][] of(Trick t) {
            return switch (t) {
                case RING -> circle(0, 0, 1, 28);
                case HEART -> {
                    double[][] out = new double[34][];
                    for (int i = 0; i < out.length; i++) {
                        double a = i * Math.PI * 2 / out.length;
                        double x = 16 * Math.pow(Math.sin(a), 3);
                        double y = 13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a);
                        out[i] = new double[]{x / 16.0, y / 16.0 + 0.2};
                    }
                    yield out;
                }
                case STAR -> {
                    double[][] v = new double[11][];
                    for (int i = 0; i <= 10; i++) {
                        double r = i % 2 == 0 ? 1.0 : 0.42, a = Math.PI / 2 + i * Math.PI / 5;
                        v[i] = new double[]{Math.cos(a) * r, Math.sin(a) * r};
                    }
                    yield line(v, 36);
                }
                case SMILEY -> join(circle(0, 0, 1, 24), dot(-0.36, 0.3), dot(0.36, 0.3), arc(0, 0.05, 0.55, 200, 340, 9));
                case DIAMOND -> line(new double[][]{{0, 1.1}, {0.75, 0}, {0, -1.1}, {-0.75, 0}, {0, 1.1}}, 28);
                case TRIANGLE -> line(new double[][]{{0, 1}, {0.95, -0.7}, {-0.95, -0.7}, {0, 1}}, 27);
                case MOON -> join(arc(0, 0, 1, 50, 310, 20), arc(0.45, 0, 0.79, 76, 284, 13));
                case SPIRAL -> {
                    double[][] out = new double[30][];
                    for (int i = 0; i < out.length; i++) {
                        double u = Math.sqrt(i / (double) (out.length - 1)), a = u * Math.PI * 5;   // even spacing
                        out[i] = new double[]{Math.cos(a) * u, Math.sin(a) * u};
                    }
                    yield out;
                }
                case INFINITY -> {
                    double[][] out = new double[32][];
                    for (int i = 0; i < out.length; i++) {
                        double a = i * Math.PI * 2 / out.length, d = 1 + Math.sin(a) * Math.sin(a);
                        out[i] = new double[]{1.15 * Math.cos(a) / d, 1.15 * Math.sin(a) * Math.cos(a) / d};
                    }
                    yield out;
                }
                case LIGHTNING -> line(new double[][]{{0.1, 1.1}, {0.6, 1.1}, {0.2, 0.25}, {0.55, 0.25}, {-0.35, -1.1},
                        {-0.05, -0.1}, {-0.45, -0.1}, {0.1, 1.1}}, 34);
            };
        }

        static double[][] circle(double cx, double cy, double r, int n) {
            return arc(cx, cy, r, 0, 360 - 360.0 / n, n);
        }

        static double[][] arc(double cx, double cy, double r, double fromDeg, double toDeg, int n) {
            double[][] out = new double[n][];
            for (int i = 0; i < n; i++) {
                double a = Math.toRadians(fromDeg + (toDeg - fromDeg) * i / Math.max(1, n - 1));
                out[i] = new double[]{cx + Math.cos(a) * r, cy + Math.sin(a) * r};
            }
            return out;
        }

        static double[][] dot(double x, double y) {
            return new double[][]{{x, y}, {x, y + 0.06}};
        }

        /** n points spaced evenly along a polyline. */
        static double[][] line(double[][] v, int n) {
            double total = 0;
            for (int i = 1; i < v.length; i++) total += Math.hypot(v[i][0] - v[i - 1][0], v[i][1] - v[i - 1][1]);
            double[][] out = new double[n][];
            int seg = 1;
            double before = 0;
            for (int i = 0; i < n; i++) {
                double want = total * i / n;
                while (seg < v.length - 1 && before + Math.hypot(v[seg][0] - v[seg - 1][0], v[seg][1] - v[seg - 1][1]) < want) {
                    before += Math.hypot(v[seg][0] - v[seg - 1][0], v[seg][1] - v[seg - 1][1]);
                    seg++;
                }
                double len = Math.hypot(v[seg][0] - v[seg - 1][0], v[seg][1] - v[seg - 1][1]);
                double u = len == 0 ? 0 : (want - before) / len;
                out[i] = new double[]{v[seg - 1][0] + (v[seg][0] - v[seg - 1][0]) * u, v[seg - 1][1] + (v[seg][1] - v[seg - 1][1]) * u};
            }
            return out;
        }

        static double[][] join(double[][]... parts) {
            int n = 0;
            for (double[][] p : parts) n += p.length;
            double[][] out = new double[n][];
            int i = 0;
            for (double[][] p : parts) for (double[] q : p) out[i++] = q;
            return out;
        }
    }
}
