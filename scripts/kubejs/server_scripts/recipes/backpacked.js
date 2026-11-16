/**
 * Backpacked Recipes
 *
 *
 */

// Put all shelf recipes in one group
function shelfRecipes(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: /^backpacked:.*_shelf$/ },
    function (recipe) {
      recipe.group('backpacked:shelves')
    }
  )
}

// Conditionally register mod recipe event callbacks
if (
  Platform.isLoaded('backpacked')
) {
  ServerEvents.recipes(shelfRecipes)
}
