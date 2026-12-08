package dev.sponk.trinkets.smoking;

import com.destroystokyo.paper.event.inventory.PrepareResultEvent;
import dev.sponk.trinkets.items.TrinketItems;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.CrafterCraftEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.inventory.InventoryType;
import org.bukkit.event.inventory.PrepareItemCraftEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;

/**
 * Trinkets are PAPER underneath, so stop them being used as paper:
 * no crafting, no anvil/cartography/loom/etc. results, no selling to villagers.
 */
public final class ItemGuardListener implements Listener {

    private final TrinketItems items;

    public ItemGuardListener(TrinketItems items) {
        this.items = items;
    }

    @EventHandler
    public void onCraft(PrepareItemCraftEvent event) {
        if (containsTrinket(event.getInventory())) event.getInventory().setResult(null);
    }

    @EventHandler
    public void onCrafter(CrafterCraftEvent event) {
        if (containsTrinket(event.getBlock().getState() instanceof org.bukkit.block.Crafter crafter
                ? crafter.getInventory() : null)) {
            event.setCancelled(true);
        }
    }

    /** Anvil, grindstone, smithing table, cartography table, loom, stonecutter. */
    @EventHandler
    public void onPrepareResult(PrepareResultEvent event) {
        if (containsTrinket(event.getInventory())) event.setResult(null);
    }

    @EventHandler(ignoreCancelled = true)
    public void onMerchantClick(InventoryClickEvent event) {
        if (event.getView().getTopInventory().getType() != InventoryType.MERCHANT) return;
        boolean clickedTop = event.getRawSlot() >= 0 && event.getRawSlot() < event.getView().getTopInventory().getSize();
        ItemStack moving = event.getCursor();
        if (event.isShiftClick() && !clickedTop) moving = event.getCurrentItem();
        if (clickedTop && event.getHotbarButton() >= 0) {
            moving = event.getWhoClicked().getInventory().getItem(event.getHotbarButton());
        }
        if ((clickedTop || event.isShiftClick()) && items.isTrinket(moving)) event.setCancelled(true);
    }

    @EventHandler(ignoreCancelled = true)
    public void onMerchantDrag(InventoryDragEvent event) {
        if (event.getView().getTopInventory().getType() != InventoryType.MERCHANT) return;
        if (!items.isTrinket(event.getOldCursor())) return;
        int topSize = event.getView().getTopInventory().getSize();
        if (event.getRawSlots().stream().anyMatch(slot -> slot < topSize)) event.setCancelled(true);
    }

    private boolean containsTrinket(Inventory inventory) {
        if (inventory == null) return false;
        for (ItemStack stack : inventory.getContents()) {
            if (items.isTrinket(stack)) return true;
        }
        return false;
    }
}
