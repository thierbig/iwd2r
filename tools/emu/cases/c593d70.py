"""0x593D70 CAIAction::CAIAction(this, SHORT actionID, const CPoint& dest,
LONG specificID, LONG specificID2) -- the action-construction ctor.

Evidence docs/evidence/593D70.md + exe disasm (0x593D70): SEH frame; the
three CAIObjectType members on `this` (+2/+0x3E/+0x7A) are constructed
through CAIObjectType::CAIObjectType (0x40AE80, 10 defaulted args), the two
CString members (+0xC2/+0xC6) are seeded with the exe empty-string nil
pointer [0x8C1758]; then the unused stack-local default CAIAction the
original spells is constructed (three more CAIObjectType calls on the
frame, two CString assigns to the empty literal + destructors), then the
argument stores: WORD +0 actionID, +0xB6 specificID, +0xBA specificID2,
+0xBE specificID3=0, +0xD2 internalFlags=0, +0xCA/+0xCE dest = *dest,
and return this with ret 0x10.

Ours (src/CAIAction.cpp:145): same object shape and member offsets (the
0xD6 pack), the member/stack CAIObjectType constructions and the local
CAIAction are compiler-generated calls; the final stores match word for
word. Construction/temporary traffic is stubbed inline_ok on both sides
(CAIObjectType ctor, CString ctor/assign/dtor) -- the compared surface is
the final `this` state (field-mapped through CAIAction) and the compared
argument stores. The two 4-byte MFC CString pointer stores (+0xC2/+0xC6)
carry each image's own empty-string singleton, so the string lane names
their narrow 4-byte spans and compares the content (empty == empty).
returns 'ptr' (eax = this).
"""

import struct

CASE = {
    'name': 'CAIAction::CAIAction',
    'short': 'CAIAction ctor',
    'exe': 0x593D70,
    'ours': ('map', '??0CAIAction@@QAE@FABVCPoint@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': ('m_actionID', 'm_specificID', 'm_specificID2',
                'm_specificID3', 'm_string1', 'm_string2', 'm_dest',
                'm_internalFlags'),
    'field_mapped': True,
    'strings': [
        {'orig': 0xC2, 'ours': 0xC2,
         'orig_span': (0xC2, 0xC6), 'ours_span': (0xC2, 0xC6)},
        {'orig': 0xC6, 'ours': 0xC6,
         'orig_span': (0xC6, 0xCA), 'ours_span': (0xC6, 0xCA)},
    ],
    'extra': {
        'ot_orig': 0x40AE80,
        'ot_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'opass_orig': 0x7FCD57,
        'opass_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'cctor_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    dest = blk_alloc(8)
    act = blk_alloc(4)
    sid = blk_alloc(4)
    sid2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('actionID', act, 4, 'val'), ('dest', dest, 8, 'ref'),
                 ('specificID', sid, 4, 'val'),
                 ('specificID2', sid2, 4, 'val')])
    m.set_arg('actionID', 0, struct.pack('<H', inp['action'] & 0xFFFF))
    m.set_arg('specificID', 0, struct.pack('<i', inp['spec']))
    m.set_arg('specificID2', 0, struct.pack('<i', inp['spec2']))
    m.uc.mem_write(dest, struct.pack('<ii', inp['dx'], inp['dy']))
    # sentinel so every store the ctor makes is visible
    m.uc.mem_write(this, b'\xA5' * CASE['this_size'])

    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['ot_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'arg_masks': [0] * 12,
                'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    if 'cctor_' + side in addrs:
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cctor_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-walk': dict(action=0x1018, dx=100, dy=-200, spec=7, spec2=9),
    'set2-edges': dict(action=0xFFFF, dx=-1, dy=0x7FFFFFFF,
                       spec=-1, spec2=-2147483648),
}
