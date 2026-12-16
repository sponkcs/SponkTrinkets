package dev.sponk.trinkets;

import dev.sponk.trinkets.command.SponkTrinketsCommand;
import dev.sponk.trinkets.items.TrinketItems;
import dev.sponk.trinkets.smoking.ItemGuardListener;
import dev.sponk.trinkets.smoking.LighterManager;
import dev.sponk.trinkets.smoking.SmokeTask;
import dev.sponk.trinkets.smoking.SmokingListener;
import net.kyori.adventure.resource.ResourcePackInfo;
import net.kyori.adventure.resource.ResourcePackRequest;
import net.kyori.adventure.text.Component;
import org.bukkit.command.PluginCommand;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.plugin.java.JavaPlugin;

import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

public final class SponkTrinkets extends JavaPlugin implements Listener {

    private Settings settings;
    private TrinketItems items;
    private SmokeTask smokeTask;
    private LighterManager lighters;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        this.settings = Settings.load(getConfig());
        this.items = new TrinketItems(this);

        this.lighters = new LighterManager(this);
        lighters.runTaskTimer(this, 1L, 1L);
        getServer().getPluginManager().registerEvents(lighters, this);
        getServer().getPluginManager().registerEvents(new SmokingListener(this, lighters), this);
        getServer().getPluginManager().registerEvents(new ItemGuardListener(items), this);
        getServer().getPluginManager().registerEvents(this, this);

        this.smokeTask = new SmokeTask(this);
        smokeTask.runTaskTimer(this, 1L, SmokeTask.PERIOD);
        getServer().getPluginManager().registerEvents(smokeTask, this);

        SponkTrinketsCommand command = new SponkTrinketsCommand(this);
        getServer().getPluginManager().registerEvents(command.menu(), this);
        PluginCommand cmd = getCommand("sponktrinkets");
        if (cmd != null) {
            cmd.setExecutor(command);
            cmd.setTabCompleter(command);
        }
    }

    @Override
    public void onDisable() {
        if (lighters != null) {
            lighters.shutdown();
            lighters.cancel();
        }
        if (smokeTask != null) {
            smokeTask.finishAll();
            smokeTask.cancel();
        }
    }

    public void reloadSettings() {
        reloadConfig();
        this.settings = Settings.load(getConfig());
    }

    // ---------------------------------------------------------------- resource pack

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        sendPack(event.getPlayer());
    }

    /**
     * Sends this plugin's own resource pack (it has its own id, so it stacks with other plugins' packs).
     * Returns false if the url/sha1 in config.yml aren't set up.
     */
    public boolean sendPack(Player player) {
        String url = getConfig().getString("resource-pack.url", "").trim();
        String sha1 = getConfig().getString("resource-pack.sha1", "").trim();
        if (url.isBlank() || sha1.length() != 40) return false;
        try {
            ResourcePackInfo info = ResourcePackInfo.resourcePackInfo()
                    .id(UUID.nameUUIDFromBytes("sponktrinkets-pack".getBytes(StandardCharsets.UTF_8)))
                    .uri(URI.create(url)).hash(sha1).build();
            player.sendResourcePacks(ResourcePackRequest.resourcePackRequest().packs(info)
                    .prompt(Component.text("SponkTrinkets models"))
                    .required(getConfig().getBoolean("resource-pack.required", false)).build());
            return true;
        } catch (IllegalArgumentException ex) {
            getLogger().warning("Bad resource-pack settings in config.yml: " + ex.getMessage());
            return false;
        }
    }

    public Settings settings() {
        return settings;
    }

    public TrinketItems items() {
        return items;
    }
}
