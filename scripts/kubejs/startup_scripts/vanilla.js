/**
 * Vanilla changes
 *
 *
 */


// Soups / stews can be eaten even when full and stack to 8
function buffBowlFoods(itemModEvent) {

  const foods = [
    'minecraft:mushroom_stew',
    'minecraft:suspicious_stew',
    'minecraft:beetroot_soup',
    'minecraft:rabbit_stew'
  ]

  for (const food of foods) {
    itemModEvent.modify(food, item => {
      item.maxStackSize = 8
      item.modifyFood(food => {
        food.alwaysEdible()
        food.saturation(0.6)
      })
    })
  }

}

// Earth requires a shovel to harvest
function earthNeedsShovel(blockEvent) {
  const data = JsonIO.read('kubejs/config/dirt.json')

  // Modify all #dirt blocks
  if (data != null) {
      blockEvent.modify(data.blocks, block => {
          block.requiresTool = true
      })
  }

  // Modify all the blocks below
  blockEvent.modify([
    'minecraft:clay',
    'minecraft:farmland',
    'minecraft:dirt_path',
    'minecraft:soul_soil',
    'minecraft:soul_sand'
  ], block => {
      block.requiresTool = true
  })

  // Revert the requirement for any blocks whose correct tool is a hoe instead of shovel
  blockEvent.modify('minecraft:moss_block', block => {
      block.requiresTool = false
  })

  if (Platform.isLoaded('vanillabackport')) {
    blockEvent.modify('minecraft:pale_moss_block', block => {
        block.requiresTool = false
    })
  }

}

// Add new tier 3 healing and harming potions
StartupEvents.registry('potion', function (event) {
  event.create('super_healing')
    .effect('minecraft:instant_health', 1, 2)
  event.create('super_harming')
    .effect('minecraft:instant_damage', 1, 2)
})


// Register recipe event callbacks
ItemEvents.modification(buffBowlFoods)
BlockEvents.modification(earthNeedsShovel)
