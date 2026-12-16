package dev.sponk.trinkets.command;

import dev.sponk.trinkets.SponkTrinkets;
import dev.sponk.trinkets.items.Brand;
import dev.sponk.trinkets.items.TrinketItems;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.Sound;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.jetbrains.annotations.NotNull;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * /sponktrinkets menu: a plain chest menu (no custom textures) with two categories.
 * Smokes: every cigarette pack and cigarette, cigar box and cigar, and the pipes. Lighters: every lighter.
 * Click takes one, shift-click takes a full stack. The menu itself can't be taken from or put into.
 */
public final class TrinketMenu implements Listener {

    private enum Page { MAIN, SMOKES, LIGHTERS }

    /** Marks our inventories and remembers which item id sits in which slot. */
    private static final class Holder implements InventoryHolder {
        final Page page;
        final Map<Integer, String> ids = new HashMap<>();
        Inventory inventory;

        Holder(Page page) {
            this.page = page;
        }

        @Override
        public @NotNull Inventory getInventory() {
            return inventory;
        }
    }

    private static final int SMOKES_SLOT = 11;
    private static final int LIGHTERS_SLOT = 15;
    private static final int BACK_SLOT = 49;

    private final SponkTrinkets plugin;
    private final SponkTrinketsCommand command;

    public TrinketMenu(SponkTrinkets plugin, SponkTrinketsCommand command) {
        this.plugin = plugin;
        this.command = command;
    }

    public void open(Player player) {
        player.openInventory(main());
    }

    // ------------------------------------------------------------------ pages

    private Inventory main() {
        Holder h = new Holder(Page.MAIN);
        Inventory inv = Bukkit.createInventory(h, 27, Component.text("SponkTrinkets"));
        h.inventory = inv;
        fill(inv);
        inv.setItem(SMOKES_SLOT, icon(plugin.items().pack(Brand.DARKVALE_CLASSIC, 20), "Smokes", NamedTextColor.GOLD,
                "Cigarettes, cigars, pipes and Dork Bars"));
        inv.setItem(LIGHTERS_SLOT, icon(plugin.items().lighter(TrinketItems.LighterVariant.STEEL), "Lighters",
                NamedTextColor.GOLD, "Flip lighters, plain and mythic"));
        return inv;
    }

    private Inventory smokes() {
        List<String> ids = new ArrayList<>();
        for (Brand brand : Brand.ALL.values()) {
            if (brand.vape()) continue;
            ids.add(brand.id() + (brand.cigar() ? "_box" : "_pack"));
            ids.add(brand.id() + (brand.cigar() ? "_cigar" : "_cigarette"));
        }
        for (TrinketItems.PipeVariant v : TrinketItems.PipeVariant.values()) ids.add(v.id);
        for (Brand brand : Brand.ALL.values()) if (brand.vape()) ids.add(brand.id() + "_bar");
        return category(Page.SMOKES, "SponkTrinkets · Smokes", ids);
    }

    private Inventory lighters() {
        List<String> ids = new ArrayList<>();
        for (TrinketItems.LighterVariant v : TrinketItems.LighterVariant.values()) ids.add(v.id);
        return category(Page.LIGHTERS, "SponkTrinkets · Lighters", ids);
    }

    private Inventory category(Page page, String title, List<String> ids) {
        Holder h = new Holder(page);
        Inventory inv = Bukkit.createInventory(h, 54, Component.text(title));
        h.inventory = inv;
        int slot = 0;
        for (String id : ids) {
            if (slot >= 45) break;
            ItemStack item = command.create(id);
            if (item == null) continue;
            item.editMeta(meta -> {
                List<Component> lore = meta.hasLore() && meta.lore() != null ? new ArrayList<>(meta.lore()) : new ArrayList<>();
                lore.add(Component.empty());
                lore.add(line("Click: take 1", NamedTextColor.YELLOW));
                lore.add(line("Shift-click: take a stack", NamedTextColor.YELLOW));
                meta.lore(lore);
            });
            inv.setItem(slot, item);
            h.ids.put(slot, id);
            slot++;
        }
        for (int i = 45; i < 54; i++) inv.setItem(i, filler());
        inv.setItem(BACK_SLOT, icon(new ItemStack(Material.ARROW), "Back", NamedTextColor.GRAY, null));
        return inv;
    }

    // ------------------------------------------------------------------ clicks

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onClick(InventoryClickEvent event) {
        if (!(event.getView().getTopInventory().getHolder() instanceof Holder h)) return;
        event.setCancelled(true);                                    // nothing moves in or out of the menu by hand
        if (!(event.getWhoClicked() instanceof Player p)) return;
        if (event.getClickedInventory() != event.getView().getTopInventory()) return;
        if (!p.hasPermission("sponktrinkets.admin")) {
            p.closeInventory();
            return;
        }
        int slot = event.getRawSlot();
        switch (h.page) {
            case MAIN -> {
                if (slot == SMOKES_SLOT) switchTo(p, smokes());
                else if (slot == LIGHTERS_SLOT) switchTo(p, lighters());
            }
            case SMOKES, LIGHTERS -> {
                if (slot == BACK_SLOT) {
                    switchTo(p, main());
                    return;
                }
                String id = h.ids.get(slot);
                if (id == null) return;
                ItemStack item = command.create(id);
                if (item == null) return;
                if (event.isShiftClick()) item.setAmount(Math.max(1, item.getMaxStackSize()));
                p.getInventory().addItem(item).values()
                        .forEach(left -> p.getWorld().dropItemNaturally(p.getLocation(), left));
                p.playSound(p.getLocation(), Sound.ENTITY_ITEM_PICKUP, 0.5f, 1.2f);
            }
        }
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onDrag(InventoryDragEvent event) {
        if (event.getView().getTopInventory().getHolder() instanceof Holder) event.setCancelled(true);
    }

    private void switchTo(Player p, Inventory inv) {
        Bukkit.getScheduler().runTask(plugin, () -> p.openInventory(inv));   // not from inside the click event
        p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.4f, 1.0f);
    }

    // ------------------------------------------------------------------ helpers

    private static void fill(Inventory inv) {
        for (int i = 0; i < inv.getSize(); i++) inv.setItem(i, filler());
    }

    private static ItemStack filler() {
        ItemStack pane = new ItemStack(Material.GRAY_STAINED_GLASS_PANE);
        pane.editMeta(meta -> meta.setHideTooltip(true));
        return pane;
    }

    private static ItemStack icon(ItemStack base, String name, NamedTextColor color, String sub) {
        base.editMeta(meta -> {
            meta.itemName(Component.text(name, color));
            meta.customName(null);
            meta.lore(sub == null ? List.of() : List.of(line(sub, NamedTextColor.GRAY)));
        });
        return base;
    }

    private static Component line(String text, NamedTextColor color) {
        return Component.text(text, color).decoration(TextDecoration.ITALIC, false);
    }
}
