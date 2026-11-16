/**
 * Simply Swords Recipes
 *
 *
 */


// Group Weapons (reduce recipe spam)
function groupSSWeapons(recipeEvent) {
  recipeEvent.forEachRecipe(
    {
      output: '#simplyswords:swords',
      input: '#c:ingots/iron',
      type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:iron_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#simplyswords:swords',
      input: '#c:ingots/gold',
      type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:gold_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#simplyswords:swords',
      input: 'minecraft:diamond',
      type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:diamond_weapons')
    }
  )
  // Netherite and Runic isn't in the recipe book, and isn't needed here
}


// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('simplyswords')) {
  ServerEvents.recipes(groupSSWeapons);
}
