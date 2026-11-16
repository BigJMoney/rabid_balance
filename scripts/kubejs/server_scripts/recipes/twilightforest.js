/**
 * Twilight Forest Recipes
 *
 *
 */


const TW_WOODS = [
  'mining',
  'time',
  'twilight_oak',
  'dark',
  'sorting',
  'transformation',
  'canopy',
  'mangrove',
];

// Boats are more difficult to craft
function tfBoatRecipes(recipeEvent) {

  TW_WOODS.forEach(wood => {
    recipeEvent.remove({output: `twilightforest:${wood}_boat`});
    recipeEvent.shaped(
      Item.of(`twilightforest:${wood}_boat`, 1),
      [
        'ABA',
        'AAA'
      ],
      {
        A: `twilightforest:${wood}_planks`,
        B: 'minecraft:iron_nugget'
      }
    ).group('boat').id(`twilightforest:${wood}_boat`);
  })
}

// Remove copper nugget recipes when Vanilla Backport is also enabled
function removeNuggetRecipes(recipeEvent) {
  recipeEvent.remove({ id: 'twilightforest:copper_ingot_to_nuggets' });
  recipeEvent.remove({ id: 'twilightforest:copper_nuggets_to_ingot' });

  recipeEvent.remove({ id: 'twilightforest:material/blasted_copper_nugget' });
  // Add back VB recipe version
  recipeEvent.blasting('minecraft:copper_nugget', [
    'twilightforest:copper_berry'
  ])
    .xp(1.0)
    .cookingTime(100)
    .id('twilightforest:material/blasted_copper_nugget')

  recipeEvent.remove({ id: 'twilightforest:material/smelted_copper_nugget' });
  // Add back VB recipe version
  recipeEvent.smelting('minecraft:copper_nugget', [
    'twilightforest:copper_berry'
  ])
    .xp(1.0)
    .cookingTime(200)
    .id('twilightforest:material/smelted_copper_nugget')
}


// Group Weapons (reduce recipe spam)
function groupTFWeapons(recipeEvent) {
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes'],
      input: '#c:ingots/ironwood',
      //mod: 'twilightforest',
      //type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:ironwood_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes'],
      input: '#c:ingots/steelleaf',
      //mod: 'twilightforest',
      //type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:steelleaf_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes'],
      input: '#c:ingots/knightmetal',
      //mod: 'twilightforest',
      //type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:knightmetal_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes'],
      input: '#c:ingots/fiery',
      //mod: 'twilightforest',
      //type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:fiery_weapons')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:swords', '#minecraft:axes'],
      input: '#twilightforest:repairs_giant_tools',
      //mod: 'twilightforest',
      //type: 'minecraft:crafting_shaped'
    },
    function (recipe) {
      recipe.category('equipment').group('rabidbalance:giant_weapons')
    }
  )
}

// Tools
function groupTFTools(recipeEvent) {
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#c:ingots/ironwood',
    },
    function (recipe) {
      recipe.group('rabidbalance:ironwood_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#c:ingots/steelleaf',
    },
    function (recipe) {
      recipe.group('rabidbalance:steelleaf_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#c:ingots/knightmetal',
    },
    function (recipe) {
      recipe.group('rabidbalance:knightmetal_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#c:ingots/fiery',
    },
    function (recipe) {
      recipe.group('rabidbalance:fiery_tools')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: ['#minecraft:pickaxes', '#minecraft:shovels', '#minecraft:hoes'],
      input: '#twilightforest:repairs_giant_tools',
    },
    function (recipe) {
      recipe.group('rabidbalance:giant_tools')
    }
  )
}

// Armors
function groupTFArmors(recipeEvent) {
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: '#c:ingots/ironwood',
    },
    function (recipe) {
      recipe.group('rabidbalance:ironwood_armor')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: '#c:ingots/steelleaf',
    },
    function (recipe) {
      recipe.group('rabidbalance:steelleaf_armor')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: '#c:ingots/knightmetal',
    },
    function (recipe) {
      recipe.group('rabidbalance:knightmetal_armor')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: '#c:ingots/fiery',
    },
    function (recipe) {
      recipe.group('rabidbalance:fiery_armor')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: 'twilightforest:arctic_fur',
    },
    function (recipe) {
      recipe.group('rabidbalance:fur_armor')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: 'twilightforest:alpha_yeti_fur',
    },
    function (recipe) {
      recipe.group('rabidbalance:fur_armor')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: 'twilightforest:naga_scale',
    },
    function (recipe) {
      recipe.group('rabidbalance:naga_armor')
    }
  )
  recipeEvent.forEachRecipe(
    {
      output: '#c:armors',
      input: 'twilightforest:tanned_leather',
    },
    function (recipe) {
      recipe.group('rabidbalance:travelers_armor')
    }
  )
}


// Conditionally register mod recipe event callbacks
if (Platform.isLoaded('twilightforest')) {
  ServerEvents.recipes(tfBoatRecipes);

  ServerEvents.recipes(groupTFWeapons);
  ServerEvents.recipes(groupTFTools);
  ServerEvents.recipes(groupTFArmors);
}

if (
  Platform.isLoaded('twilightforest') &&
  Platform.isLoaded('vanillabackport')
) {
  ServerEvents.recipes(removeNuggetRecipes);
}
