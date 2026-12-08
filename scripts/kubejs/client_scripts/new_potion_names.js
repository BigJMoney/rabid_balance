/**
 * Language Name Strings for New Potions
 *
 *
 */


ClientEvents.lang('en_us', function (event) {

  // Potion ID, name prefix, effect name
  var potions = [
    ['minor_swiftness', 'Minor ', 'Swiftness'],
    ['minor_strength', 'Minor ', 'Strength'],
    ['minor_leaping', 'Minor ', 'Leaping'],
    ['minor_fire_resistance', 'Minor ', 'Fire Resistance'],
    ['minor_water_breathing', 'Minor ', 'Water Breathing'],
    ['minor_night_vision', 'Minor ', 'Night Vision'],
    ['minor_invisibility', 'Minor ', 'Invisibility'],
    ['minor_wind_charging', 'Minor ', 'Wind Charging'],
    ['minor_weaving', 'Minor ', 'Weaving'],
    ['minor_oozing', 'Minor ', 'Oozing'],
    ['minor_infestation', 'Minor ', 'Infestation'],
    ['minor_slowness', 'Minor ', 'Slowness'],
    ['minor_weakness', 'Minor ', 'Weakness'],
    ['minor_slow_falling', 'Minor ', 'Slow Falling'],
    ['minor_poison', 'Minor ', 'Poison'],
    ['minor_regeneration', 'Minor ', 'Regeneration'],
    ['turtle_apprentice', '', 'the Turtle Apprentice'],
    ['minor_luck', 'Minor ', 'Luck'],
    ['minor_healing', 'Minor ', 'Healing'],
    ['minor_harming', 'Minor ', 'Harming'],

    // Stronger harming and healing potions
    ['super_healing', '', 'Healing III'],
    ['super_harming', '', 'Harming III']
  ]

  var i
  var id
  var prefix
  var name

  for (i = 0; i < potions.length; i++) {
    id = potions[i][0]
    prefix = potions[i][1]
    name = potions[i][2]

    // Normal potions
    event.add(
      'item.minecraft.potion.effect.' + id,
      prefix + 'Potion of ' + name
    )

    // Splash potions
    event.add(
      'item.minecraft.splash_potion.effect.' + id,
      prefix + 'Splash Potion of ' + name
    )

    // Lingering potions
    event.add(
      'item.minecraft.lingering_potion.effect.' + id,
      prefix + 'Lingering Potion of ' + name
    )

    // Tipped arrows
    event.add(
      'item.minecraft.tipped_arrow.effect.' + id,
      prefix + 'Arrow of ' + name
    )
  }

  // -- Small potion
  event.add(
    'item.minecraft.potion.effect.small_potion',
    'Small Potion'
  )
  event.add(
    'item.minecraft.splash_potion.effect.small_potion',
    'Small Splash Potion'
  )
  event.add(
    'item.minecraft.lingering_potion.effect.small_potion',
    'Small Lingering Potion'
  )
  event.add(
    'item.minecraft.tipped_arrow.effect.small_potion',
    'Arrow of Small Potion'
  )
})
