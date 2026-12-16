package dev.sponk.trinkets.smoking;

import dev.sponk.trinkets.SponkTrinkets;
import dev.sponk.trinkets.items.Brand;
import dev.sponk.trinkets.items.TrinketItems;
import dev.sponk.trinkets.items.TrinketItems.LighterState;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Clicks and keys:
 *  Pack      right-click open/close, left-click (open) take a cigarette out
 *  Cigarette right-click to light (needs a lighter anywhere in the inventory); lit = hold right-click to smoke
 *  Lighter   right-click open/close, left-click (open) flame on/off, swap-hand key (F) a random trick
 *            right-click another player with a lit lighter (or a lit cigarette) to light the cigarette they're holding
 */
public final class SmokingListener implements Listener {

    private final SponkTrinkets plugin;
    private final TrinketItems items;
    private final LighterManager lighters;
    /** Stops one right-click from also triggering the off-hand item in the same tick. */
    private final Map<UUID, Integer> lastHandled = new HashMap<>();

    public SmokingListener(SponkTrinkets plugin, LighterManager lighters) {
        this.plugin = plugin;
        this.items = plugin.items();
        this.lighters = lighters;
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onInteract(PlayerInteractEvent event) {
        Action action = event.getAction();
        if (action == Action.PHYSICAL) return;
        Player player = event.getPlayer();

        if (action == Action.LEFT_CLICK_AIR || action == Action.LEFT_CLICK_BLOCK) {
            ItemStack main = player.getInventory().getItemInMainHand();
            TrinketItems.Kind kind = items.kind(main);
            if (kind == TrinketItems.Kind.PACK) {
                event.setCancelled(true);
                leftClickPack(player, main);
            } else if (kind == TrinketItems.Kind.LIGHTER) {
                event.setCancelled(true);
                leftClickLighter(player, main);
            }
            return;
        }

        // right-click
        EquipmentSlot hand = event.getHand();
        if (hand == null) return;
        ItemStack stack = event.getItem();
        TrinketItems.Kind kind = items.kind(stack);
        if (kind == null) return;
        // let chests, doors, buttons etc. work normally unless sneaking
        if (action == Action.RIGHT_CLICK_BLOCK && event.getClickedBlock() != null
                && event.getClickedBlock().getType().isInteractable() && !player.isSneaking()) {
            return;
        }
        if (kind == TrinketItems.Kind.CIGARETTE && items.isLit(stack)) return;   // smoking: SmokeTask handles it
        if (kind == TrinketItems.Kind.PIPE && items.isPipeLit(stack)) return;    // puffing: SmokeTask handles it
        deny(event);

        int now = Bukkit.getCurrentTick();
        Integer last = lastHandled.get(player.getUniqueId());
        if (hand == EquipmentSlot.OFF_HAND && last != null && last == now) return;
        lastHandled.put(player.getUniqueId(), now);

        switch (kind) {
            case PACK -> togglePack(player, stack, hand);
            case CIGARETTE -> lightCigarette(player, stack, hand);
            case LIGHTER -> toggleLighter(player, stack, hand);
            case PIPE -> lightPipe(player, stack, hand);
            case BUTT -> { }
        }
    }

    private static void deny(PlayerInteractEvent event) {
        event.setUseItemInHand(Event.Result.DENY);
        event.setUseInteractedBlock(Event.Result.DENY);
    }

    // ------------------------------------------------------------------ pack

    private void togglePack(Player player, ItemStack pack, EquipmentSlot hand) {
        boolean open = !items.isPackOpen(pack);
        items.setPackOpen(pack, open);
        player.getInventory().setItem(hand, pack);
        player.getWorld().playSound(player.getLocation(), Sound.ITEM_BOOK_PAGE_TURN, SoundCategory.PLAYERS, 0.5f, open ? 1.5f : 1.2f);
    }

    private void leftClickPack(Player player, ItemStack pack) {
        Brand brand = items.brand(pack);
        if (brand == null) return;
        if (!items.isPackOpen(pack)) {
            player.sendActionBar(Component.text("Open the " + brand.container() + " first (right-click).", NamedTextColor.GRAY));
            return;
        }
        if (!items.takeFromPack(pack)) {
            player.sendActionBar(Component.text("The " + brand.container() + " is empty.", NamedTextColor.GRAY));
            return;
        }
        player.getInventory().setItemInMainHand(pack);
        give(player, items.cigarette(brand));
        player.playSound(player.getLocation(), Sound.ITEM_BUNDLE_REMOVE_ONE, SoundCategory.PLAYERS, 0.6f, 1.6f);
    }

    // ------------------------------------------------------------------ cigarette

    private void lightCigarette(Player player, ItemStack stack, EquipmentSlot hand) {
        if (!hasLighter(player.getInventory())) {
            player.sendActionBar(Component.text("You need a lighter to light it.", NamedTextColor.GRAY));
            return;
        }
        lightHeld(player, stack, hand);
    }

    private void lightPipe(Player player, ItemStack pipe, EquipmentSlot hand) {
        if (!hasLighter(player.getInventory())) {
            player.sendActionBar(Component.text("You need a lighter to light it.", NamedTextColor.GRAY));
            return;
        }
        lightPipeHeld(player, pipe, hand);
    }

    private void lightPipeHeld(Player holder, ItemStack pipe, EquipmentSlot hand) {
        items.lightPipe(pipe);
        holder.getInventory().setItem(hand, pipe);
        Location tip = SmokeFx.handTip(holder, hand);
        holder.getWorld().playSound(tip, Sound.ITEM_FLINTANDSTEEL_USE, SoundCategory.PLAYERS, 0.6f, 1.2f);
        holder.getWorld().playSound(tip, Sound.BLOCK_FIRE_AMBIENT, SoundCategory.PLAYERS, 0.3f, 1.6f);
        holder.getWorld().spawnParticle(Particle.SMALL_FLAME, tip, 4, 0.03, 0.02, 0.03, 0.004);
        holder.getWorld().spawnParticle(Particle.SMOKE, tip.clone().add(0, 0.05, 0), 3, 0.02, 0.02, 0.02, 0.01);
    }

    /** Lights one cigarette from the stack in the given hand; the rest go back in the inventory. */
    private void lightHeld(Player holder, ItemStack stack, EquipmentSlot hand) {
        PlayerInventory inv = holder.getInventory();
        ItemStack lit = stack.clone();
        lit.setAmount(1);
        items.light(lit);
        ItemStack rest = null;
        if (stack.getAmount() > 1) {
            rest = stack.clone();
            rest.setAmount(stack.getAmount() - 1);
        }
        inv.setItem(hand, lit);
        if (rest != null) give(holder, rest);

        Location tip = SmokeFx.handTip(holder, hand);
        holder.getWorld().playSound(tip, Sound.ITEM_FLINTANDSTEEL_USE, SoundCategory.PLAYERS, 0.6f, 1.4f);
        holder.getWorld().spawnParticle(Particle.SMALL_FLAME, tip, 3, 0.02, 0.02, 0.02, 0.005);
        holder.getWorld().spawnParticle(Particle.SMOKE, tip, 2, 0.02, 0.02, 0.02, 0.01);
    }

    /** Right-click another player with a lit lighter or a lit cigarette: light the cigarette they're holding. */
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onLightForSomeone(PlayerInteractEntityEvent event) {
        if (event.getHand() != EquipmentSlot.HAND) return;
        if (!(event.getRightClicked() instanceof Player target)) return;
        Player player = event.getPlayer();
        ItemStack source = player.getInventory().getItemInMainHand();
        boolean withLighter = items.isLighter(source);
        Brand sourceBrand = items.brand(source);
        boolean withCigarette = items.isSmokeable(source) && (sourceBrand == null || !sourceBrand.vape());   // a vape has no ember
        if (!withLighter && !withCigarette) return;

        // the cigarette (or pipe) they're holding: main hand first, then off hand
        EquipmentSlot hand = null;
        for (EquipmentSlot h : new EquipmentSlot[]{EquipmentSlot.HAND, EquipmentSlot.OFF_HAND}) {
            TrinketItems.Kind k = items.kind(target.getInventory().getItem(h));
            if (k == TrinketItems.Kind.CIGARETTE || k == TrinketItems.Kind.PIPE) {
                hand = h;
                break;
            }
        }
        if (hand == null) return;
        event.setCancelled(true);

        ItemStack cig = target.getInventory().getItem(hand);
        boolean pipe = items.isPipe(cig);
        Brand cigBrand = items.brand(cig);
        String what = pipe ? "pipe" : cigBrand != null ? cigBrand.itemWord() : "cigarette";
        if (cigBrand != null && cigBrand.vape()) {
            player.sendActionBar(Component.text("A Dork Bar doesn't need lighting.", NamedTextColor.GRAY));
            return;
        }
        if (items.isSmokeable(cig)) {
            player.sendActionBar(Component.text().color(NamedTextColor.GRAY)
                    .append(target.displayName()).append(Component.text("'s " + what + " is already lit.")).build());
            return;
        }
        if (withLighter && !items.isLighterLit(source)) {
            player.sendActionBar(Component.text(items.lighterState(source) == LighterState.CLOSED
                    ? "Open your lighter and strike it first."
                    : "Strike your lighter first (left-click).", NamedTextColor.GRAY));
            return;
        }
        if (pipe) lightPipeHeld(target, cig, hand);
        else lightHeld(target, cig, hand);
        if (withCigarette) {
            // touching tips: a little ember flare off the giver's cigarette too
            player.getWorld().spawnParticle(Particle.SMALL_FLAME, SmokeFx.handTip(player, EquipmentSlot.HAND), 2, 0.02, 0.02, 0.02, 0.003);
        }
        // displayName() = the player's /nick (Essentials and most nickname plugins set it), else their username
        player.sendActionBar(Component.text().color(NamedTextColor.GOLD)
                .append(Component.text("You lit ")).append(target.displayName()).append(Component.text("'s " + what + ".")).build());
        target.sendActionBar(Component.text().color(NamedTextColor.GOLD)
                .append(player.displayName()).append(Component.text(" lit your " + what + ".")).build());
    }

    private boolean hasLighter(PlayerInventory inv) {
        for (ItemStack s : inv.getContents()) {
            if (items.isLighter(s)) return true;
        }
        return false;
    }

    // ------------------------------------------------------------------ lighter

    private void toggleLighter(Player player, ItemStack lighter, EquipmentSlot hand) {
        if (lighters.isTricking(player)) return;
        LighterState state = items.lighterState(lighter);
        boolean opening = state == LighterState.CLOSED;
        items.setLighterState(lighter, opening ? LighterState.OPEN : LighterState.CLOSED);   // closing snuffs the flame
        player.getInventory().setItem(hand, lighter);
        player.getWorld().playSound(player.getLocation(),
                opening ? Sound.BLOCK_IRON_TRAPDOOR_OPEN : Sound.BLOCK_IRON_TRAPDOOR_CLOSE,
                SoundCategory.PLAYERS, 0.35f, 2.0f);
        if (state == LighterState.LIT && !lighters.hasLitLighterInHand(player)) lighters.removeLight(player);
    }

    private void leftClickLighter(Player player, ItemStack lighter) {
        if (lighters.isTricking(player)) return;
        switch (items.lighterState(lighter)) {
            case CLOSED -> player.sendActionBar(Component.text("Open the lighter first (right-click).", NamedTextColor.GRAY));
            case OPEN -> lighters.strike(player, EquipmentSlot.HAND, lighter);
            case LIT -> lighters.putOut(player, EquipmentSlot.HAND, lighter);
        }
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onSwapHands(PlayerSwapHandItemsEvent event) {
        Player player = event.getPlayer();
        if (!items.isLighter(player.getInventory().getItemInMainHand())) return;
        event.setCancelled(true);
        lighters.startTrick(player);
    }

    @EventHandler(ignoreCancelled = true)
    public void onDrop(PlayerDropItemEvent event) {
        if (lighters.isTricking(event.getPlayer())) {
            event.setCancelled(true);   // the lighter is in the air
            return;
        }
        Item dropped = event.getItemDrop();
        ItemStack stack = dropped.getItemStack();
        if (!items.isLighter(stack)) return;
        if (items.isLighterLit(stack)) items.setLighterState(stack, LighterState.OPEN);
        else items.showInHand(stack);   // in case it was dropped mid-trick
        dropped.setItemStack(stack);
    }

    /** Mid-trick the lighter is in the air: no moving it around the inventory. */
    @EventHandler(ignoreCancelled = true)
    public void onInventoryClick(InventoryClickEvent event) {
        if (event.getWhoClicked() instanceof Player p && lighters.isTricking(p)) event.setCancelled(true);
    }

    @EventHandler(ignoreCancelled = true)
    public void onInventoryDrag(InventoryDragEvent event) {
        if (event.getWhoClicked() instanceof Player p && lighters.isTricking(p)) event.setCancelled(true);
    }

    @EventHandler
    public void onDeath(PlayerDeathEvent event) {
        lighters.cancelTrick(event.getPlayer());
        for (ItemStack drop : event.getDrops()) {
            if (items.isLighter(drop)) {
                if (items.isLighterLit(drop)) items.setLighterState(drop, LighterState.OPEN);
                else items.showInHand(drop);
            }
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        Player player = event.getPlayer();
        lighters.cancelTrick(player);
        lighters.removeLight(player);
        for (EquipmentSlot hand : new EquipmentSlot[]{EquipmentSlot.HAND, EquipmentSlot.OFF_HAND}) {
            ItemStack s = player.getInventory().getItem(hand);
            if (items.isLighter(s)) {
                if (items.isLighterLit(s)) items.setLighterState(s, LighterState.OPEN);
                else items.showInHand(s);
                player.getInventory().setItem(hand, s);
            }
        }
        lastHandled.remove(player.getUniqueId());
    }

    private static void give(Player player, ItemStack stack) {
        Map<Integer, ItemStack> overflow = player.getInventory().addItem(stack);
        overflow.values().forEach(left -> player.getWorld().dropItemNaturally(player.getLocation(), left));
    }
}
