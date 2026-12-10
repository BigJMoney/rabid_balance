/**
 * Recipe helper functions
 */

// Recipe shortcut
global.recipe = (event, id) =>
  event.originalRecipes.get(ResourceLocation.parse(id))
