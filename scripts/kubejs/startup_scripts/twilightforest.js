/**
 * Twilight Forest changes
 *
 *
 */


// Soups / stews can be eaten even when full and stack to 8
//  (Also see: vanilla.js)
function buffTFBowlFoods(itemModEvent) {

  const foods = [
    'twilightforest:moss_soup'
  ]

  for (const food of foods) {
    itemModEvent.modify(food, item => {
      item.maxStackSize = 8
      item.modifyFood(food => {
        food.alwaysEdible()
        food.saturation(0.6)
      })
    })
  }

}


// Conditionally register mod recipe event callbacks
if (
  Platform.isLoaded('twilightforest')
) {
  ItemEvents.modification(buffTFBowlFoods)
}
