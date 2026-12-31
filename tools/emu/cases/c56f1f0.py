"""0x56F1F0 CProjectileArea::~CProjectileArea(this) -- the area projectile
complete destructor (evidence docs/evidence/56F1F0.md).

Exe 0x56F1F0 (thiscall, ret): stamps vtable 0x84F1C4; destroys
m_excludedTargets std::set (+0x64E) via 0x5370C0; CSound dtors on
m_loopingSound (+0x5EA) then m_explosionSound (+0x586); releases the six
explosion TStrings in reverse order: explosion3 m_sound +0x550 /
m_animation +0x540, explosion2 +0x51E / +0x50E, explosion1 +0x4F2 /
+0x4E2 (three via shared clear 0x448D50, three inline refcount release);
m_targetHits std::map teardown (+0x4C4: 0x5F9AA0/0x570B80 erase helpers,
operator_delete head, UnknownLock 0x7F9A11/0x7F9AAD around the
exe-static sentinel refcount at 0x8E3E34/0x8E3E38); CVidCell dtors on
m_animation2 (+0x3E6) then m_animation1 (+0x308); CString_Destruct on
m_targetType's CAIObjectType name (+0x2BE); base
CProjectileSingleTarget::~CProjectileSingleTarget (0x5783E0).

Ours (src/CProjectile.cpp:3781, empty braces) lets the compiler emit the
member destruction at the live offsets -- post-task-107 ours'
CProjectileArea is laid out exactly like the exe (set 0x64E, CSounds
0x5EA/0x586, six TString releases 0x550/0x540/0x51E/0x50E/0x4F2/0x4E2,
map 0x4C4 inline tree teardown, CVidCells 0x3E6/0x308, CAIObjectType
name 0x2BE, base dtor). Empty set/map
sentinels are planted at each side's own tree head so the real teardown
walks skip and free the sentinel; allocator frees are inline_ok. Exe
set teardown and map erase helpers are inline_ok no-ops (the exe map
delete/refcount path runs its real image-global dec with 0x8E3E34
pre-planted 2 so the delete is skipped). Member-dtor stubs compare with
arg_masks [0]; the base dtor stub compares
the this pointer. The six explosion TStrings use the string lane with
each side's m_pData offsets -- EQUAL on both sides post-task-107
(0x544/0x554/0x512/0x522/0x4E6/0x4F6; ours_shape 'tstring' since
a18e52419, guarded live against the build PDB in build()).
vptr_norm; field_mapped through CProjectileArea.
returns 'void'.

Second read (2026-12-30), listing 0x56F1F0-0x56F3EA against
src/CProjectile.cpp:3969 (empty braces: the compiler's member teardown) and
our listing: same, call for call in one order -- vtable, set +0x64E,
CSound +0x5EA then +0x586, Tidy(TRUE) on +0x550/+0x540/+0x51E/+0x50E/
+0x4F2/+0x4E2 (three inline copies, each: NULL -> skip 0x56F266; byte at
chars-1 == 0 or 0xFF -> operator delete 0x56F27C; else dec 0x56F275; then
the three zero stores), map +0x4C4, CVidCell +0x3E6 then +0x308, CString
+0x2BE, base.  The one set had every member empty, so the six releases
never passed their NULL guard.  Five new sets with live blocks: shared (rc 1,
rc 0xFE, rc 2, rc 0x7F: one decrement each), owned (rc 0) and not
refcounted (rc 0xFF: both operator-delete chars-1, the same two heap
pointers on both sides, read from the call records -- the delete stubs are
inline_ok, so the call lane does not compare them), and all three arms in
one object.  The member-dtor stubs compare their receivers now (arg_masks
dropped: ours' offsets are the exe's since task 107).  HARNESS, add-only:
a CASE['strings'] entry may carry 'keep_refcount': True -- the byte ahead
of the chars stays in the compared write lists (the default reach started
one byte earlier and dropped every decrement with the representation).
  Not tested: the last-map-in-process arm 0x56F379-0x56F398 (VC6's static
nil node: image refcount 0x8E3E34 hits 0, the saved node is deleted; our
STL has no such node -- set7 runs it on the exe side only); a set or map
that holds nodes (exe VC6 containers against our MSVC ones: layout, the
exe's set teardown and map erase helpers are stubs); the bodies of the
CSound, CVidCell, CString and base destructors (own cases).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileArea::~CProjectileArea',
    'short': 'CProjectileArea::dtor',
    'exe': 0x56F1F0,
    'ours': ('map', '??1CProjectileArea@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [
        # ours == exe post-task-107: every entry names the TString m_pData
        # slot at the same this-offset on both sides (guard in build())
        {'orig': 0x544, 'ours': 0x544, 'ours_shape': 'tstring', 'keep_refcount': True},
        {'orig': 0x554, 'ours': 0x554, 'ours_shape': 'tstring', 'keep_refcount': True},
        {'orig': 0x512, 'ours': 0x512, 'ours_shape': 'tstring', 'keep_refcount': True},
        {'orig': 0x522, 'ours': 0x522, 'ours_shape': 'tstring', 'keep_refcount': True},
        {'orig': 0x4E6, 'ours': 0x4E6, 'ours_shape': 'tstring', 'keep_refcount': True},
        {'orig': 0x4F6, 'ours': 0x4F6, 'ours_shape': 'tstring', 'keep_refcount': True},
    ],
    'extra': {
        'set_orig': 0x5370C0,
        'snd_orig': 0x7A8E20,
        'snd_ours': ('map', '??1CSound@@UAE@XZ'),
        'vid_orig': 0x7AD0F0,
        'vid_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'cstr_orig': 0x7FCC1A,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
        'base_orig': 0x5783E0,
        'base_ours': ('map', '??1CProjectileSingleTarget@@UAE@XZ'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'dels_ours': ('map', '??3@YAXPAX@Z'),
        'mh1_orig': 0x5F9AA0,
        'mh2_orig': 0x570B80,
        'ulk1_orig': 0x7F9A11,
        'ulk2_orig': 0x7F9AAD,
        'dela_ours': ('map', '??_V@YAXPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    if side == 'ours':
        from pathlib import Path as _P
        _guard(_P(pe.path).with_suffix('.pdb'))
    # empty-tree sentinel nodes (MSVC: _Left/_Parent/_Right self, isnil
    # byte +0xD = 1; VC6: same self-linked sentinel at the member head)
    if side == 'ours':
        setoff = off['m_excludedTargets']
        mapoff = off['m_targetHits']
        for base in (setoff, mapoff):
            node = blk_alloc(0x20)
            m.uc.mem_write(node, struct.pack('<III', node, node, node))
            m.uc.mem_write(node + 0xC, struct.pack('<H', 0x0101))
            m.set_this(base, struct.pack('<II', node, 0))
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        # exe set teardown stubbed; map helpers stubbed with a dummy
        # return block; the real image-global dec is pre-planted to skip
        # the delete arm
        # set 'nil': the refcount before its last release, and the saved node
        m.uc.mem_write(0x8E3E34, struct.pack('<i', inp.get('nil', 2)))
        m.uc.mem_write(0x8E3E38, struct.pack('<I', inp.get('nilnode', 0)))
        dummy = blk_alloc(8)
        m.uc.mem_write(dummy, struct.pack('<I', 0))
        m.add_stub({'name': 'std::set teardown', 'kind': 'code',
                    'addr': addrs['set_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'std::map erase helper 1', 'kind': 'code',
                    'addr': addrs['mh1_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': dummy}})
        m.add_stub({'name': 'std::map erase helper 2', 'kind': 'code',
                    'addr': addrs['mh2_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'UnknownLock::Enter', 'kind': 'code',
                    'addr': addrs['ulk1_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'UnknownLock::Leave', 'kind': 'code',
                    'addr': addrs['ulk2_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['vid_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectileSingleTarget::~CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # second read (2026-12-30): the six TStrings with live blocks.  'rc' is a
    # refcount byte for all six, or a list (None = the member stays empty).
    rcs = inp.get('rc')
    if rcs is not None:
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dela_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        init = bytearray(m.this_init)
        for i, entry in enumerate(CASE['strings']):
            rc = rcs[i % len(rcs)] if isinstance(rcs, list) else rcs
            if rc is None:
                continue
            off = entry[side]
            text = b'explosion-sound-%d' % i
            ptr = m.preseed_heap(0x40, text, rc)
            m.set_this(off, struct.pack('<III', ptr, len(text), 0x3F))
            init[off:off + 12] = bytes(m.uc.mem_read(m.this_addr + off, 12))
        # the planted cells are part of the compared initial state
        m.this_init = bytes(init)
        from machine import HEAP_LO, HEAP_SZ
        m.heap_init = bytes(m.uc.mem_read(HEAP_LO, HEAP_SZ))
    return m


SETS = {
    'set1-empty-members': dict(),
    # second read (2026-12-30): one shared reference each -- Tidy(TRUE) only
    # decrements the byte ahead of the chars (0x56F275, 0x56F2BF, 0x56F309
    # and the three copies for m_animation)
    'set2-shared-rc1': dict(rc=1),
    # owned block (byte 0): operator delete of chars-1
    'set3-owned-rc0': dict(rc=0),
    # not refcounted (byte 0xFF): operator delete of chars-1 as well
    'set4-locked-rcff': dict(rc=0xFF),
    # 0xFE is a plain count: 0xFD after the release
    'set5-shared-rcfe': dict(rc=0xFE),
    # every arm in one object, member by member (explosion3 sound/animation,
    # explosion2 sound/animation, explosion1 sound/animation)
    'set6-mixed': dict(rc=[None, 0, 1, 0xFF, 0x7F, 2]),
    # exe STL only: the image-wide nil node refcount (0x8E3E34) reaches 0 at
    # 0x56F371 and 0x56F392 deletes the saved node -- no counterpart in ours
    'set7-last-map-nil-node': dict(rc=1, nil=1, nilnode=0x11002000),
}

# exe m_pData offsets -> the (member, submember) path, for the live guard
_EXE_STRING_PATHS = {
    0x544: ('m_explosion3', 'm_animation'),
    0x554: ('m_explosion3', 'm_sound'),
    0x512: ('m_explosion2', 'm_animation'),
    0x522: ('m_explosion2', 'm_sound'),
    0x4E6: ('m_explosion1', 'm_animation'),
    0x4F6: ('m_explosion1', 'm_sound'),
}


def _guard(pdb):
    import layout
    for entry in CASE['strings']:
        base = layout.nested_offset(pdb, CASE['this_class'],
                                    _EXE_STRING_PATHS[entry['orig']])
        # the entry names m_pData = member base + 4, on BOTH sides now
        assert base + 4 == entry['orig'] == entry['ours'], (entry, base)
