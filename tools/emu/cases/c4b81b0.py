"""0x4B81B0 CGameEffectCreateWeapon::ApplyEffect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 43
basic blocks of the original.
"""
import world

CASE = world.case(0x4B81B0, 962, 'CGameEffectCreateWeapon', 'CGameEffectCreateWeapon::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'arg0.m_equipment.m_items[42]': 0}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
    # the DECASTA early-return lane: no seed can spell the name (CResRef
    # draws are masked & 0x303, bytes 0..3), so the branch at 0x4B8248-0x4B83A8
    # (Fetch 14796/9380, DisplayText, m_done=TRUE, return FALSE) was dead in
    # every committed set; (m_nWeaponSet+22)*2 = slot 44 must be occupied
    'decasta-shield': {'seed': 7, 'set': {'this.m_res': b'DECASTA',
                                          'arg0.m_nWeaponSet': 0,
                                          'arg0.m_equipment.m_items[44]': 1}},
    # strcmp == 0 but the shield slot is empty: the && must send it to the
    # normal weapon-creation path (0x4B825F je 0x4B83AA)
    'decasta-empty-shield': {'seed': 7, 'set': {'this.m_res': b'DECASTA',
                                                'arg0.m_nWeaponSet': 0,
                                                'arg0.m_equipment.m_items[44]': 0}},
    # the CItem allocation fails (0x4B847E je 0x4B84AD): delete the ITEM_EFFECT
    # and return TRUE without touching the sprite
    'new-item-null': {'seed': 7, 'set': {'new#1.ret': 0}},
    # slot 42 occupied: 0x4B84DB jne calls sub_4B8730(pSprite, 42) first
    'slot42-steal': {'seed': 7, 'set': {'arg0.m_equipment.m_items[42]': '&item:CItem'}},
    # m_durationType == 1 (0x4B8508 je 0x4B852F): skip the AddEffect arm
    'durationtype-1': {'seed': 7, 'set': {'this.m_durationType': 1}},
    # m_effectAmount < 1 clamps to 1 (0x4B8463 jge)
    'effectamount-0': {'seed': 7, 'set': {'this.m_effectAmount': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
