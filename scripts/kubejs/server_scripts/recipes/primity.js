/**
 * Primity Recipes
 *
 *
 */


// Remove junk tools
//  These tools are useless with the Primitiy mod
function removeUselessPrimTools(recipeEvent) {
  recipeEvent.remove({ output: 'minecraft:wooden_axe' });
  recipeEvent.remove({ output: 'minecraft:wooden_pickaxe' });
  recipeEvent.remove({ output: 'minecraft:wooden_shovel' });
  recipeEvent.remove({ output: 'minecraft:wooden_hoe' });

  recipeEvent.remove({ output: 'minecraft:stone_pickaxe' });
}

// This recipe also needs to be removed if Better Beginnings is installed with Primity
function removeUselessPrimTools2(recipeEvent) {
  recipeEvent.remove({ output: 'betterbeginnings:stone_pickaxe' });
}

// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('primity')) {
  ServerEvents.recipes(removeUselessPrimTools);
}
if (
  Platform.isLoaded('primity') &&
  Platform.isLoaded('betterbeginnings')
) {
  ServerEvents.recipes(removeUselessPrimTools2);
}
