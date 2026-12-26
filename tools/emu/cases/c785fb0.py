"""Differential emu case: CDimm::DumpAll()  exe 0x785FB0 /
ours ?DumpAll@CDimm@@QAEHXZ.

Walks the four serviced/freed CObLists and calls
AfxIsValidAddress(pRes, sizeof(CRes), TRUE) on each non-NULL entry, then
RemoveAll()s all seven lists (Freed, ServicedHigh, ServicedMedium,
ServicedLow, RequestedHigh, RequestedMedium, RequestedLow) and returns 0.

Both sides walk INLINE (exe: head [edi+0xB6] 0x785FC0.., next `mov esi,[esi]`,
data `mov eax,[eax+8]`, afxvalid calls at 0x785FCE / 0x785FF9 / 0x786021 /
0x786049; ours: same four loops in src/CDimm.cpp DumpAll), with no accessor
stubs.  AfxIsValidAddress is COMPARED (watched) on both sides --
exe 0x7FB089 stdcall 3 args pop 12 (call sites have no esp cleanup) vs ours
?AfxIsValidAddress@@YAHPBXIH@Z cdecl pop 0 (c788be0 differing-convention
precedent) -- so the stream pins walk order, per-entry data pointers and
sizeof(CRes)=0x50.  compat/mfc.h keeps ours' copy out-of-line
(__declspec(noinline)) exactly like MFC's real one; without it MSVC deleted
the whole loop as a pure inline call.

Allocator substrate is inline_ok and invisible on each side, per the
documented CObList teardown divergence: exe RemoveAll 0x7FB278 zeroes
+4/+8/+0xC/+0x10, plex-frees the arena chain via 0x7FB7C8 (ecx = old
m_pBlocks, unconditional call) and zeroes +0x14, while ours' inlined
compat RemoveAll frees each 0xC node via sized operator delete
(ILT 0x404b33 -> ??3@YAXPAXI@Z) and zeroes +4/+8/+0xC only -- the freed
bytes and list fields are planted zero, so final state matches and the
per-list zero-store ORDER still records.

Node chains ([0]=next, [4]=prev, [8]=data) are planted on the heap and
hooked at the list-head fields (CObList base+4).  List bases are exe
literals (c788be0's six + m_lFreed base 0xB2, src/CDimm.h:100 #guess);
ours live-checks all seven through the build PDB.

Sets cover: a Freed walk with a NULL-data node skipped mid-chain, a
ServicedHigh walk, a three-list cross order (Freed walks first), entries
only in the un-walked Requested lists (no afxvalid calls at all),
NULL-only nodes, and the all-empty minimum.  Every set exercises all
seven RemoveAll teardowns.

Precedents: c787760 (CDimm CObList fixture, live-checked heads, inline
walk), c788be0 (exe stdcall / ours cdecl stub split), c782470 (key-table
fixture family).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'afx': 0x7FB089,   # AfxIsValidAddress(void const*, unsigned int, int)
    'plex': 0x7FB7C8,  # CObList plex arena free (ecx = old m_pBlocks)
}

OURS = {
    'afx': ('map', '?AfxIsValidAddress@@YAHPBXIH@Z'),
    'del': ('map', '??3@YAXPAXI@Z'),
}

CASE = {
    'name': 'CDimm::DumpAll',
    'short': 'CDimm::DumpAll',
    'exe': 0x785FB0,
    'ours': 'CDimm::DumpAll',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('m_lServicedLow', 'm_lServicedMedium', 'm_lServicedHigh',
                'm_lRequestedLow', 'm_lRequestedMedium', 'm_lRequestedHigh',
                'm_lFreed'),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}

# CObList object bases inside CDimm (exe literals); m_pNodeHead at base+4.
# exe walk heads: Freed [edi+0xB6], ServHigh [edi+0x46], ServMed [edi+0x2A],
# ServLow [edi+0xE]; ours' inline RemoveAll zero-stores the same head/tail/
# count triples (e.g. 0xB6/0xBA/0xBE).  Ours live-checks via the PDB.
_HEADS = {
    'sl': 0xE,    # m_lServicedLow    base 0x0A
    'sm': 0x2A,   # m_lServicedMedium base 0x26
    'sh': 0x46,   # m_lServicedHigh   base 0x42
    'rl': 0x62,   # m_lRequestedLow   base 0x5E
    'rm': 0x7E,   # m_lRequestedMedium base 0x7A
    'rh': 0x9A,   # m_lRequestedHigh  base 0x96
    'fr': 0xB6,   # m_lFreed          base 0xB2
}
# DumpAll's walk/teardown order (exe lea ecx,[edi+0xB2]/0x42/0x26/0xA/
# 0x96/0x7A/0x5E sequence and ours' identical src order).
_ORDER = ('fr', 'sh', 'sm', 'sl', 'rh', 'rm', 'rl')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        di = layout.our_offsets(pdb, 'CDimm')
        for key, name in (('sl', 'm_lServicedLow'), ('sm', 'm_lServicedMedium'),
                          ('sh', 'm_lServicedHigh'), ('rl', 'm_lRequestedLow'),
                          ('rm', 'm_lRequestedMedium'),
                          ('rh', 'm_lRequestedHigh'), ('fr', 'm_lFreed')):
            base = di[name][0]
            assert base + 4 == _HEADS[key], (name, base)

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    for key in _HEADS:
        m.uc.mem_write(this + _HEADS[key], struct.pack('<I', 0))

    # Entry data blobs (0x50 bytes = sizeof(CRes)): only the POINTER is
    # compared (afxvalid is stubbed), the byte-count arg is real code.
    cres = {r: blk_alloc(0x50)
            for r in set(v for lst in inp.values() for v in lst) - {None}}

    # Plant CNode chains ([0]=next, [4]=prev, [8]=data) for every list in
    # this set; res entries of None are NULL-data nodes.
    for key, entries in inp.items():
        nodes = [blk_alloc(0xC) for _ in entries]
        for i, data in enumerate(entries):
            nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
            m.uc.mem_write(nodes[i], struct.pack('<III', nxt, 0,
                                                 cres.get(data) or 0))
        if nodes:
            m.uc.mem_write(this + _HEADS[key], struct.pack('<I', nodes[0]))

    # --- compared callees ----------------------------------------------
    # AfxIsValidAddress(lp, bytes, readWrite): exe stdcall (callee pops 12,
    # no add esp at the call sites 0x785FCE/0x785FF9/0x786021/0x786049),
    # ours cdecl pop 0 (caller cleans -- c788be0 precedent).
    if side == 'orig':
        m.add_stub({'name': 'AfxIsValidAddress', 'kind': 'code',
                    'addr': a['afx'], 'conv': 'stdcall', 'nargs': 3,
                    'pop': 12, 'default': {'ret': 1}})
    else:
        m.add_stub({'name': 'AfxIsValidAddress', 'kind': 'code',
                    'addr': a['afx'], 'conv': 'cdecl', 'nargs': 3,
                    'pop': 0, 'default': {'ret': 1}})

    # --- invisible allocator substrate (inline_ok, not compared) -------
    if side == 'orig':
        # CObList::RemoveAll's plex-arena free: ecx = old m_pBlocks,
        # called unconditionally (even NULL) from 0x7FB278.
        m.add_stub({'name': 'CObList::FreePlex', 'kind': 'code',
                    'addr': a['plex'], 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # ours' inlined RemoveAll frees each node via sized operator
        # delete(void*, unsigned int) -- cdecl, caller cleans 8.
        m.add_stub({'name': 'operator delete sized', 'kind': 'code',
                    'addr': a['del'], 'conv': 'cdecl', 'nargs': 2,
                    'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})

    return m


SETS = {
    # Freed walk with a NULL-data node mid-chain: afxvalid fires on 'a'
    # and 'c' only, then all seven lists are torn down.
    'free-walk': {'fr': ['a', None, 'c']},
    # ServicedHigh walk: two entries dispatched in list order.
    'serviced-high': {'sh': ['b', 'a']},
    # Cross-list order: DumpAll walks Freed, then ServicedHigh/Medium/Low.
    'cross-list': {'fr': ['f'], 'sm': ['d'], 'sl': ['e']},
    # Entries only in the un-walked Requested lists: no afxvalid calls at
    # all, but RequestedHigh/Medium/Low still free real node chains.
    'requested-only': {'rh': ['a', 'b'], 'rm': ['c'], 'rl': ['d']},
    # NULL-data nodes only: the walk runs but skips every afxvalid call.
    'null-only': {'fr': [None, None]},
    # All lists empty: the seven-teardown minimum, no calls.
    'empty-all': {},
}
