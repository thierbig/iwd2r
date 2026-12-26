"""0x6A1800 CGameAnimationType::SetAnimationType(USHORT, BYTE*, WORD) -- static cdecl factory.

Switch on animationID & 0xF000 allocates one derived animation object
through operator new and constructs it with (animationID, colorRangeValues,
facing & 0xF); 0x1000 splits Quadrant (sub-nibble 0x000/0x100) from Multi
(any other sub-nibble); 0x5000/0x6000 pick Character vs CharacterOld through
CharacterOld::NewSupport; 0x7000 picks Monster vs MonsterOld through
MonsterOld::NewSupport.  The chosen pointer is returned after the factory
stores WORD animationID at object+4.

Operator new and every derived constructor (and the two NewSupport
predicates) are stubbed on both sides; the derived-ctor stubs return the
allocated object and record their receiver + three arguments, so a wrong
class dispatch shows as a different call name and the recorded this/args
show the facing mask.  The allocator returns one preallocated block (same
address both sides) instead of bump-allocating: ours' derived classes are a
couple of bytes larger in the build PDB, and the hoisted WORD store + return
pointer compare directly.

Sets sweep every group 0x000-0xF000, both 0x1000 sub-arms, both
NewSupport outcomes for 0x5000/0x6000 and 0x7000, and two facing values to
pin the & 0xF mask.
"""

import struct

_CLASSES = {
    'Effect': 0x6A1F50,
    'Flying': 0x6A3950,
    'TownStatic': 0x6A48E0,
    'AmbientStatic': 0x6A5A10,
    'Ambient': 0x6A6F10,
    'Monster': 0x6A89A0,
    'MonsterOld': 0x6ADA70,
    'MonsterLarge': 0x6B0A00,
    'MonsterLarge16': 0x6B23B0,
    'MonsterMulti': 0x6B4180,
    'MonsterQuadrant': 0x6B9CD0,
    'MonsterLayered': 0x6BCCA0,
    'MonsterLayeredSpell': 0x6BF560,
    'MonsterAnkheg': 0x6C2340,
    'Character': 0x6C40B0,
    'CharacterOld': 0x6D0520,
    'MonsterIcewind': 0x6E0410,
    'MonsterIcewindNew': 0x6E8180,
}

_EXTRA = {
    'new_orig': 0x7FC95B,
    'new_ours': ('map', '??2@YAPAXI@Z'),
    'charnew_orig': 0x6D44E0,
    'charnew_ours': ('map', '?NewSupport@CGameAnimationTypeCharacterOld@@SAHG@Z'),
    'monnew_orig': 0x6AF4A0,
    'monnew_ours': ('map', '?NewSupport@CGameAnimationTypeMonsterOld@@SAHG@Z'),
}
for _cls, _addr in _CLASSES.items():
    _EXTRA['ctor_%s_orig' % _cls] = _addr
    _EXTRA['ctor_%s_ours' % _cls] = (
        'map', '??0CGameAnimationType%s@@QAE@GPAEG@Z' % _cls)

CASE = {
    'name': 'CGameAnimationType::SetAnimationType',
    'short': 'SetAnimationType',
    'exe': 0x6A1800,
    'ours': ('map', '?SetAnimationType@CGameAnimationType@@SAPAV1@GPAEG@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 16,                 # cdecl: dummy, never read
    'members': (),
    'field_mapped': False,
    'extra': _EXTRA,
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses both sides
    dummy = blk_alloc(16)
    obj = blk_alloc(0x1000)
    colors = blk_alloc(16)
    aid = blk_alloc(4)
    facing = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', dummy, 16,
                [('animationID', aid, 4, 'val'),
                 ('colorRangeValues', colors, 4, 'val'),
                 ('facing', facing, 4, 'val')])
    m.set_arg('animationID', 0, struct.pack('<I', inp['id']))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', colors))
    m.set_arg('facing', 0, struct.pack('<I', inp['facing']))

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': obj},
                'inline_ok': True})
    m.add_stub({'name': 'CGameAnimationTypeCharacterOld::NewSupport',
                'kind': 'code', 'addr': addrs['charnew_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [0xFFFF], 'default': {'ret': inp['charnew']}})
    m.add_stub({'name': 'CGameAnimationTypeMonsterOld::NewSupport',
                'kind': 'code', 'addr': addrs['monnew_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [0xFFFF], 'default': {'ret': inp['monnew']}})
    for cls in _CLASSES:
        m.add_stub({'name': 'CGameAnimationType%s::CGameAnimationType%s' % (cls, cls),
                    'kind': 'code', 'addr': addrs['ctor_%s_%s' % (cls, side)],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12, 'ret': 'ecx'})
    return m


_W = dict(charnew=0, monnew=0, facing=0x1234)
SETS = {
    'g0000-effect': dict(_W, id=0x0123),
    'g1000-quadrant-0': dict(_W, id=0x1000),
    'g1000-quadrant-1': dict(_W, id=0x1100),
    'g1000-multi-2': dict(_W, id=0x1200),
    'g1000-multi-f0': dict(_W, id=0x10F0),
    'g2000-layeredspell': dict(_W, id=0x2301),
    'g3000-ankheg': dict(_W, id=0x3000),
    'g4000-townstatic': dict(_W, id=0x4007),
    'g5000-char-old': dict(_W, id=0x5000, charnew=0),
    'g5000-char-new': dict(_W, id=0x5000, charnew=1),
    'g6000-char-old': dict(_W, id=0x6002, charnew=0),
    'g6000-char-new': dict(_W, id=0x6002, charnew=1),
    'g7000-mon-old': dict(_W, id=0x7100, monnew=0),
    'g7000-mon-new': dict(_W, id=0x7100, monnew=1),
    'g8000-layered': dict(_W, id=0x8123),
    'g9000-large': dict(_W, id=0x9000),
    'ga000-large16': dict(_W, id=0xA000),
    'gb000-ambientstatic': dict(_W, id=0xB000),
    'gc000-ambient': dict(_W, id=0xC000),
    'gd000-flying': dict(_W, id=0xD000, facing=0xABCD),
    'ge000-icewind': dict(_W, id=0xE000),
    'gf000-icewindnew': dict(_W, id=0xF000, facing=0xFFFF),
}
