"""0x718980 CGameSprite::CheckLauncherType, in a made-up world (tools/emu/world.py).

14 sets; they reach 44 of the 44 basic blocks of the original (the held
switch table at 0x718b14 is [0x7189f3, 0x718ab9, 0x718ad2, 0x718aeb], so
every launcherType 0..3 on both the null and the held path is covered).  The
ability's launcherType lives at ITEM_ABILITY+0x10 (exe `mov al,[edx+0x10]`
718996/718aa6) and ITEM_ABILITY has no field map, so the sets write it by
raw offset (`arg0.0x10`).  CItem::GetItemType is a PURE lookup stubbed on
both sides (it would need a live CItem RES cache): its answer key names the
receiver, so the sets place one item (`&item`) and pin `item.GetItemType()`.
"""
import world

CASE = world.case(0x718980, 388, 'CGameSprite', 'CGameSprite::CheckLauncherType', clean=True)

SETS = {
    # NULL launcher (arg1 == 0): switch on launcherType, case 0 TRUE, >3 (4) -> ja FALSE
    'draw-0': {'seed': 4, 'set': {'arg0.0x10': 0, 'arg1': 0}},
    'draw-1': {'seed': 18, 'set': {'arg0.0x10': 4, 'arg1': 0}},
    'draw-2': {'seed': 30, 'set': {'arg0.0x10': 2, 'arg1': 0}},
    'draw-3': {'seed': 1, 'set': {'arg0.0x10': 3, 'arg1': 0}},
    'draw-4': {'seed': 8, 'set': {'arg0.0x10': 2, 'arg1': 0}},
    'draw-5': {'seed': 9, 'set': {'arg0.0x10': 3, 'arg1': 0}},
    # NULL launcher, cases 1/2/3: quick slot m_items[2*m_nWeaponSet+43] holds a
    # placed item whose type matches (7189b8 cmp ax,0xf / 718a0d cmp ax,0x1b /
    # case 3 cmp ax,0x12) -> TRUE 7189c3 / 718a18 / case-3 TRUE
    'quick-sword-ws0': {'seed': 31, 'set': {'arg0.0x10': 1, 'arg1': 0,
                                            'this.m_nWeaponSet': 0,
                                            'this.m_equipment.m_items[43]': '&item',
                                            'item.GetItemType()': 15}},
    'quick-bow-ws0': {'seed': 32, 'set': {'arg0.0x10': 2, 'arg1': 0,
                                          'this.m_nWeaponSet': 0,
                                          'this.m_equipment.m_items[43]': '&item',
                                          'item.GetItemType()': 27}},
    'quick-axe-ws0': {'seed': 37, 'set': {'arg0.0x10': 3, 'arg1': 0,
                                          'this.m_nWeaponSet': 0,
                                          'this.m_equipment.m_items[43]': '&item',
                                          'item.GetItemType()': 18}},
    # NULL launcher, case 1: quick slot holds a mace (20 != 15) -> the 8-slot
    # loop runs (7189d5 mov ecx,[esi] .. jl 7189d5) and finds nothing
    'quick-loop': {'seed': 38, 'set': {'arg0.0x10': 1, 'arg1': 0,
                                       'this.m_nWeaponSet': 0,
                                       'this.m_equipment.m_items[43]': '&item',
                                       'item.GetItemType()': 20}},
    # held launcher: 718aa0 switch (ja 7189f3, jmp [eax*4+0x718b14]); each case
    # calls GetItemType on the launcher and compares (718abe/718ad7/718af0)
    'held-sword': {'seed': 33, 'set': {'arg0.0x10': 1, 'arg1': '&item',
                                       'item.GetItemType()': 15}},
    'held-mace': {'seed': 34, 'set': {'arg0.0x10': 1, 'arg1': '&item',
                                      'item.GetItemType()': 20}},
    'held-crossbow': {'seed': 35, 'set': {'arg0.0x10': 2, 'arg1': '&item',
                                          'item.GetItemType()': 27}},
    'held-axe': {'seed': 36, 'set': {'arg0.0x10': 3, 'arg1': '&item',
                                     'item.GetItemType()': 18}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
