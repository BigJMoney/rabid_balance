/**
 * Antique Atlas Recipes
 *
 *
 */


// Real recipe for the Atlas
const atlas = Item.of('minecraft:book', {
  'minecraft:custom_name': Text.of('Antique Atlas')
})

function atlasRecipe(recipeEvent) {
  recipeEvent.shaped(
    atlas,
    [
      'ABB',
      'BBB',
      'BBB'
    ],
    {
      A: 'minecraft:book',
      B: 'minecraft:map'
    }
  ).id(`rabidbalance:antique_atlas`);
}

// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('antique_atlas')) {
  ServerEvents.recipes(atlasRecipe);
}
