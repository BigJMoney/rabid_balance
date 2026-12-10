/**
 * Loot Modifications
 *
 */


const TOOLS = ['pickaxe', 'axe', 'shovel', 'hoe', 'sword'];
const ARMORS = ['helmet', 'chestplate', 'leggings', 'boots'];


LootJS.modifiers(lootModEvent => {

  // ---- Vanilla

  // Cows guarantee 1 leather, might give an additional (plus the default drop chance)
  const extraLeather = LootEntry.of("minecraft:leather", 1)
    .applyEnchantmentBonus([0, 1]);
  lootModEvent.addEntityModifier("minecraft:cow").addLoot(extraLeather);

  // Chickens guarantee 1 feather, might give an additional (plus the default drop chance)
  const extraFeather = LootEntry.of("minecraft:feather", 1)
    .applyEnchantmentBonus([0, 1]);
  lootModEvent.addEntityModifier("minecraft:chicken").addLoot(extraFeather);

  // Rabbits guarantee 1 hide, might give an additional (plus the default drop chance)
  const extraHide = LootEntry.of("minecraft:rabbit_hide", 1)
    .applyEnchantmentBonus([0, 1]);
  lootModEvent.addEntityModifier("minecraft:rabbit").addLoot(extraHide);

  // Replace iron ingots in chests with iron / copper probability
  const chestLoot = lootModEvent.addTableModifier(LootType.CHEST)
  chestLoot.replaceLoot(
    "minecraft:iron_ingot",
    LootEntry.alternative(
      LootEntry.of("minecraft:copper_ingot").randomChance(0.33),
      LootEntry.of("minecraft:iron_ingot")
    ),
    true
  )

  // Replace healing and harming potions with their minor variants
  lootModEvent.addTableModifier(/.*/)
    .modifyLoot(
      ItemFilter.hasComponent('minecraft:potion_contents'),
      function (stack) {
        var contents = stack.get('minecraft:potion_contents')

        if (contents == null || !contents.potion().isPresent()) {
          return stack
        }

        var key = contents.potion().get().unwrapKey()

        if (!key.isPresent()) {
          return stack
        }

        // Convert the Java resource identifier to a native JS string.
        var potionId = String(key.get().location())

        if (potionId === 'minecraft:healing') {
          stack.setPotionId('kubejs:minor_healing')
        } else if (potionId === 'minecraft:harming') {
          stack.setPotionId('kubejs:minor_harming')
        }

        return stack
      }
    )


  // ---- Primity

  if (Platform.isLoaded('primity')) {

    // Special replacements for the Bonus Chest
    let bonusChestLoot = lootModEvent.addTableModifier('minecraft:chests/spawn_bonus_chest')
    bonusChestLoot.replaceLoot('minecraft:stone_pickaxe', 'primity:flint_shovel')
    bonusChestLoot.replaceLoot('minecraft:wooden_pickaxe', 'minecraft:flint')


    // Generic replacements
    // - Replace all instances of stone pickaxe with flint pickaxe
    // - Remove all instances of invalid wooden tools
    let allLoot = lootModEvent.addTableModifier(/.*/)
    allLoot.replaceLoot('minecraft:stone_pickaxe', 'primity:flint_pickaxe')
    allLoot.removeLoot('minecraft:wooden_pickaxe')
    allLoot.removeLoot('minecraft:wooden_axe')
    allLoot.removeLoot('minecraft:wooden_hoe')
    allLoot.removeLoot('minecraft:wooden_shovel')

    // Cast iron loot replacement
    chestLoot.replaceLoot(
      "minecraft:iron_ingot",
      LootEntry.alternative(
        LootEntry.of("primity:cast_iron_ingot").randomChance(0.5),
        LootEntry.of("minecraft:iron_ingot")
      ),
      true
    )
    chestLoot.replaceLoot(
      "minecraft:iron_block",
      LootEntry.alternative(
        LootEntry.of("primity:cast_iron_block").randomChance(0.5),
        LootEntry.of("minecraft:iron_block")
      ),
      true
    )

  }


  // ---- Vanilla Backport

  if (Platform.isLoaded('vanillabackport')) {

    // Replace iron loot with iron / copper probability
    TOOLS.forEach(tool => {
      chestLoot.replaceLoot(
        `minecraft:iron_${tool}`,
        LootEntry.alternative(
          LootEntry.of(`minecraft:copper_${tool}`).randomChance(0.5),
          LootEntry.of(`minecraft:iron_${tool}`)
        ),
        true
      )
    }
    )

    ARMORS.forEach(armor => {
      chestLoot.replaceLoot(
        `minecraft:iron_${armor}`,
        LootEntry.alternative(
          LootEntry.of(`minecraft:copper_${armor}`).randomChance(0.5),
          LootEntry.of(`minecraft:iron_${armor}`)
        ),
        true
      )
    }
    )

    // Fix the over-injection of spears (also a modern vanilla issue)
    chestLoot.replaceLoot(
      `minecraft:copper_spear`,
      LootEntry.alternative(
        LootEntry.of(`minecraft:copper_sword`).randomChance(0.5),
        LootEntry.of(`minecraft:copper_spear`)
      ),
      true
    )
    chestLoot.replaceLoot(
      `minecraft:iron_spear`,
      LootEntry.alternative(
        LootEntry.of(`minecraft:iron_sword`).randomChance(0.5),
        LootEntry.of(`minecraft:iron_spear`)
      ),
      true
    )

  }

  // ---- Waystones

  if (Platform.isLoaded('waystones')) {

    // Waystones drop obsidian instead of a waystone
    lootModEvent
      .addTableModifier('waystones:blocks/waystone')
      .replaceLoot('waystones:waystone', 'minecraft:obsidian')
  }


  // ---- Supplementaries

  // Add flax to desert house (actually, this should be done in a datapack)

})
