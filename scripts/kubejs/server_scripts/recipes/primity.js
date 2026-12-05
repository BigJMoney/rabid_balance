/**
 * Primity Recipes
 *
 *
 */


// Set some metal item recipes to only use cast iron instead of both it and iron
function castIronRecipes(recipeEvent) {

  // Anvil
  recipeEvent.remove({ id: 'minecraft:anvil' });
  recipeEvent.remove({ id: 'primity:minecraft/anvil' });
  recipeEvent.shaped(
    Item.of('minecraft:anvil', 1),
    [
      'AAA',
      ' B ',
      'BBB'
    ],
    {
      A: 'primity:cast_iron_block',
      B: 'primity:cast_iron_ingot'
    }
  ).id(`primity:minecraft/anvil`);

  // Chain
  //  Also grant 4 instead of 1
  recipeEvent.remove({ id: 'minecraft:chain' });
  recipeEvent.remove({ id: 'primity:minecraft/chain' });
  recipeEvent.shaped(
    Item.of('minecraft:chain', 4),
    [
      ' A ',
      ' B ',
      ' A '
    ],
    {
      A: 'primity:cast_iron_nugget',
      B: 'primity:cast_iron_ingot'
    }
  ).id(`primity:minecraft/chain`);

  // Cauldron
  recipeEvent.remove({ id: 'minecraft:cauldron' });
  recipeEvent.remove({ id: 'primity:minecraft/cauldron' });
  recipeEvent.shaped(
    Item.of('minecraft:cauldron', 1),
    [
      'A A',
      'A A',
      'AAA'
    ],
    {
      A: 'primity:cast_iron_ingot'
    }
  ).id(`primity:minecraft/cauldron`);

  // Tripwire hook
  recipeEvent.remove({ id: 'minecraft:tripwire_hook' });
  recipeEvent.shaped(
    Item.of('minecraft:tripwire_hook', 2),
    [
      ' A ',
      ' B ',
      ' C '
    ],
    {
      A: 'primity:cast_iron_ingot',
      B: 'minecraft:stick',
      C: '#minecraft:planks'
    }
  ).id(`primity:minecraft/tripwire_hook`);

  // Hopper
  recipeEvent.remove({ id: 'minecraft:hopper' });
  recipeEvent.remove({ id: 'primity:minecraft/hopper' });
  recipeEvent.shaped(
    Item.of('minecraft:hopper', 1),
    [
      'A A',
      'ABA',
      ' A '
    ],
    {
      A: 'primity:cast_iron_ingot',
      B: 'minecraft:chest'
    }
  ).id(`primity:minecraft/hopper`);

  // Smithing table
  recipeEvent.remove({ id: 'minecraft:smithing_table' });
  recipeEvent.remove({ id: 'primity:minecraft/smithing_table' });
  recipeEvent.shaped(
    Item.of('minecraft:smithing_table', 1),
    [
      'AA ',
      'BB ',
      'BB '
    ],
    {
      A: 'primity:cast_iron_ingot',
      B: '#minecraft:planks'
    }
  ).id(`primity:minecraft/smithing_table`);

  // Rails
  recipeEvent.remove({ id: 'minecraft:rail' });
  recipeEvent.shaped(
    Item.of('minecraft:rail', 24),
    [
      'A A',
      'BCB',
      'A A'
    ],
    {
      A: '#minecraft:planks',
      B: 'primity:cast_iron_ingot',
      C: 'minecraft:stick'
    }
  ).id(`primity:minecraft/rail`);

  // Detector rail
  recipeEvent.remove({ id: 'minecraft:detector_rail' });
  recipeEvent.shaped(
    Item.of('minecraft:detector_rail', 6),
    [
      'A A',
      'BCB',
      'ADA'
    ],
    {
      A: '#minecraft:planks',
      B: 'primity:cast_iron_ingot',
      C: 'minecraft:stone_pressure_plate',
      D: 'minecraft:redstone'
    }
  ).id(`primity:minecraft/detector_rail`);

  // Activator rails
  recipeEvent.remove({ id: 'minecraft:activator_rail' });
  recipeEvent.shaped(
    Item.of('minecraft:activator_rail', 6),
    [
      'A A',
      'BCB',
      'ADA'
    ],
    {
      A: '#minecraft:planks',
      B: 'primity:cast_iron_ingot',
      C: 'minecraft:redstone_torch',
      D: 'minecraft:stick'
    }
  ).id(`primity:minecraft/activator_rail`);

  // Lantern
  recipeEvent.remove({ id: 'minecraft:lantern' });
  recipeEvent.remove({ id: 'primity:minecraft/lantern' });
  recipeEvent.shaped(
    Item.of('minecraft:lantern', 1),
    [
      'AAA',
      'ABA',
      'AAA'
    ],
    {
      A: 'primity:cast_iron_nugget',
      B: 'minecraft:torch'
    }
  ).id(`primity:minecraft/lantern`);

  // Soul lantern
  recipeEvent.remove({ id: 'minecraft:soul_lantern' });
  recipeEvent.shaped(
    Item.of('minecraft:soul_lantern', 1),
    [
      'AAA',
      'ABA',
      'AAA'
    ],
    {
      A: 'primity:cast_iron_nugget',
      B: 'minecraft:soul_torch'
    }
  ).id(`primity:minecraft/soul_lantern`);

}

// Remove junk tools
//  These tools are useless when using the Primitiy mod
//  I do this here instead of the config because I want to keep the other stone tools
function removeUselessPrimTools(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:wooden_axe' });
  recipeEvent.remove({ id: 'minecraft:wooden_pickaxe' });
  recipeEvent.remove({ id: 'minecraft:wooden_shovel' });
  recipeEvent.remove({ id: 'minecraft:wooden_hoe' });

  recipeEvent.remove({ id: 'minecraft:stone_pickaxe' });
}

// Balance the OP fire starter item
function harderFireStarter(recipeEvent) {
  recipeEvent.remove({ id: 'primity:fire_starter' });
  recipeEvent.shaped(
    Item.of('primity:fire_starter', {'minecraft:max_damage': 16}),
    [
      ' B ',
      ' A ',
      'CD '
    ],
    {
      A: 'minecraft:stick',
      B: 'minecraft:bow',
      C: '#primity:tinder',
      D: 'better_campfires:firewood'
    }
  ).id(`primity:fire_starter`);
}

// I don't like how flint tools are made differently than other tools
//  (that will change if I install the Overgeared mod)

// Remove flint tool head recipes
function removeToolHeads(recipeEvent) {
  recipeEvent.remove({ id: 'primity:flint_pickaxe_head' });
  recipeEvent.remove({ id: 'primity:flint_axe_head' });
  recipeEvent.remove({ id: 'primity:flint_shovel_head' });
  recipeEvent.remove({ id: 'primity:flint_hoe_head' });

  recipeEvent.remove({ id: 'primity:flint_blade' });
}

// Change flint tool recipes to match Vanilla recipe style
function flintToolsRecipes(recipeEvent) {

  // Pickaxe
  recipeEvent.shaped(
    Item.of('primity:flint_pickaxe', 1),
    [
      'AAA',
      ' B ',
      ' B '
    ],
    {
      A: 'minecraft:flint',
      B: 'minecraft:stick'
    }
  ).id(`primity:flint_pickaxe`);

  // Axe
  recipeEvent.shaped(
    Item.of('primity:flint_axe', 1),
    [
      'AA ',
      'AB ',
      ' B '
    ],
    {
      A: 'minecraft:flint',
      B: 'minecraft:stick'
    }
  ).id(`primity:flint_axe`);

  // Shovel
  recipeEvent.shaped(
    Item.of('primity:flint_shovel', 1),
    [
      ' A ',
      ' B ',
      ' B '
    ],
    {
      A: 'minecraft:flint',
      B: 'minecraft:stick'
    }
  ).id(`primity:flint_shovel`);

  // Hoe
  recipeEvent.shaped(
    Item.of('primity:flint_hoe', 1),
    [
      'AA ',
      ' B ',
      ' B '
    ],
    {
      A: 'minecraft:flint',
      B: 'minecraft:stick'
    }
  ).id(`primity:flint_hoe`);

  // Sword
  recipeEvent.shaped(
    Item.of('primity:flint_sword', 1),
    [
      ' A ',
      ' A ',
      ' B '
    ],
    {
      A: 'minecraft:flint',
      B: 'minecraft:stick'
    }
  ).id(`primity:flint_sword`);
}


// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('primity')) {
  ServerEvents.recipes(castIronRecipes);
  ServerEvents.recipes(removeUselessPrimTools);
  ServerEvents.recipes(removeToolHeads);
  ServerEvents.recipes(flintToolsRecipes);
}

if (
  Platform.isLoaded('primity') &&
  Platform.isLoaded('better_campfires')
) {
  ServerEvents.recipes(harderFireStarter);
}
