/**
 * Minor Potion Recipes
 *
 *   For item creation, see: startup_scripts/weak_potions.js
 *
 */


MoreJS.registerPotionBrewing(function (event) {

  // Small potion is the base
  event.addPotionBrewing(
    'minecraft:spore_blossom',
    'minecraft:water',
    'kubejs:small_potion'
  )

  // -- Minor recipes

  event.addPotionBrewing(
    'minecraft:sugar',
    'kubejs:small_potion',
    'kubejs:minor_swiftness'
  )

  event.addPotionBrewing(
    'minecraft:blaze_powder',
    'kubejs:small_potion',
    'kubejs:minor_strength'
  )

  event.addPotionBrewing(
    'minecraft:rabbit_foot',
    'kubejs:small_potion',
    'kubejs:minor_leaping'
  )

  // event.addPotionBrewing(
  //   'minecraft:magma_cream',
  //   'kubejs:small_potion',
  //   'kubejs:minor_fire_resistance'
  // )

  event.addPotionBrewing(
    'minecraft:pufferfish',
    'kubejs:small_potion',
    'kubejs:minor_water_breathing'
  )

  event.addPotionBrewing(
    'minecraft:golden_carrot',
    'kubejs:small_potion',
    'kubejs:minor_night_vision'
  )

  event.addPotionBrewing(
    'minecraft:spider_eye',
    'kubejs:small_potion',
    'kubejs:minor_poison'
  )

  // event.addPotionBrewing(
  //   'minecraft:ghast_tear',
  //   'kubejs:small_potion',
  //   'kubejs:minor_regeneration'
  // )

  // event.addPotionBrewing(
  //   'minecraft:fermented_spider_eye',
  //   'kubejs:small_potion',
  //   'kubejs:minor_weakness'
  // )

  event.addPotionBrewing(
    'minecraft:phantom_membrane',
    'kubejs:small_potion',
    'kubejs:minor_slow_falling'
  )

  event.addPotionBrewing(
    'minecraft:turtle_helmet',
    'kubejs:small_potion',
    'kubejs:turtle_apprentice'
  )

  event.addPotionBrewing(
    'minecraft:breeze_rod',
    'kubejs:small_potion',
    'kubejs:minor_wind_charging'
  )

  event.addPotionBrewing(
    'minecraft:cobweb',
    'kubejs:small_potion',
    'kubejs:minor_weaving'
  )

  // event.addPotionBrewing(
  //   'minecraft:slime_block',
  //   'kubejs:small_potion',
  //   'kubejs:minor_oozing'
  // )

  // event.addPotionBrewing(
  //   'minecraft:stone',
  //   'kubejs:small_potion',
  //   'kubejs:minor_infestation'
  // )

  // Fermented spider eye conversions.
  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'kubejs:minor_night_vision',
    'kubejs:minor_invisibility'
  )

  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'kubejs:minor_swiftness',
    'kubejs:minor_slowness'
  )

  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'kubejs:minor_leaping',
    'kubejs:minor_slowness'
  )

  // Healing and harming
  event.addPotionBrewing(
    'minecraft:glistering_melon_slice',
    'kubejs:small_potion',
    'kubejs:minor_healing'
  )
  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'kubejs:minor_healing',
    'kubejs:minor_harming'
  )
  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'kubejs:minor_poison',
    'kubejs:minor_harming'
  )

  // There is no minor potion of luck (and no recipe for it)

})
