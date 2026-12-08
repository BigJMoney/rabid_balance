/**
 * Better Beginnings Recipes
 *
 *
 */


// Remove OP Firestarter
function removeFirestarter(recipeEvent) {
  recipeEvent.remove({ id: 'betterbeginnings:firetarter' });  // yes, 'firetarter' :-P
}

// Remove junk tools
//  These tools are useless with the Vanilla Backport mod
function removeUselessBBVBTools(recipeEvent) {
  recipeEvent.remove({ id: 'betterbeginnings:copper_sword' });
  recipeEvent.remove({ id: 'betterbeginnings:copper_axe' });
  recipeEvent.remove({ id: 'betterbeginnings:copper_pickaxe' });
  recipeEvent.remove({ id: 'betterbeginnings:copper_shovel' });
  recipeEvent.remove({ id: 'betterbeginnings:copper_hoe' });
}

// Make cobblestone from rock a bit more annoying
function harderCobblestone(recipeEvent) {
  recipeEvent.remove({ id: 'betterbeginnings:cobblestone' });
  recipeEvent.shaped(
    Item.of('minecraft:cobblestone', 1),
    [
      'AAA',
      'AAA',
      'AAA'
    ],
    {
      A: 'betterbeginnings:rock_block'
    }
  ).id(`minecraft:cobblestone`);
}

// // ** I don't know why this is here, it doesn't work **
// // This recipe also needs to be removed if Better Beginnings is installed with Primity
// function removeUselessBBPTools(recipeEvent) {
//   recipeEvent.remove({ id: 'betterbeginnings:stone_pickaxe' });
// }

// Remove copper smelting on campfire when Mazu's is installed
function removeCampfireCopper(recipeEvent) {
  recipeEvent.remove({ id: 'betterbeginnings:raw_copper_campfire' });
}


// Weaken the hatchet so that the player is encouraged to make something better ASAP
function weakerHatchet(recipeEvent) {
    const hatchet = Item.of('betterbeginnings:stone_hatchet', {
      'minecraft:max_damage': 32,
      //'minecraft:damage': 1,
      //'minecraft:max_stack_size': 1,
      'minecraft:tool': {
          defaultMiningSpeed: 1.0,
          damagePerBlock: 1,
          rules: [
              {
                  blocks: '#minecraft:incorrect_for_wood_tool',
                  correctForDrops: false
              },
              {
                  blocks: '#minecraft:mineable/axe',
                  speed: 1.0,
                  correctForDrops: true
              }
          ]
      }
    })

    recipeEvent.shaped(hatchet, [
        'A',
        'B'
    ], {
        A: 'betterbeginnings:rock_block',
        B: 'minecraft:stick'
    }).id('betterbeginnings:stone_hatchet')
}




// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('betterbeginnings')) {
    ServerEvents.recipes(removeFirestarter);
    ServerEvents.recipes(harderCobblestone);
    ServerEvents.recipes(weakerHatchet);
}

if (
  Platform.isLoaded('betterbeginnings') &&
  Platform.isLoaded('vanillabackport')
) {
    ServerEvents.recipes(removeUselessBBVBTools);
}

if (
  Platform.isLoaded('primity') &&
  Platform.isLoaded('mazusfurnaces')
) {
  ServerEvents.recipes(removeCampfireCopper);
}
