"""0x584BC0 IcewindMisc::IsLarge(CGameSprite*) -> BOOLEAN [static].

exe (0x584BC0..0x584CAE, cdecl, sprite in [esp+4]): pure nested field read
+ compare chain, no calls:
  mov eax,[esp+4]; mov ecx,[eax+0x50F0] m_animation.m_animation; xor eax,eax;
  mov ax,word [ecx+4] m_animationID; then a binary cmp/sub chain over 23
  TRUE constants (0x584BD0..0x584CA6):
    direct:    0xE759 0xE138 0xE050 0xA000 0xE048 0xE238 0xEC0B 0xEB39
               0xE7F9 0xE899 0xED19 0xEC1D 0xED09 0xF308 0xF41B
    sub-chain: 0xE108 +0x10 0xE118 | 0xE218 +0x10 0xE228 |
               0xE51D +0xB  0xE528 | 0xEB52 +0x38 0xEB8A
  hit -> mov al,1 (0x584CAB); miss -> xor al,al (5 exits).
Ours' switch carries the same 23 case labels (IcewindMisc.cpp 195,
incl. literal-named ANIM_EB52/ANIM_EC1D); cmp/sub structure + jg tree is
compiler traffic vs ours' jump-table switch.

Fixture: fake sprite blob as the Machine this-anchor (read-only, write
list stays empty), fake CGameAnimationType with m_animationID planted at
m_animation.m_animation; ours-side offsets live from layout.nested_offset
(exe side frozen listing literals 0x50F0/+4, same read as sud_585070).
No vtable: neither side virtual-calls anything here.

Return contract is u8 (BOOLEAN = BYTE in AL): exe `mov al,1`/`xor al,al`
leaves EAX upper half = animID (zero-extended), ours' tail may leave
switch-dispatch residue; every consumer reads only the byte (call sites
IcewindCGameEffects.cpp 3459/3464, CGameSprite.cpp 1133, CGameEffect.cpp
17280/17282 all test al / compare ==/!= TRUE/FALSE).
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsLarge',
    'short': 'c584bc0',
    'exe': 0x584BC0,
    'ours': ('map', '?IsLarge@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,        # fake sprite blob: spans m_animation
    'members': (),
    'field_mapped': False,
    'returns': 'u8',            # BOOLEAN: only AL is the contract (see above)
    'extra': {},
}

_EXE_OFFS = {'anim_ptr': 0x50F0, 'anim_id': 4}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x5100)
    anim = blk_alloc(0x100)
    cell = blk_alloc(4)

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        o_aptr = layout.nested_offset(pdb, 'CGameSprite',
                                      ('m_animation', 'm_animation'))
        o_id = layout.our_offsets(pdb, 'CGameAnimationType')['m_animationID'][0]
    else:
        o_aptr = _EXE_OFFS['anim_ptr']
        o_id = _EXE_OFFS['anim_id']

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cell, 4, 'val')])
    m.uc.mem_write(cell, pack('<I', spr))

    # fake sprite: animation pointer only (nothing else is read)
    m.uc.mem_write(spr + o_aptr, pack('<I', anim))
    # fake CGameAnimationType::m_animationID
    m.uc.mem_write(anim + o_id, pack('<H', inp['animID']))
    return m


_BASE = dict(animID=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # TRUE arms: top of chain, lowest direct, sub-chain 2nd steps
    'set1-wyvern-e759':   dict(animID=0xE759),
    'set2-a000':          dict(animID=0xA000),
    'set3-e118-sub':      dict(animID=0xE118),
    'set4-e528-sub':      dict(animID=0xE528),
    # literal-named cases from ours' switch
    'set5-eb52':          dict(animID=0xEB52),
    'set6-ec1d':          dict(animID=0xEC1D),
    # last chain arm and its +1 neighbor (boundary miss)
    'set7-f41b-last':     dict(animID=0xF41B),
    'set8-f41c-miss':     dict(animID=0xF41C),
    # sub-chain +1 miss pins exactness of the subtractive steps
    'set9-e119-miss':     dict(animID=0xE119),
    # zero: walks the whole jg tree to the xor al,al exit
    'set10-zero-miss':    dict(animID=0),
}.items()}
