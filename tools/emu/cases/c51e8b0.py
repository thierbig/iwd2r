"""0x51E8B0 CPersistantEffectListRegenerated::AIUpdate -- walk the derived
stats' regenerated persistant-effect list, deleting dead/marked effects.

Vanilla (annotate /tmp/b9-51e8b0.txt): thiscall, this = the list (head at
[this+4], MFC node value at [node+8]); per node: m_deleted ([eff+8]) set
-> real CPtrList_RemoveAt 0x7FB3E3 + deleting-dtor vcall slot 0 flag 1;
else AIUpdate vcall slot +4 (sprite, deltaT), then if [sprite+0x5BC] has
STATE_DEAD (0x800, `test ah,8`) return immediately -- NO counter step --
else m_deleted || m_done ([eff+4]) -> RemoveAt + dtor.  The walk advances
through the SAVED next pointer; at every terminating path that reaches
0x51e923 (empty list AND walk end) the exe does `inc dword ptr [ebp+0x1c]`
-- a per-walk counter -- and exits `ret 8` (callee pops sprite+deltaT).
Ours (src/CGameSprite.cpp:18649, static, CDECL, args list/sprite/deltaT):
identical walk (compiled 0x5feb70: head [edi+4], value [node+8], m_deleted
[eff+8] first, inline RemoveAt + ??3(0xc, node) + count--, AIUpdate
slot +4, `testl $0x800,0x5f0(%eax)`, post-check [eff+8] || [eff+4], dtor
slot 0 flag 1, loop on the saved next in [ebp+8]).

KNOWN DIVERGENCE, reported NEEDS-STATE (not masked): the exe increments
the DWORD at list+0x1C once per terminating walk (0x51E923); our port has
no such member and never writes it (objdump: both exits go straight to
the pops; nothing in src/ reads the field).  The fix would live in
src/CGameSprite.cpp -- a forbidden file in this lane -- so the case
cannot drive that field to EQUAL.  Reconciliation: this_size=0x10 covers
exactly the fields both sides share (head/tail/count); the exe-only
fields (+0x10 the MFC free-list head FreeNode recycles through, +0x1C the
walk counter) fall outside the state snapshot, but their writes still
appear in the write sequence -- so every set lands EQUAL(state) at best,
and the exe-side `inc` is the visible sequence difference.

STATE_DEAD packing drift: exe reads the dead bit at [sprite+0x5BC], our
compiled code reads [sprite+0x5F0] (drift behind CGameSprite members;
m_sourceId +0x72/+0x7C precedent in c575b30).  The same state word is
preseeded at BOTH offsets so one set drives the same branch on both
sides; set7 preseeds 0x7FF to pin the mask bit-exactness (0x800 clear).

Conventions differ per side (run.py leaves conv to build()): exe
thiscall (this=list in ECX, ret 8), ours cdecl (list ref pushed as
arg0).  The list object address itself is `this` on both sides -- exe
reads [ecx+4], ours reads 0x4(%edi) with edi=[ebp+8]=lst: same dwords.

Fixture vtables are fake (table at eff+0x10) but hold each side's real
slot values: exe slot 0 = 0x4FB800 and slot +4 = 0x4FBA30 read directly
from the vanilla exe's CPersistantEffect84C4B4 vtable 0x84C4B4 (the
effect class ApplyEffect 0x4C1980 adds to this list, docs 569470); ours
('map', '??_ECPersistantEffect84C4B4@@UAEPAXI@Z') and the inherited base
('map', '?AIUpdate@CPersistantEffect@@UAEXPAVCGameSprite@@H@Z').  Nodes
are NULL-terminated MFC nodes {next@0, prev@4, value@8}.  No null-effect
sets: the exe dereferences the value at 0x51e8c4 before any guard, so
that state faults rather than encoding semantics.

Stubbed both sides, NOT inline_ok: AIUpdate (default ret 0; its recorded
(sprite, deltaT) args are compared on every call) and the slot-0 dtor
(action free).  Ours' operator delete ??3 pair is inline_ok (the freed
node identity is pinned by the relink writes and the count write; the
exe's MFC FreeNode recycles the node instead).  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CPersistantEffectListRegenerated::AIUpdate',
    'short': 'PersistantList::AIUpdate',
    'exe': 0x51E8B0,
    'ours': ('map', '?UpdateRegeneratedPersistantEffects@@YAXAAV?$CTypedPtrList@'
                    'VCPtrList@@PAVCPersistantEffect@@@@PAVCGameSprite@@H@Z'),
    'convention': 'thiscall',   # exe side; ours is cdecl (docstring line 38)
    'this_class': 'CTypedPtrList<CPtrList,CPersistantEffect*>',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'aiu_orig': 0x4FBA30,
              'aiu_ours': ('map', '?AIUpdate@CPersistantEffect@@UAEXPAVCGameSprite@@H@Z'),
              'dtor_orig': 0x4FB800,
              'dtor_ours': ('map', '??_ECPersistantEffect84C4B4@@UAEPAXI@Z'),
              'del_ours': ['??3@YAXPAXI@Z', '??3@YAXPAX@Z']},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    lst = blk_alloc(0x20)       # list object; +0x10/+0x1C are exe-only fields
    spr = blk_alloc(0x620)      # sprite stand-in; dead bit +0x5BC (exe) / +0x5F0 (ours)
    conv = 'thiscall' if side == 'orig' else 'cdecl'
    # deltaT is pushed by value: Machine.start reads the dword AT the given
    # address for any mode other than 'ref'.
    dtab = blk_alloc(4)
    m = Machine(side, pe, addrs[side], conv, lst, 0x10,
                ([('list', lst, 0, 'ref')] if side != 'orig' else []) +
                [('sprite', spr, 0x620, 'ref'),
                 ('deltaT', dtab, 0, 'val')])
    m.uc.mem_write(dtab, struct.pack('<i', inp['dt']))
    # exe-only fields outside the this_size=0x10 snapshot: the MFC free-list
    # head (empty) and the walk counter (the exe increments it; ours never
    # writes it -- the NEEDS-STATE divergence).
    m.uc.mem_write(lst + 0x10, struct.pack('<I', 0))
    m.uc.mem_write(lst + 0x1C, struct.pack('<I', 0))
    # STATE_DEAD at both offsets (packing drift; see docstring).
    state = inp.get('state', 0)
    m.uc.mem_write(spr + 0x5BC, struct.pack('<I', state))
    m.uc.mem_write(spr + 0x5F0, struct.pack('<I', state))

    nodes = []
    for flag in inp['fx']:          # 0 alive, 1 m_deleted, 2 m_done, 3 both
        n = blk_alloc(0x10)
        nodes.append(n)
        e = blk_alloc(0x20)
        m.uc.mem_write(e + 0x00, struct.pack('<I', e + 0x10))  # vptr -> table
        m.uc.mem_write(e + 0x10, struct.pack('<I', addrs['dtor_' + side]))
        m.uc.mem_write(e + 0x14, struct.pack('<I', addrs['aiu_' + side]))
        m.uc.mem_write(e + 0x04, struct.pack('<I', 1 if flag in (2, 3) else 0))
        m.uc.mem_write(e + 0x08, struct.pack('<I', 1 if flag in (1, 3) else 0))
        m.uc.mem_write(n + 8, struct.pack('<I', e))
    for i, n in enumerate(nodes):   # NULL-terminated MFC list, NOT a ring
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i else 0
        m.uc.mem_write(n + 0, struct.pack('<I', nxt))
        m.uc.mem_write(n + 4, struct.pack('<I', prv))
    m.set_this(4, struct.pack('<I', nodes[0] if nodes else 0))
    m.set_this(8, struct.pack('<I', nodes[-1] if nodes else 0))
    m.set_this(0xC, struct.pack('<I', len(nodes)))

    m.add_stub({'name': 'CPersistantEffect::AIUpdate', 'kind': 'code',
                'addr': addrs['aiu_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CPersistantEffect::~ (scalar deleting)', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'free'})
    for a in addrs['del_ours']:     # ours hooks sized+unsized ??3, inline_ok
        m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    return m


SETS = {
    'set1-empty':            dict(n=0, fx=(), dt=7),
    'set2-deleted-single':   dict(n=1, fx=(1,), dt=7),
    'set3-done-single':      dict(n=1, fx=(2,), dt=7),
    'set4-alive-dt0':        dict(n=1, fx=(0,), dt=0),
    'set5-dead-sprite':      dict(n=1, fx=(0,), dt=7, state=0x800),
    'set6-mixed-three':      dict(n=3, fx=(1, 0, 2), dt=7),
    'set7-noise-not-dead':   dict(n=1, fx=(2,), dt=-3, state=0x7FF),
    'set8-deleted-and-done': dict(n=1, fx=(3,), dt=7),
}
