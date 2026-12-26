"""0x44CB10 CGameObject::~CGameObject, emulated against our port of
the same dtor (src/CGameObject.cpp, built ??1CGameObject@@UAE@XZ
0x595640).

Shape (exe 0x44CB10..0x44CB5F, listing this case's recon; ours
0x595640): SEH-frame base dtor.  Stores the CGameObject vptr over
[this], calls RemoveFromArea on [this] (exe direct 0x4c7f60 at
0x44cb3b; ours ILT 0x41f1ae -> 0x596050), then tears down the
CAIObjectType member at this+0x20 (exe `lea ecx,[esi+0x20]` 0x44cb40
/ ours 0x5956xx), plain `ret`.

Waivers, all listing-verified:
1.  vptr store: the exe writes ??_7CGameObject@@6B@ 0x8486b0
    (0x44cb2d); ours writes its own 0xc586cc.  Both are image-range
    addresses, so `vptr_norm` folds every image-range value to 0 in
    the compare and the two vptr writes collapse (c67cb50 pattern).
2.  Member teardown seam: the exe's CAIObjectType member is torn down
    by CString_Destruct 0x7fcc1a DIRECTLY on the member (0x44cb43 --
    the exe has no out-of-line CAIObjectType dtor here; the member's
    only subobject is the VC6 CString); ours calls the real
    ??1CAIObjectType@@QAE@XZ (ILT 0x40fa29 -> 0x4727c0) which itself
    chains the CString dtor (0x420266 -> 0x901840).  The case stubs
    ONE name-matched COMPARED 'CAIObjectType::~CAIObjectType' at each
    side's real seam -- exe 0x7fcc1a / ours 0x4727c0 -- so the
    compared claim is the member ADDRESS (exe frozen literal +0x20 /
    ours m_typeAI read live from the build PDB, listing-confirmed
    0x20); each side's inner CString chain is inside its stub.
3.  RemoveFromArea seam COMPARED (exe 0x4c7f60 / ours
    ?RemoveFromArea@CGameObject@@UAEXXZ), receiver [this]; the body
    is fully verified by case c4c7f60 (3 sets EQUAL/EQUAL(state)),
    stubbed here so this case stays about the dtor's own order:
    vptr, RemoveFromArea, member dtor -- same sequence both sides.
4.  Both sides carry an SEH frame (exe push -1/handler 0x80a6cb/state
    counter at [esp+0x10]; ours ebp frame, handler 0xbfbca0).  Frame
    and counter writes land on the STACK, outside the tracked this
    block, and the handlers never fire in any set.
5.  ours-side offsets are read live from the build PDB via layout
    (CGameObject m_typeAI); the exe-side offset is the frozen listing
    literal 0x20.

Undriven: nothing -- a base dtor has a single path on each side (no
conditional branches), and the SEH handlers are never entered.

Fixture note: the this block is prefilled per set so every dtor store
lands on a nonzero prior value ('prefill') or on zeros ('zeroed',
fresh-object teardown).  The member teardown stubs free nothing and
read nothing past the receiver, so a zeroed member is safe to run.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameObject::~CGameObject',
    'short': 'c44cb10',
    'exe': 0x44CB10,
    'ours': ('map', '??1CGameObject@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'aitordtor_orig': 0x7FCC1A,
        'aitordtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
    },
    'returns': 'void',
}

SETS = {
    # prefilled: every dtor store lands on a nonzero prior value.
    'prefill': dict(fill=0x77),
    # fresh-object teardown: zeroed block.
    'zeroed': dict(fill=0x00),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    obj = blk_alloc(size)
    fill = bytes([inp['fill']]) * size

    m = Machine(side, pe, addrs[side], 'thiscall', obj, CASE['this_size'],
                [])

    if side == 'orig':
        # exe listing (annotate 0x44CB10): CAIObjectType member @ +0x20
        o = {'typeai': 0x20}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {'typeai': layout.our_offsets(pdb, 'CGameObject')['m_typeAI'][0]}

    m.uc.mem_write(obj, fill)
    # the member subobject: the dtor-stub receiver must be this offset.
    m.uc.mem_write(obj + o['typeai'], b'\x77' * 8)

    for stub in (
        # teardown order claim 1: RemoveFromArea on [this] (body
        # verified by case c4c7f60).
        {'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
         'addr': addrs['rfa_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'default': {'ret': 0}},
        # teardown order claim 2: the CAIObjectType member at this+0x20
        # (exe literal / ours PDB), each side's real seam address.
        {'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
         'addr': addrs['aitordtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'default': {'ret': 0}},
    ):
        m.add_stub(stub)

    return m
