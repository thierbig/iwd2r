"""0x61A070 CUIControlScrollBar::OnLButtonDblClk, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x61A070, 18, 'CUIControlScrollBar', 'CUIControlScrollBar::OnLButtonDblClk', slot=0x20,
                  vtables={'CUIControlButton85C3BC': 0x85C3BC, 'CUIControlButton85C434': 0x85C434})

# the other classes whose vtable holds this body in the slot
CLASSES = ('CUIControlButtonPlusMinus',
           'CUIControlButtonCharacterAbilitiesPlusMinus',
           'CUIControlScrollBarCharacterHatedRace',
           'CUIControlScrollBarCharacterFeats',
           'CUIControlButtonCharacterFeatsPlusMinus',
           'CUIControlScrollBarCharacterSkills',
           'CUIControlButtonCharacterSkillsPlusMinus',
           'CUIControlScrollbarCharacter5F9410',
           'CUIControlButtonCharGenAbilitiesPlusMinus',
           'CUIControlButtonCharGenAbilitiesReroll',
           'CUIControlButtonCharGenAbilitiesAllocate',
           'CUIControlScrollBarCharGenSkills',
           'CUIControlButtonCharGenSkillsPlusMinus',
           'CUIControlScrollBarCharGenHatedRace',
           'CUIControlScrollBarCharGenFeats',
           'CUIControlButtonCharGenFeatsPlusMinus',
           'CUIControlScrollBarInventoryGround',
           'CUIControlButtonInventoryRequesterPlusMinus',
           'CUIControlScrollBarLoadGames',
           'CUIControlScrollBarSaveGames',
           'CUIControlScrollBarSinglePlayerParties',
           'CUIControlScrollBarSpellbookKnownSpells',
           'CUIControlScrollBarStoreBuyDrinksDrink',
           'CUIControlScrollBarStoreStore',
           'CUIControlScrollBarStoreIdentify',
           'CUIControlScrollBarStoreGroup',
           'CUIControlScrollBarStoreSpell',
           'CUIControlButtonStoreRequesterPlusMinus',
           'CUIControlScrollBarWorldContainer',
           'CUIControlButtonWorldMapScroll',
           'CUIControlEditScrollBar',
           'CUIControlButton85D3E4',
           'CUIControlButton85D45C',
           'CUIControlButton85C3BC',
           'CUIControlButton85C434')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}
SETS.update({f'{cls}-{seed}': {'seed': seed, 'cls': cls} for cls in CLASSES for seed in (0, 1)})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
