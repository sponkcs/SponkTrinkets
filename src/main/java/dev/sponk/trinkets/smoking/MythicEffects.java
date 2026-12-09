package dev.sponk.trinkets.smoking;

import dev.sponk.trinkets.items.TrinketItems.LighterVariant;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.World;

import java.util.concurrent.ThreadLocalRandom;

/** Particles and sounds for each lighter finish: at the flame, on striking, and trailing a trick. */
final class MythicEffects {

    private static final Particle.DustOptions CRIMSON = new Particle.DustOptions(Color.fromRGB(200, 24, 12), 0.7f);
    private static final Particle.DustOptions ICE = new Particle.DustOptions(Color.fromRGB(190, 236, 255), 0.6f);
    private static final Particle.DustOptions VIOLET = new Particle.DustOptions(Color.fromRGB(176, 80, 255), 0.7f);
    private static final Particle.DustOptions GOLD_SPARK = new Particle.DustOptions(Color.fromRGB(255, 226, 110), 0.5f);

    private MythicEffects() {}

    private static boolean chance(int oneIn) {
        return ThreadLocalRandom.current().nextInt(oneIn) == 0;
    }

    /** Every few ticks while the flame is on. at = just above the flame. */
    static void flame(LighterVariant v, Location at) {
        World w = at.getWorld();
        switch (v) {
            case INFERNO -> {
                w.spawnParticle(Particle.SMALL_FLAME, at, 1, 0.01, 0.02, 0.01, 0.004);
                w.spawnParticle(Particle.DUST, at, 1, 0.03, 0.04, 0.03, 0, CRIMSON);
                if (chance(5)) w.spawnParticle(Particle.DRIPPING_LAVA, at.clone().add(0, -0.12, 0), 1, 0.03, 0, 0.03, 0);
            }
            case FROSTBITE -> {
                w.spawnParticle(Particle.SNOWFLAKE, at, 1, 0.03, 0.03, 0.03, 0.005);
                w.spawnParticle(Particle.DUST, at, 1, 0.03, 0.04, 0.03, 0, ICE);
            }
            case VOIDHEART -> {
                w.spawnParticle(Particle.PORTAL, at, 3, 0.15, 0.15, 0.15, 0.25);       // drawn into the flame
                w.spawnParticle(Particle.DUST, at, 1, 0.02, 0.04, 0.02, 0, VIOLET);
            }
            case SOULFIRE -> {
                w.spawnParticle(Particle.SOUL_FIRE_FLAME, at, 1, 0.01, 0.02, 0.01, 0.004);
                if (chance(6)) w.spawnParticle(Particle.SOUL, at.clone().add(0, 0.1, 0), 1, 0.05, 0.05, 0.05, 0.01);
            }
            case STORMCALLER -> {
                w.spawnParticle(Particle.ELECTRIC_SPARK, at, 2, 0.06, 0.06, 0.06, 0.05);
                if (chance(3)) w.spawnParticle(Particle.DUST, at, 1, 0.04, 0.04, 0.04, 0, GOLD_SPARK);
            }
            default -> w.spawnParticle(Particle.SMALL_FLAME, at, 1, 0.005, 0.01, 0.005, 0.002);
        }
    }

    /** One burst when the flame is struck. */
    static void strike(LighterVariant v, Location at) {
        World w = at.getWorld();
        switch (v) {
            case INFERNO -> {
                w.spawnParticle(Particle.FLAME, at, 8, 0.06, 0.08, 0.06, 0.03);
                w.spawnParticle(Particle.LAVA, at, 2, 0.02, 0.02, 0.02, 0);
                w.playSound(at, Sound.ITEM_FIRECHARGE_USE, SoundCategory.PLAYERS, 0.3f, 1.4f);
            }
            case FROSTBITE -> {
                w.spawnParticle(Particle.SNOWFLAKE, at, 12, 0.1, 0.1, 0.1, 0.03);
                w.playSound(at, Sound.BLOCK_GLASS_PLACE, SoundCategory.PLAYERS, 0.4f, 1.8f);
            }
            case VOIDHEART -> {
                w.spawnParticle(Particle.REVERSE_PORTAL, at, 14, 0.05, 0.05, 0.05, 0.06);
                w.playSound(at, Sound.ENTITY_ENDERMAN_TELEPORT, SoundCategory.PLAYERS, 0.25f, 1.7f);
            }
            case SOULFIRE -> {
                w.spawnParticle(Particle.SOUL_FIRE_FLAME, at, 8, 0.05, 0.08, 0.05, 0.03);
                w.spawnParticle(Particle.SOUL, at, 3, 0.08, 0.08, 0.08, 0.02);
                w.playSound(at, Sound.PARTICLE_SOUL_ESCAPE, SoundCategory.PLAYERS, 0.8f, 1.0f);
            }
            case STORMCALLER -> {
                w.spawnParticle(Particle.ELECTRIC_SPARK, at, 16, 0.08, 0.08, 0.08, 0.15);
                w.playSound(at, Sound.ENTITY_LIGHTNING_BOLT_IMPACT, SoundCategory.PLAYERS, 0.15f, 2.0f);
            }
            default -> { }
        }
    }

    /** Every tick of a trick, where the flying lighter is. Plain lighters leave no trail. */
    static void trail(LighterVariant v, Location at) {
        World w = at.getWorld();
        switch (v) {
            case INFERNO -> {
                w.spawnParticle(Particle.FLAME, at, 1, 0.02, 0.02, 0.02, 0.005);
                w.spawnParticle(Particle.DUST, at, 1, 0.03, 0.03, 0.03, 0, CRIMSON);
            }
            case FROSTBITE -> {
                w.spawnParticle(Particle.SNOWFLAKE, at, 1, 0.03, 0.03, 0.03, 0.01);
                w.spawnParticle(Particle.DUST, at, 1, 0.03, 0.03, 0.03, 0, ICE);
            }
            case VOIDHEART -> w.spawnParticle(Particle.REVERSE_PORTAL, at, 2, 0.03, 0.03, 0.03, 0.01);
            case SOULFIRE -> {
                w.spawnParticle(Particle.SOUL_FIRE_FLAME, at, 1, 0.02, 0.02, 0.02, 0.005);
                if (chance(4)) w.spawnParticle(Particle.SOUL, at, 1, 0.03, 0.03, 0.03, 0.01);
            }
            case STORMCALLER -> w.spawnParticle(Particle.ELECTRIC_SPARK, at, 2, 0.04, 0.04, 0.04, 0.08);
            default -> { }
        }
    }
}
