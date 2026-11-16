/**
 * Simply Traps Recipes
 *
 *
 */


// Remove leaf recipe for vine wire
function removeLeafVinewire(recipeEvent) {
  recipeEvent.remove({ id: 'simply_traps:ivy_wire_recipe_leaves' });
}


// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('simply_traps')) {
    ServerEvents.recipes(removeLeafVinewire);
}
