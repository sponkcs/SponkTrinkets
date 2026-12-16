package dev.sponk.trinkets.command;

import dev.sponk.trinkets.SponkTrinkets;
import dev.sponk.trinkets.items.Brand;
import dev.sponk.trinkets.items.TrinketItems;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.jetbrains.annotations.NotNull;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.BiFunction;

/**
 * /sponktrinkets help
 * /sponktrinkets menu   (chest menu: Smokes and Lighters)
 * /sponktrinkets list
 * /sponktrinkets give <player> <item> [amount]
 * /sponktrinkets reload
 * /sponktrinkets pack [player]
 */
public final class SponkTrinketsCommand implements TabExecutor {

    private static final String ADMIN = "sponktrinkets.admin";
    private static final String USE = "sponktrinkets.use";

    private final SponkTrinkets plugin;
    private final TrinketMenu menu;

    public SponkTrinketsCommand(SponkTrinkets plugin) {
        this.plugin = plugin;
        this.menu = new TrinketMenu(plugin, this);
    }

    public TrinketMenu menu() {
        return menu;
    }

    /** Item ids for /sponktrinkets give, e.g. darkvale_classic_pack. Amount is passed in. */
    private Map<String, BiFunction<Brand, Integer, ItemStack>> factories() {
        TrinketItems items = plugin.items();
        return Map.of(
                "pack", (brand, n) -> items.pack(brand, plugin.settings().packSize(brand)),
                "box", (brand, n) -> items.pack(brand, plugin.settings().packSize(brand)),
                "cigar", (brand, n) -> items.cigarette(brand),
                "cigarette", (brand, n) -> items.cigarette(brand),
                "butt", (brand, n) -> items.butt(brand),
                "bar", (brand, n) -> items.cigarette(brand),
                "dead", (brand, n) -> items.butt(brand)
        );
    }

    private List<String> itemIds() {
        List<String> ids = new ArrayList<>();
        for (TrinketItems.LighterVariant v : TrinketItems.LighterVariant.values()) ids.add(v.id);
        for (TrinketItems.PipeVariant v : TrinketItems.PipeVariant.values()) ids.add(v.id);
        for (Brand brand : Brand.ALL.values()) {
            List<String> types = brand.vape() ? List.of("bar", "dead")
                    : brand.cigar() ? List.of("box", "cigar", "butt") : List.of("pack", "cigarette", "butt");
            for (String type : types) {
                ids.add(brand.id() + "_" + type);
            }
        }
        return ids;
    }

    /** A fresh item for a give id (see {@link #itemIds()}), or null if unknown. */
    public ItemStack create(String id) {
        TrinketItems.LighterVariant variant = TrinketItems.LighterVariant.byId(id);
        if (variant != null) return plugin.items().lighter(variant);
        TrinketItems.PipeVariant pipe = TrinketItems.PipeVariant.byId(id);
        if (pipe != null) return plugin.items().pipe(pipe);
        for (Brand brand : Brand.ALL.values()) {
            String prefix = brand.id() + "_";
            if (!id.startsWith(prefix)) continue;
            BiFunction<Brand, Integer, ItemStack> f = factories().get(id.substring(prefix.length()));
            if (f != null) return f.apply(brand, 1);
        }
        return null;
    }

    @Override
    public boolean onCommand(@NotNull CommandSender sender, @NotNull Command command, @NotNull String label, String @NotNull [] args) {
        String sub = args.length == 0 ? "help" : args[0].toLowerCase(Locale.ROOT);
        switch (sub) {
            case "menu" -> {
                if (!check(sender, ADMIN)) return true;
                if (!(sender instanceof Player player)) {
                    sender.sendMessage(Component.text("Only players can open the menu.", NamedTextColor.RED));
                    return true;
                }
                menu.open(player);
            }
            case "list" -> {
                if (!check(sender, USE)) return true;
                sender.sendMessage(Component.text("SponkTrinkets items:", NamedTextColor.GOLD));
                for (String id : itemIds()) sender.sendMessage(Component.text(" - " + id, NamedTextColor.GRAY));
            }
            case "give" -> {
                if (!check(sender, ADMIN)) return true;
                if (args.length < 3) {
                    sender.sendMessage(Component.text("Usage: /sponktrinkets give <player> <item> [amount]", NamedTextColor.RED));
                    return true;
                }
                Player target = Bukkit.getPlayerExact(args[1]);   // by username
                if (target == null) {
                    sender.sendMessage(Component.text("No online player with the username " + args[1], NamedTextColor.RED));
                    return true;
                }
                String id = args[2].toLowerCase(Locale.ROOT);
                ItemStack proto = create(id);
                if (proto == null) {
                    sender.sendMessage(Component.text("Unknown item: " + id + " (see /sponktrinkets list)", NamedTextColor.RED));
                    return true;
                }
                int amount = 1;
                if (args.length >= 4) {
                    try {
                        amount = Math.max(1, Math.min(640, Integer.parseInt(args[3])));
                    } catch (NumberFormatException e) {
                        sender.sendMessage(Component.text("Amount must be a number.", NamedTextColor.RED));
                        return true;
                    }
                }
                giveCopies(target, () -> create(id), amount);
                sender.sendMessage(Component.text().color(NamedTextColor.GREEN)
                        .append(Component.text("Gave " + amount + " x " + id + " to "))
                        .append(target.displayName()).build());
            }
            case "pack" -> {
                if (!check(sender, ADMIN)) return true;
                Player target = args.length >= 2 ? Bukkit.getPlayerExact(args[1])   // by username
                        : sender instanceof Player self ? self : null;
                if (target == null) {
                    sender.sendMessage(Component.text(args.length >= 2
                            ? "No online player with the username " + args[1]
                            : "Usage: /sponktrinkets pack <player>", NamedTextColor.RED));
                    return true;
                }
                if (plugin.sendPack(target)) {
                    sender.sendMessage(Component.text().color(NamedTextColor.GREEN)
                            .append(Component.text("Sent the resource pack to ")).append(target.displayName()).build());
                } else {
                    sender.sendMessage(Component.text("Set resource-pack.url and resource-pack.sha1 in config.yml first.", NamedTextColor.RED));
                }
            }
            case "reload" -> {
                if (!check(sender, ADMIN)) return true;
                plugin.reloadSettings();
                sender.sendMessage(Component.text("SponkTrinkets config reloaded.", NamedTextColor.GREEN));
            }
            default -> {
                if (!check(sender, USE)) return true;
                sender.sendMessage(Component.text("SponkTrinkets", NamedTextColor.GOLD));
                sender.sendMessage(Component.text(" /sponktrinkets list", NamedTextColor.YELLOW)
                        .append(Component.text(" - list all items", NamedTextColor.GRAY)));
                if (sender.hasPermission(ADMIN)) {
                    sender.sendMessage(Component.text(" /sponktrinkets menu", NamedTextColor.YELLOW)
                            .append(Component.text(" - pick items from a menu (Smokes, Lighters)", NamedTextColor.GRAY)));
                    sender.sendMessage(Component.text(" /sponktrinkets give <player> <item> [amount]", NamedTextColor.YELLOW)
                            .append(Component.text(" - give an item", NamedTextColor.GRAY)));
                    sender.sendMessage(Component.text(" /sponktrinkets reload", NamedTextColor.YELLOW)
                            .append(Component.text(" - reload config.yml", NamedTextColor.GRAY)));
                    sender.sendMessage(Component.text(" /sponktrinkets pack [player]", NamedTextColor.YELLOW)
                            .append(Component.text(" - resend the resource pack", NamedTextColor.GRAY)));
                }
            }
        }
        return true;
    }

    /** Packs don't stack, so hand them out one by one; other items go in normal stacks. */
    /** Each stack is made fresh, so lighters and pipes given in bulk each get their own id. */
    private static void giveCopies(Player target, java.util.function.Supplier<ItemStack> make, int amount) {
        while (amount > 0) {
            ItemStack stack = make.get();
            int max = Math.max(1, stack.getMaxStackSize());
            int n = Math.min(max, amount);
            stack.setAmount(n);
            amount -= n;
            target.getInventory().addItem(stack).values()
                    .forEach(left -> target.getWorld().dropItemNaturally(target.getLocation(), left));
        }
    }

    private static boolean check(CommandSender sender, String perm) {
        if (sender.hasPermission(perm)) return true;
        sender.sendMessage(Component.text("You don't have permission to do that.", NamedTextColor.RED));
        return false;
    }

    @Override
    public List<String> onTabComplete(@NotNull CommandSender sender, @NotNull Command command, @NotNull String alias, String @NotNull [] args) {
        List<String> options = new ArrayList<>();
        if (args.length == 1) {
            options.add("help");
            options.add("list");
            if (sender.hasPermission(ADMIN)) {
                options.add("menu");
                options.add("give");
                options.add("reload");
                options.add("pack");
            }
        } else if (args[0].equalsIgnoreCase("pack") && args.length == 2 && sender.hasPermission(ADMIN)) {
            Bukkit.getOnlinePlayers().forEach(p -> options.add(p.getName()));
        } else if (args[0].equalsIgnoreCase("give") && sender.hasPermission(ADMIN)) {
            if (args.length == 2) Bukkit.getOnlinePlayers().forEach(p -> options.add(p.getName()));
            else if (args.length == 3) options.addAll(itemIds());
            else if (args.length == 4) options.addAll(List.of("1", "5", "10", "20"));
        }
        String last = args[args.length - 1].toLowerCase(Locale.ROOT);
        options.removeIf(o -> !o.toLowerCase(Locale.ROOT).startsWith(last));
        return options;
    }
}
