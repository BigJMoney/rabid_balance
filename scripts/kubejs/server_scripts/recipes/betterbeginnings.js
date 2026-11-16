/**
 * Better Beginnings Recipes
 *
 *
 */


// Remove junk tools
//  These tools are useless with the Vanilla Backport mod
function removeUselessBBVBTools(recipeEvent) {
  recipeEvent.remove({ output: 'betterbeginnings:copper_sword' });
  recipeEvent.remove({ output: 'betterbeginnings:copper_axe' });
  recipeEvent.remove({ output: 'betterbeginnings:copper_pickaxe' });
  recipeEvent.remove({ output: 'betterbeginnings:copper_shovel' });
  recipeEvent.remove({ output: 'betterbeginnings:copper_hoe' });
}

// Remove OP Tool
function removeFirestarter(recipeEvent) {
  recipeEvent.remove({ output: 'betterbeginnings:firestarter' });
}

// Conditionally register mod recipe event callbacks
if (
  Platform.isLoaded('betterbeginnings') &&
  Platform.isLoaded('vanillabackport')
) {
    ServerEvents.recipes(removeUselessBBVBTools);
}

if (Platform.isLoaded('betterbeginnings')) {
    ServerEvents.recipes(removeFirestarter);
}
