"""0x754D70 CGameSprite::DropItem, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module. The plain default run's block
counter still tops out at 24/27: the ammo-slot arm 754e7e (GetAbility call),
754e87 (cmp BYTE [eax],4) and 754e8c (SelectWeaponAbility push sequence) run
mid-TB behind not-taken jccs, which UC_HOOK_BLOCK cannot count; the search
gate (--seeds 60 --rounds 400) counts 27/27. The 'ammo-ability' set proves
them executed either way: its run shows GetAbility + SelectWeaponAbility
(SLOT_FIST) records on BOTH sides (exe once, ours twice per the documented
DEVIATION, absorbed by the inline_ok stub below).

GetAbility is pure (same item + same index -> the same ITEM_ABILITY*, like
c75e150 EquipRanged): without it ours' two calls drew two INDEPENDENT random
plants and the arm could flip on one side only (seed 909: ours read
#1.0x0 == 4, exe read #0.0x0 != 4). Pure keys both sides' reads to ONE
plant, so the arm is driven by one shared byte.
"""
import world

CASE = world.case(0x754D70, 361, 'CGameSprite', 'CGameSprite::DropItem', ours=('map', '?DropItem@CGameSprite@@QAEFF@Z'), pure=('CItem::GetAbility',), clean=True)

SETS = {
    'draw-0': {'seed': 34},
    'draw-1': {'seed': 83},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 9},
    'draw-7': {'seed': 33},
    # the ammo-slot switch weapon arm 754e7e..754e9a: keep seed 34's pile and
    # deny, pin only the selected weapon into the ammo range (11..13) so
    # nSlot != m_selectedWeapon drives the second arm; its ability check needs
    # the pure GetAbility(0) plant's first byte (ITEM_ABILITY.type) to be 4.
    # ITEM_ABILITY is a plain typedef struct (not in world.headers()), so the
    # plant is drawn as raw dword cells keyed by offset, not by member name.
    # One pin serves both sides (exe's one call and ours' two read the same
    # plant); seed 34 draws nSlot=0, hence m_items[0] as the receiver.
    'ammo-ability': {'seed': 34, 'set': {'this.m_equipment.m_selectedWeapon': 12,
                                         'this.m_equipment.m_items[0].GetAbility(0x0).0x0': 4}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    # our DEVIATION NULL guard calls GetAbility(0) twice where the exe calls
    # it once (see the CGameSprite::DropItem docstring); mark the stub
    # inline_ok on BOTH sides so the compared call stream ignores the count
    # asymmetry -- the byte read off the returned plant stays compared.
    for spec in m.stubs.values():
        if spec.get('name') == 'CItem::GetAbility':
            spec['inline_ok'] = True
    return m
