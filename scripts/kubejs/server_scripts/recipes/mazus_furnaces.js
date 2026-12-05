/**
 * Mazu's Furnaces
 *
 *
 */


// Remove campfire from the bloomery recipe
function fixedBloomery(recipeEvent) {
  recipeEvent.remove({ id: 'mazusfurnaces:bloomery' });
  recipeEvent.shaped(
    Item.of('mazusfurnaces:bloomery', 1),
    [
      ' A ',
      'ABA',
      'CCC'
    ],
    {
      A: 'minecraft:bricks',
      B: 'minecraft:charcoal',
      C: ['minecraft:smooth_stone', 'minecraft:stone_bricks']
    }
  ).id(`mazusfurnaces:bloomery`);
}

// Remove vanilla Netherite Ignot recipe
//  Otherwise Mazu's Nether Forge recipe will never get used
function removeVanillaNetherite(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:netherite_ingot' });
}

// Remove vanilla bread recipe
//  The kiln recipe for this is in the datapack
function removeVanillaBread(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:bread' });
}

// Easier obsidian lining
//  The obsidian lining isn't that great of an item, so it shouldn't require a ghast tear
function easierObsidianLining(recipeEvent) {
  recipeEvent.remove({ id: 'mazusfurnaces:obsidian_lining' });
  recipeEvent.shaped(
    Item.of('mazusfurnaces:obsidian_lining', 1),
    [
      'ABA',
      'BCB',
      'ABA'
    ],
    {
      A: 'minecraft:clay',
      B: 'minecraft:obsidian',
      C: 'minecraft:netherrack'
    }
  ).id(`rabidbalance:mazus/obsidian_lining`);
}


// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('mazusfurnaces')) {
  ServerEvents.recipes(fixedBloomery);
  ServerEvents.recipes(removeVanillaNetherite);
  ServerEvents.recipes(removeVanillaBread);
  ServerEvents.recipes(easierObsidianLining);
}
