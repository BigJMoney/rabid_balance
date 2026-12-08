/**
 * Vanilla Recipes
 *
 *
 */


const WOODS = [
  'spruce',
  'cherry',
  'mangrove',
  'oak',
  'dark_oak',
  'birch',
  'jungle',
  'acacia',
  'pale_oak'  // todo: Fix
];

//todo: add modded armors that are relevant (in their respective mod script files, *not here*)
const HEAVY_ARMOR_MATS = {
  copper: 'copper_ingot', // todo: Fix
  golden: 'gold_ingot',
  iron: 'iron_ingot',
  diamond: 'diamond'
};


// Crossbow is easier to craft (no ingot needed)
//  The crossbow is already overshadowed by the bow; this can only help
function easierCrossbow(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:crossbow' });
  recipeEvent.shaped(
    Item.of('minecraft:crossbow', 1),
    [
      'ACA',
      'BBB',
      ' A '
    ],
    {
      A: 'minecraft:stick',
      B: 'minecraft:string',
      C: 'minecraft:tripwire_hook'
    }
  ).id(`rabidbalance:crossbow`);
}

// Boats are more difficult to craft
function boatRecipes(recipeEvent) {

  WOODS.forEach(wood => {
    recipeEvent.remove({ id: `minecraft:${wood}_boat` });
    recipeEvent.shaped(
      Item.of(`minecraft:${wood}_boat`, 1),
      [
        'ABA',
        'AAA'
      ],
      {
        A: `minecraft:${wood}_planks`,
        B: '#c:nuggets'
      }
    ).group('boat').id(`minecraft:${wood}_boat`);
  })

  // ...except the bamboo raft cause that's fun
  recipeEvent.remove({ id: `minecraft:bamboo_raft` });
  recipeEvent.shaped(
    Item.of('minecraft:bamboo_raft', 1),
    [
      '   ',
      'AAA'
    ],
    {
      A: 'minecraft:bamboo_planks'
    }
  ).group('boat').id('minecraft:bamboo_raft');

}


// ** Commented out while I'm using the Primity mod **
// Rails are easier to craft

// // Rails
// function railRecipe(recipeEvent) {
//   recipeEvent.remove({ id: 'minecraft:rail' });
//   recipeEvent.shaped(
//     Item.of('minecraft:rail', 24),
//     [
//       'A A',
//       'BCB',
//       'A A'
//     ],
//     {
//       A: '#minecraft:planks',
//       B: 'minecraft:iron_ingot',
//       C: 'minecraft:stick'
//     }
//   );
// }
//
// // Powered rails
// function poweredRailRecipe(recipeEvent) {
//   recipeEvent.remove({ id: 'minecraft:powered_rail' });
//   recipeEvent.shaped(
//     Item.of('minecraft:powered_rail', 6),
//     [
//       'A A',
//       'BCB',
//       'ADA'
//     ],
//     {
//       A: '#minecraft:planks',
//       B: 'minecraft:copper_ingot',
//       C: 'minecraft:stick',
//       D: 'minecraft:redstone'
//     }
//   );
// }
//
// // Detector rail
// function detectorRailRecipe(recipeEvent) {
//   recipeEvent.remove({ id: 'minecraft:detector_rail' });
//   recipeEvent.shaped(
//     Item.of('minecraft:detector_rail', 6),
//     [
//       'A A',
//       'BCB',
//       'ADA'
//     ],
//     {
//       A: '#minecraft:planks',
//       B: 'minecraft:iron_ingot',
//       C: 'minecraft:stone_pressure_plate',
//       D: 'minecraft:redstone'
//     }
//   );
// }
//
// // Activator rail
// function activatorRailRecipe(recipeEvent) {
//   recipeEvent.remove({ id: 'minecraft:activator_rail' });
//   recipeEvent.shaped(
//     Item.of('minecraft:activator_rail', 6),
//     [
//       'A A',
//       'BCB',
//       'ADA'
//     ],
//     {
//       A: '#minecraft:planks',
//       B: 'minecraft:iron_ingot',
//       C: 'minecraft:redstone_torch',
//       D: 'minecraft:stick'
//     }
//   );
// }


function leatherHelmetRecipe(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:leather_helmet' });
  recipeEvent.shaped(
    Item.of('minecraft:leather_helmet', 1),
    [
      'BAB',
      'A A'
    ],
    {
      A: 'minecraft:leather',
      B: ['#c:nuggets', '#rabidbalance:leather_joinery']
    }
  ).group('leather_armor').id('minecraft:leather_helmet');
}

function leatherChestplateRecipe(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:leather_chestplate' });
  recipeEvent.shaped(
    Item.of('minecraft:leather_chestplate', 1),
    [
      'A A',
      'BAB',
      'BAB'
    ],
    {
      A: 'minecraft:leather',
      B: ['#c:nuggets', '#rabidbalance:leather_joinery']
    }
  ).group('leather_armor').id('minecraft:leather_chestplate');
}

function leatherLeggingsRecipe(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:leather_leggings' });
  recipeEvent.shaped(
    Item.of('minecraft:leather_leggings', 1),
    [
      'ABA',
      'A A',
      'B B'
    ],
    {
      A: 'minecraft:leather',
      B: ['#c:nuggets', '#rabidbalance:leather_joinery']
    }
  ).group('leather_armor').id('minecraft:leather_leggings');
}

function leatherBootsRecipe(recipeEvent) {
  recipeEvent.remove({ id: 'minecraft:leather_boots' });
  recipeEvent.shaped(
    Item.of('minecraft:leather_boots', 1),
    [
      'B B',
      'A A'
    ],
    {
      A: 'minecraft:leather',
      B: ['#c:nuggets', '#rabidbalance:leather_joinery']
    }
  ).group('leather_armor').id('minecraft:leather_boots');
}

// Leather armor can be recycled (leather enhancement #1)
function recycledLeatherRecipes(recipeEvent) {
  recipeEvent.shapeless(
    Item.of('minecraft:leather', 1),
    [
      'minecraft:leather_helmet'
    ]
  );
  recipeEvent.shapeless(
    Item.of('minecraft:leather', 3),
    [
      'minecraft:leather_chestplate'
    ]
  );
  recipeEvent.shapeless(
    Item.of('minecraft:leather', 2),
    [
      'minecraft:leather_leggings'
    ]
  );
  recipeEvent.shapeless(
    Item.of('minecraft:leather', 1),
    [
      'minecraft:leather_boots'
    ]
  );
}

// Heavy armor requires leather
function heavyArmorRecipes(recipeEvent) {

  Object.entries(HEAVY_ARMOR_MATS).forEach(([armor_name, armor_mat]) => {

    recipeEvent.remove({id: `minecraft:${armor_name}_helmet`});
    recipeEvent.shaped(
      Item.of(`minecraft:${armor_name}_helmet`, 1),
      [
        'ABA',
        'A A'
      ],
      {
        A: `minecraft:${armor_mat}`,
        B: 'minecraft:leather'
      }
    ).group(`${armor_mat}_armor`).id(`minecraft:${armor_name}_helmet`);

    recipeEvent.remove({id: `minecraft:${armor_name}_chestplate`});
    recipeEvent.shaped(
      Item.of(`minecraft:${armor_name}_chestplate`, 1),
      [
        'A A',
        'ABA',
        'ABA'
      ],
      {
        A: `minecraft:${armor_mat}`,
        B: 'minecraft:leather'
      }
    ).group(`${armor_mat}_armor`).id(`minecraft:${armor_name}_chestplate`);

    recipeEvent.remove({id: `minecraft:${armor_name}_leggings`});
    recipeEvent.shaped(
      Item.of(`minecraft:${armor_name}_leggings`, 1),
      [
        'BBB',
        'A A',
        'A A'
      ],
      {
        A: `minecraft:${armor_mat}`,
        B: 'minecraft:leather'
      }
    ).group(`${armor_mat}_armor`).id(`minecraft:${armor_name}_leggings`);

    recipeEvent.remove({id: `minecraft:${armor_name}_boots`});
    recipeEvent.shaped(
      Item.of(`minecraft:${armor_name}_boots`, 1),
      [
        '   ',
        'A A',
        'B B'
      ],
      {
        A: `minecraft:${armor_mat}`,
        B: 'minecraft:leather'
      }
    ).group(`${armor_mat}_armor`).id(`minecraft:${armor_name}_boots`);

  })

}

// Group vanilla Equipment (reduce recipe spam)
// Weapons
function groupWeapons(recipeEvent) {
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes', '#minecraft:spears'],
      input: '#minecraft:planks'
    },
    function (recipe) {
      recipe.group('rabidbalance:wooden_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes', '#minecraft:spears'],
      input: '#minecraft:stone_tool_materials'
    },
    function (recipe) {
      recipe.group('rabidbalance:stone_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes', '#minecraft:spears'],
      input: '#c:ingots/copper'
    },
    function (recipe) {
      recipe.group('rabidbalance:copper_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes', '#minecraft:spears'],
      input: '#c:ingots/iron'
    },
    function (recipe) {
      recipe.group('rabidbalance:iron_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes', '#minecraft:spears'],
      input: '#c:ingots/gold'
    },
    function (recipe) {
      recipe.group('rabidbalance:gold_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes', '#minecraft:spears'],
      input: 'minecraft:diamond'
    },
    function (recipe) {
      recipe.group('rabidbalance:diamond_weapons')
    }
  )
  // Netherite isn't in the recipe book, and isn't needed here
}

// Tools
function groupTools(recipeEvent) {
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#minecraft:planks'
    },
    function (recipe) {
      recipe.group('rabidbalance:wooden_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#minecraft:stone_tool_materials'
    },
    function (recipe) {
      recipe.group('rabidbalance:stone_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#c:ingots/copper'
    },
    function (recipe) {
      recipe.group('rabidbalance:copper_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#c:ingots/iron'
    },
    function (recipe) {
      recipe.group('rabidbalance:iron_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#c:ingots/gold'
    },
    function (recipe) {
      recipe.group('rabidbalance:gold_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: 'minecraft:diamond'
    },
    function (recipe) {
      recipe.group('rabidbalance:diamond_tools')
    }
  )
  // Netherite isn't in the recipe book, and isn't needed here
}

//Armors are handled above where recipe changes have been made

// Stronger healing and harming potions (brewing recipes)
MoreJS.registerPotionBrewing(function (event) {

  // Remove the original potions
  event.removePotionBrewing({ output: 'minecraft:healing' })
  event.removePotionBrewing({ output: 'minecraft:strong_healing' })
  event.removePotionBrewing({ output: 'minecraft:harming' })
  event.removePotionBrewing({ output: 'minecraft:strong_harming' })

  // Awkward + glistering melon -> Healing II.
  event.addPotionBrewing(
    'minecraft:glistering_melon_slice',
    'minecraft:awkward',
    'minecraft:strong_healing'
  )

  // Healing II + glowstone -> Healing III.
  event.addPotionBrewing(
    'minecraft:glowstone_dust',
    'minecraft:strong_healing',
    'kubejs:super_healing'
  )

  // Healing II or ordinary Poison -> Harming II.
  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'minecraft:strong_healing',
    'minecraft:strong_harming'
  )

  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'minecraft:poison',
    'minecraft:strong_harming'
  )

  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'minecraft:long_poison',
    'minecraft:strong_harming'
  )

  // Healing III or Poison II -> Harming III.
  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'kubejs:super_healing',
    'kubejs:super_harming'
  )

  event.addPotionBrewing(
    'minecraft:fermented_spider_eye',
    'minecraft:strong_poison',
    'kubejs:super_harming'
  )

  // Harming II + glowstone -> Harming III.
  event.addPotionBrewing(
    'minecraft:glowstone_dust',
    'minecraft:strong_harming',
    'kubejs:super_harming'
  )
})


// Register recipe event callbacks
ServerEvents.recipes(easierCrossbow);
ServerEvents.recipes(boatRecipes);

// ServerEvents.recipes(railRecipe);
// ServerEvents.recipes(poweredRailRecipe);
// ServerEvents.recipes(detectorRailRecipe);
// ServerEvents.recipes(activatorRailRecipe);

ServerEvents.recipes(leatherHelmetRecipe);
ServerEvents.recipes(leatherChestplateRecipe);
ServerEvents.recipes(leatherLeggingsRecipe);
ServerEvents.recipes(leatherBootsRecipe);
ServerEvents.recipes(recycledLeatherRecipes);
ServerEvents.recipes(heavyArmorRecipes);

ServerEvents.recipes(groupWeapons);
ServerEvents.recipes(groupTools);

// // Register tag event callbacks
// ServerEvents.tags("item", addLeatherJoineryTag);
