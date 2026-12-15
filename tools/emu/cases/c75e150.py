"""0x75E150 CGameSprite::EquipRanged() -> SHORT -- the ranged-weapon pick
(exe end 0x75e32b, ret 0; ours 0x5bc730, listing /tmp/task-89-t3b5/o75E150.txt,
exe listing /tmp/task-89-t3b5/x75E150.txt; evidence docs/evidence/75E150.md).

Shape, verified instruction-by-instruction against both listings: gate on
m_equipment.m_items[42] (exe [esi+0x4b80] / ours [esi+0x3ef8]) non-NULL ->
return ds:0x8485CA 0xFFFE (ours ds:0xc4a2ac, dumped = fe ff) with ZERO stub
calls; the g_pBaldurChitin 0x8CF6DC -> +0x1c54 game inline chain (ours
map-resolved g_pBaldurChitin -> PDB-read CInfGame member, real accessor
calls stubbed inline_ok) into
CInfGame::GetCharacterPortraitNum(m_id); ax == 0xffff -> the scan, else the
selected path: exe Demands items[m_selectedWeapon] UNCONDITIONALLY
(0x75e19a, before any NULL test), GetAbility(m_selectedWeaponAbility),
NULL -> Release + scan, type byte == 2 -> keep + 0xffff, else Release +
scan.  Scan = quiver loop (base ds:0x85bd84 = 11, ours ds:0xc5756f dumped
= 0b, items 11..14) then weapon loop (base ds:0x85bd86 = 43, ours
ds:0xc57571 dumped = 2b, items 43..50): per non-NULL item Demand ->
GetAbility(0) -> NULL/type!=2 -> Release; type == 2 ->
CheckLauncherType(ability, NULL) -> hit: quiver GetLauncher(ability,
&launcherSlot) then hit -> sub_726810((launcherSlot - 43) / 2, signed
truncating: 13 -> -15, -2 -> -22) -> Release -> 0xffff, miss -> Release ->
0xffff RETURN (no further scanning, no EDM -- 0x75e2ec falls into the
0x75e2f3 return); weapon loop has NO GetLauncher: hit ->
sub_726810((base + i) - 43) / 2 = i) -> Release -> 0xffff.  Exhausted ->
CGameSprite::EquipMostDamagingMelee (0x75dfd0, return discarded) -> 0xffff
(ours ds:0xc4a2a0, dumped = ff ff).  Ours is the faithful port at the
drifted layout (m_equipment exe +0x4ad8 / ours +0x3e50, m_id exe +0x5c /
ours +0x64); both sides' loop bases/return constants verified byte-equal
in the built exe.

The SHORT& launcherSlot out-param: exe `lea edx,[esp+0x12]` at 0x75e2c6
resolves to E-2 -- the upper WORD of the DEAD saved-ECX dword at E-4
(prologue pushed ecx first; with ESP = E-20 at 0x75e2c6 and again at the
read-back 0x75e2d7, both resolve to E-2) -- while ours reads
[ebp-0x4] = E-8.  Pointer-vs-pointer placement is compiled-representation
divergence: GetLauncher's pointer arg is MASKED, and the slot VALUE is
delivered by the stub itself -- a dword write THROUGH the SHORT& (slot &
0xffff).  On the exe that dword lands at E-2..E+1: its zero upper word
overwrites exactly RET_MAGIC's zero low word at [E], so the final ret at
0x75e2fe pops 0x60000000 intact (the saved-ECX dword is dead); on ours it
lands at E-8, inside an equally dead saved-register slot.  A build()-time
pre-seed of both positions was measured NOT to work on the exe -- the
entry `push ecx` (0x75e150) stores this over E-4..E-1 and the exe then
read this>>16 = 0x1200, yielding the bogus (0x1200-43)/2 = 2282 = 0x8ea
arg recorded in the first runs; the stub write is the faithful delivery
(harness-probed at 0x75e2d7: esp = E-20, the lea target = 0x100feffa =
E-2) and sub_726810's full-width signed arg compare proves the transfer.
Stack-region writes are dropped from the compare non-strict
(machine.py keep()), so the stub's own write and ours' quiver-loop
pAbility store at [ebp-0x8] (0x5bc7e0, exe holds the GA result in EBX)
never pollute the state.

KNOWN-DIVERGENCE (selected-ranged-keep / selected-melee-scan, kept in the
SETS on purpose): the exe calls GetAbility TWICE on the selected non-NULL
path (0x75e1bc tests the result, then RELOADS items[sel] at 0x75e1d7 and
calls 0x4e9610 again for the type byte -- VC6 with no CSE across the
reload); ours calls it ONCE and keeps the pointer in the pAbility local
(src/CGameSprite.cpp:31928).  The stub-call COUNT therefore mismatches on
those two sets -> permanent DIFF.  CGameSprite is Bart's lane: recorded,
NOT copied (a second GetAbility call in ours would be a harness-invented
semantic no-op), NOT masked (masking the call list would hide the count
difference, which the brief forbids).

KNOWN-DIVERGENCE (undrivable NULL selected weapon): exe Demands
items[m_selectedWeapon] before any NULL test (0x75e19a) and Releases the
NULL pointer on the miss paths (0x75e208 reloads items[sel] into ecx);
ours NULL-guards BEFORE the Demand (0x5bc771) so a NULL selected weapon
yields Demand+Release on the exe and nothing on ours.  Excluded by seeding
m_selectedWeapon non-NULL in every set; the release arms themselves are
exercised with a non-NULL item by selected-noab-scan and
selected-melee-scan.

MEASURED (oracle emu, 2026-12-03): 10 EQUAL + the two documented DIFFs
above; see docs/evidence/75E150.md.
"""

import struct
from pathlib import Path

CHITIN = {'orig': (0x8CF6DC, 0x1C54)}

CASE = {
    'name': 'CGameSprite::EquipRanged',
    'short': 'EquipRanged',
    'exe': 0x75E150,
    'ours': 'CGameSprite::EquipRanged',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x4C00,
    'members': ('m_equipment', 'm_id'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [],
    'extra': {
        'demand_orig': 0x4E82B0,
        'demand_ours': ('map', '?Demand@CItem@@QAEHXZ'),
        'release_orig': 0x4E82F0,
        'release_ours': ('map', '?Release@CItem@@QAEHXZ'),
        'ga_orig': 0x4E9610,
        'ga_ours': ('map', '?GetAbility@CItem@@QAEPAUItem_ability_st@@H@Z'),
        'gcpn_orig': 0x5AF4E0,
        'gcpn_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'clt_orig': 0x718980,
        'clt_ours': ('map',
                     '?CheckLauncherType@CGameSprite@@'
                     'QAEHPBUItem_ability_st@@PAVCItem@@@Z'),
        'gl_orig': 0x718650,
        'gl_ours': ('map',
                    '?GetLauncher@CGameSprite@@'
                    'QAEPAVCItem@@PBUItem_ability_st@@AAF@Z'),
        'equip_orig': 0x726810,
        'equip_ours': ('map', '?sub_726810@CGameSprite@@QAEXE@Z'),
        'edm_orig': 0x75DFD0,
        'edm_ours': ('map', '?EquipMostDamagingMelee@CGameSprite@@QAEFXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u16',
}


def _base(v):
    return v[0] if isinstance(v, tuple) else v


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x4C00)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    ab_ranged = blk_alloc(4)      # type byte 2 (BYTE [eax] == 2)
    ab_melee = blk_alloc(4)       # type byte 1
    launcher = blk_alloc(4)       # GetLauncher's returned CItem*
    slots = [42, 30] + list(range(11, 15)) + list(range(43, 51))
    items = {s: blk_alloc(4) for s in slots}
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x4C00, [])

    eq = _base(ctx['off'][side]['m_equipment'])
    mid = _base(ctx['off'][side]['m_id'])

    # equipment array: gate slot 42 only when the set asks, the selected
    # slot ALWAYS non-NULL (NULL-selected divergence excluded, docstring)
    placed = {30: items[30]}
    if inp.get('gate'):
        placed[42] = items[42]
    for s, kind in inp.get('slots', {}).items():
        placed[s] = items[s]
    for s in range(51):
        m.set_this(eq + 4 * s, struct.pack('<I', placed.get(s, 0)))
    m.set_this(eq + 0xCC, struct.pack('<BB', inp.get('sel', 30), 0))
    m.set_this(eq + 0xCE, struct.pack('<H', inp.get('selab', 0)))
    m.set_this(mid, struct.pack('<I', 0x65))
    m.uc.mem_write(ab_ranged, bytes([2, 0, 0, 0]))
    m.uc.mem_write(ab_melee, bytes([1, 0, 0, 0]))

    # chitin -> game chain (exe inlines the load, ours goes through the
    # real accessors -- the inline_ok stub hands back the same fixture).
    # ours: g_pBaldurChitin from the build map, the CInfGame member offset
    # from the live PDB -- both relink-sensitive, never literals.
    if side == 'orig':
        gchitin, game_off = CHITIN['orig']
    else:
        import layout
        gchitin = addrs['gchitin_ours']
        game_off = layout.our_offsets(
            Path(pe.path).with_suffix('.pdb'),
            'CBaldurChitin')['m_pObjectGame'][0]
    m.uc.mem_write(gchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_off, struct.pack('<I', game))

    # GetAbility rets in exact call order: the selected path twice on the
    # exe (documented divergence), once on ours; then the loops 11..14,
    # 43..50 skipping NULL items
    ga = []
    if not inp.get('scan'):
        selga = inp.get('selga')
        if selga in ('ranged', 'melee'):
            ab = ab_ranged if selga == 'ranged' else ab_melee
            ga += [ab, ab] if side == 'orig' else [ab]
        else:
            ga.append(0)
    for s in list(range(11, 15)) + list(range(43, 51)):
        kind = inp.get('slots', {}).get(s)
        if kind == 'ranged':
            ga.append(ab_ranged)
        elif kind == 'melee':
            ga.append(ab_melee)
        elif kind == 'noab':
            ga.append(0)

    m.add_stub({'name': 'CItem::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::GetAbility', 'kind': 'code',
                'addr': addrs['ga_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                **({'rets': ga} if ga else {})})
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['gcpn_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': 0xFFFF if inp.get('scan') else 0}})
    m.add_stub({'name': 'CGameSprite::CheckLauncherType', 'kind': 'code',
                'addr': addrs['clt_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                **({'rets': list(inp['clt'])} if inp.get('clt') else {})})
    m.add_stub({'name': 'CGameSprite::GetLauncher', 'kind': 'code',
                'addr': addrs['gl_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # SHORT& placement drift E-2 / E-8 -- masked; the slot
                # VALUE is delivered by this stub's dword write THROUGH
                # the pointer (docstring) and proven via sub_726810's
                # full-width signed arg
                'arg_masks': [None, None, 0],
                'default': {'ret': 0},
                'rets': [launcher if inp.get('glhit') else 0],
                **({'rets_writes': [[(1, [inp['lslot'] & 0xFFFF])]]}
                   if 'lslot' in inp else {})})
    m.add_stub({'name': 'CGameSprite::sub_726810', 'kind': 'code',
                'addr': addrs['equip_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::EquipMostDamagingMelee', 'kind': 'code',
                'addr': addrs['edm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the chitin->game chain; ours calls the real
        # accessors (inline_ok: recorded, excluded from the comparison)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


SETS = {
    # gate: m_items[42] non-NULL -> 0xFFFE with ZERO stub calls
    'gate-slot42': dict(gate=1),
    # selected ranged kept (type byte 2) -> 0xffff.  KNOWN-DIVERGENCE:
    # exe GetAbility x2 vs ours x1 -> permanent DIFF (docstring).
    'selected-ranged-keep': dict(selga='ranged'),
    # selected weapon with no abilities -> Release + scan; all empty -> EDM
    'selected-noab-scan': dict(selga='noab'),
    # selected melee -> Release + scan; quiver empty; weapon 43 ranged
    # found (no GetLauncher) -> sub_726810(0).  KNOWN-DIVERGENCE GA count.
    'selected-melee-scan': dict(selga='melee', slots={43: 'ranged'},
                                clt=[1]),
    # quiver 11 ranged, launcher hit with pre-seeded slot 13 -> -15
    'quiver-launcher-hit': dict(scan=1, slots={11: 'ranged'}, clt=[1],
                                glhit=1, lslot=13),
    # launcher miss -> Release and RETURN 0xffff (no scan continuation)
    'quiver-launcher-miss': dict(scan=1, slots={11: 'ranged'}, clt=[1]),
    # all four quiver items ranged but CheckLauncherType refuses each ->
    # 4 Releases -> weapons empty -> EDM
    'quiver-clt0-all': dict(scan=1, slots={11: 'ranged', 12: 'ranged',
                                           13: 'ranged', 14: 'ranged'},
                            clt=[0, 0, 0, 0]),
    # quiver 11 no abilities (Release), 12 ranged + launcher hit slot 11
    # -> -16
    'quiver-noab-then-hit': dict(scan=1, slots={11: 'noab', 12: 'ranged'},
                                 clt=[1], glhit=1, lslot=11),
    # quiver 11/12 NULL (skipped WITHOUT Demand), 13 melee released,
    # 14 NULL; weapon 43 ranged -> sub_726810(0)
    'nulls-skip-weapon-found': dict(scan=1, slots={13: 'melee',
                                                   43: 'ranged'}, clt=[1]),
    # boundary: weapons 43..49 melee (7 Releases), 50 ranged found ->
    # sub_726810(3)
    'weapon-idx7-boundary': dict(scan=1,
                                 slots={**{s: 'melee'
                                           for s in range(43, 50)},
                                        50: 'ranged'},
                                 clt=[1]),
    # everything empty -> straight to EquipMostDamagingMelee
    'all-empty-edm': dict(scan=1),
    # negative launcher slot: (-2 - 43) / 2 truncating = -22
    'launcher-negative-slot': dict(scan=1, slots={11: 'ranged'}, clt=[1],
                                   glhit=1, lslot=-2),
}
