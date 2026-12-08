/**
 * Minor Potions
 *
 *   A limited set of potions that are brewable before Netherwart, with half the duration.
 *
 */


StartupEvents.registry('potion', function (event) {

  // The base potion for all weak potions is called small potion
  event.create('small_potion')

  // -- All minor effects
  //     Several are commented out because not all potions should have minor variants

  // 3:00 -> 1:00
  event.create('minor_swiftness')
    .effect('minecraft:speed', 1200, 0)
  event.create('minor_strength')
    .effect('minecraft:strength', 1200, 0)
  event.create('minor_leaping')
    .effect('minecraft:jump_boost', 1200, 0)
  // event.create('minor_fire_resistance')
  //   .effect('minecraft:fire_resistance', 1200, 0)
  event.create('minor_water_breathing')
    .effect('minecraft:water_breathing', 1200, 0)
  event.create('minor_night_vision')
    .effect('minecraft:night_vision', 1200, 0)
  event.create('minor_invisibility')
    .effect('minecraft:invisibility', 1200, 0)
  event.create('minor_wind_charging')
    .effect('minecraft:wind_charged', 1200, 0)
  event.create('minor_weaving')
    .effect('minecraft:weaving', 1200, 0)
  // event.create('minor_oozing')
  //   .effect('minecraft:oozing', 1200, 0)
  // event.create('minor_infestation')
  //   .effect('minecraft:infested', 1200, 0)

  // 1:30 -> 0:30
  event.create('minor_slowness')
    .effect('minecraft:slowness', 600, 0)
  // event.create('minor_weakness')
  //   .effect('minecraft:weakness', 600, 0)
  event.create('minor_slow_falling')
    .effect('minecraft:slow_falling', 600, 0)

  // 0:45 -> 0:15
  event.create('minor_poison')
    .effect('minecraft:poison', 300, 0)
  // event.create('minor_regeneration')
  //   .effect('minecraft:regeneration', 300, 0)

  // 0:20 -> 0:10; uses Slowness III and Resistance II
  event.create('turtle_apprentice')
    .effect('minecraft:slowness', 200, 2)
    .effect('minecraft:resistance', 200, 1)

  // There is no minor potion of Luck

  // Minor healing and harming have regular potency because the regular recipes have been buffed
  event.create('minor_healing')
    .effect('minecraft:instant_health', 1, 0)
  event.create('minor_harming')
    .effect('minecraft:instant_damage', 1, 0)

})
