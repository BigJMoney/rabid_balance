/**
 * Recipe Groups
 *  Managing recipe groups to reduce spam. Custom recipes are grouped in their own recipe file inside the custom recipe.
 *
 */


// -- Vanilla

// Dyes
function dyesGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: '#c:dyes' },
    function (recipe) { recipe.group('dyes') }
  )
}

// Beds with Dyed Beds
function bedsGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: '#minecraft:beds' },
    function (recipe) { recipe.category('building').group('bed') }
  )
}

// Carpets with dyed carpets
function carpetsGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: '#minecraft:wool_carpets' },
    function (recipe) { recipe.category('building').group('carpet') }
  )
}

// White wool with the others
function woolsGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: 'minecraft:white_wool' },
    function (recipe) { recipe.category('building').group('wool') }
  )
}

// -- Mods

// Backpacked
function shelvesGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { mod: 'backpacked', output: /.*_shelf$/ },
    function (recipe) { recipe.group('backpacked:shelves') }
  )
}

// Curious Chests
function chestsGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    [
      { mod: 'curiouschests', output: /.*_chest$/ },
      // Also add the minecraft chest to the same group
      { id: 'minecraft:chest' }
    ], function (recipe) { recipe.category('misc').group('chests') }
  )
}

// Simply Swords
function groupSSWeapons(recipeEvent) {
  recipeEvent.forEachRecipe(
    {
      output: '#simplyswords:swords',
      input: '#c:ingots/iron',
      type: 'minecraft:crafting_shaped'
    },
    function (recipe) { recipe.category('equipment').group('rabidbalance:iron_weapons') }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#simplyswords:swords',
      input: '#c:ingots/gold',
      type: 'minecraft:crafting_shaped'
    },
    function (recipe) { recipe.category('equipment').group('rabidbalance:gold_weapons') }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#simplyswords:swords',
      input: 'minecraft:diamond',
      type: 'minecraft:crafting_shaped'
    },
    function (recipe) { recipe.category('equipment').group('rabidbalance:diamond_weapons') }
  )
  // Netherite and Runic isn't in the recipe book, and isn't needed here
}

// Traveler's Backpack
function backpacksGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { mod: 'travelersbackpack', output: '#travelersbackpack:custom_travelers_backpack' },
    function (recipe) { recipe.group('travelersbackpack:backpacks') }
  )
}

// Vanilla Backport

// Wool slabs with dyed wool slabs
function woolSlabsGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: '#minecraft:wool_slabs' },
    function (recipe) { recipe.category('building').group('wool_slab') }
  )
}

// Wool stairs with dyed wool stairs
function woolStairsGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: '#minecraft:wool_stairs' },
    function (recipe) { recipe.category('building').group('wool_stairs') }
  )
}

// Cushions with dyed cushions
function cushionsGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: '#minecraft:cushions' },
    function (recipe) { recipe.category('building').group('cushion') }
  )
}

// Harnesses with dyed harnesses
function harnessesGroup(recipeEvent) {
  recipeEvent.forEachRecipe(
    { output: '#minecraft:harnesses' },
    function (recipe) { recipe.category('misc').group('harness') }
  )
}


// Register vanilla recipe event callbacks
ServerEvents.recipes(dyesGroup)
ServerEvents.recipes(bedsGroup)
ServerEvents.recipes(carpetsGroup)
ServerEvents.recipes(woolsGroup)

// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('backpacked')) {
  ServerEvents.recipes(shelvesGroup)
}

if (Platform.isLoaded('curiouschests')) {
  ServerEvents.recipes(chestsGroup)
}

if (Platform.isLoaded('simplyswords')) {
  ServerEvents.recipes(groupSSWeapons);
}

if (Platform.isLoaded('travelersbackpack')) {
  ServerEvents.recipes(backpacksGroup);
}

if (Platform.isLoaded('vanillabackport')) {
  ServerEvents.recipes(woolSlabsGroup);
  ServerEvents.recipes(woolStairsGroup);
  ServerEvents.recipes(cushionsGroup);
  ServerEvents.recipes(harnessesGroup);
}
