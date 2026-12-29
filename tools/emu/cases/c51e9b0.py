"""0x51E9B0 CProjectile::~CProjectile -- the base destructor every
projectile subclass chains into (the four landed B6 subclass cases
stubbed this address as their base).

Evidence (docs/evidence/51E9B0.md) + exe disasm: SEH frame; store the
CProjectile vtable (0x84D7B8) at +0; then the body -- walk the
m_effectList raw CObList nodes head = *(this+0x82), node = {next@+0,
prev@+4, data@+8}: for each node, if data != 0 call the data's VIRTUAL
SLOT 0 with a stack arg 1 (the CGameEffect scalar deleting destructor
0x499BE0, docs/evidence/499B10.md: "exe deletes effects through the
base pointer with call [edx] and push 1 (254 sites)"); then
CObList::RemoveAll (0x7FB278) unconditionally -- disassembled: it only
zeroes the list header {head +4, tail +8, count +C, freelist +10,
blocks +14} relative to the member (this+0x82/86/8A/8E/92) and passes
m_pBlocks to the 0x7fb7c8 block-chain free, which early-outs on NULL
(0 here, unseeded): NO per-node reads or writes, NO allocator traffic;
then the compiler's member teardown in reverse declaration order:
CString::~CString (0x7FCC1A) on m_sVisualEffect this+0x17E, CSound::
~CSound (0x7A8E20) on m_sound this+0xEE, the m_effectList member dtor
(CObList_Destruct 0x7FB298) on this+0x7E; then the INLINED CGameObject
base: store the CGameObject vtable 0x8486B0 at +0, RemoveFromArea
(0x4C7F60), and a final CString::~CString (the CAIObjectType m_typeAI
at exe 0x20 tears its m_sName down inlined).

Ours is ??1CProjectile@@UAE@XZ (src/CProjectile.cpp:62): the same body
spelled with GetHeadPosition/GetNext (pure node reads, left unstubbed
so ours executes its real walk) and `delete node` (same virtual slot 0
through the seeded vtable), an explicit m_effectList.RemoveAll() --
INLINED by our compiler from compat/mfc_list.h: real walk, a real
`delete node` per CNode, and the same header zero stores at our member
offsets (base 0x88: head 0x8C / tail 0x90 / count 0x94; our CList port
has no freelist/blocks fields) -- then the implicit member teardown in
the same reverse order, then the REAL base ??1CGameObject@@UAE@XZ
executed (not stubbed): our build keeps it out-of-line where the exe
inlined it, but its body is exactly the exe's inlined tail -- its ILT
calls 0x41f4c9 -> 0x5985b0 ?RemoveFromArea@CGameObject@@UAEXXZ and
0x40fc09 -> 0x4730c0 ??1CAIObjectType@@QAE@XZ (empty braces,
src/CAIObjectType.cpp:606) whose one implicit call is
??1CString@@QAE@XZ on m_sName -- so stubbing the same leaves on both
sides aligns the observable.

Stub and watch layout: CGameEffect::deleting dtor stubbed on both
sides (thiscall nargs 1 pop 4 -- this is the seeded effect block,
allocated at the same address both sides, so compared in full; the
flags stack arg is 1 on both).  The exe's CObList::RemoveAll is
OUT-OF-LINE while ours is inlined -- the c44bd40 inline-divergence
mirror: the exe side carries a WATCH on 0x7FB278 (inline_ok:
record-and-continue, excluded from the compared call sequence as
one-sided) and runs FOR REAL -- stubbing it would leave the exe's list
header seeded-nonzero while ours zeroes, and both sides must really
execute their list teardown on the same seeded nodes; ours' inlined
RemoveAll's zero stores stay in the compared write log.  Allocator
scope (the c4c0830 precedent): the exe frees whole VC6 plex blocks (a
no-op here with m_pBlocks = 0) while ours `delete`s each CNode
immediately -- the nodes are blk_alloc fakes, so operator delete is
hooked on BOTH sides as an inline_ok 'free' stub (exe 0x7FC984, though
it cannot fire with m_pBlocks unseeded; ours both ??3@YAXPAXI@Z and
??3@YAXPAX@Z -- without it ours' real CRT free of a fake block crashes
the emulator).  CString::~CString (arg_masks[0], one stub handles BOTH
call sites per side: the m_sVisualEffect member and the base tail),
CSound::~CSound (arg_masks[0]) and the CGameEffectList member dtor
(exe 0x7FB298 / ours ??1CGameEffectList@@UAE@XZ -- black-box hides
ours' inner re-walk of the already emptied list) all arg_masks[0]
(interior member subobjects at drifted offsets, the c536fc0 precedent);
CGameObject::RemoveFromArea unmasked (base this at +0 both sides,
compared in full).

Seeding: the node chain is linked in BOTH directions ({next@+0,
prev@+4, data@+8}) per the c4c0830 fixture, though neither side reads
prev (the exe's RemoveAll touches nothing; ours' walk follows next
only).

Verdict shape: every write on both sides is a zero value (exe: five
header zeros at this+0x82/86/8A/8E/92; ours: three at 0x82/86/8A from
its inlined RemoveAll) and every untouched cell is zero-initialized,
so the final states agree byte-wise WITHOUT field_map -- since the
task-107 CProjectile pack(2) fix ours' m_effectList is 0x7E too (the
old +0xA drift is gone); the exe freelist/blocks zeros at 0x8E/0x92
have no ours counterpart and stay zero on both sides, while ours'
inlined member dtor stores its member vtables at 0x7E (norm_vptr
zeroes those image-range values).  The write sequences differ (5 vs 3
zero stores, plus the one-sided watched RemoveAll and the now-inlined
one-sided member dtor), so the verdict is EQUAL(state), with the
compared calls proving the aligned walk + member teardown.  vptr_norm
(each side stores its own CProjectile then CGameObject vtable at +0).
Ours offsets come from ctx['off'] at run time (exe m_effectList 0x7E
per the src comment, so head 0x82 as the evidence reads).  Three sets:
empty list (no walk, no
deletes), one effect (one slot-0 delete), two nodes with a null data
tail (order proven and the data==0 skip arm exercised).  Complete
dtor: no flags arg, returns 'void'.

Second read (2026-12-29), 0x51E9B0-0x51EA66 against src/CProjectile.cpp:70:
same.  The loop 0x51E9E6-0x51E9F9 loads the data ([esi+8]) and the NEXT
node ([esi], 0x51E9ED) before the slot-0 call with flag 1 (0x51E9F3),
ours' GetNext advances pos before `delete node` -- same.  CASE GAPS
closed: sets 1-3 never ran two deleting-dtor rounds and the data==0 arm
only ever came last -> set4 two effects (two deletes, in list order,
receiver and flag compared per call), set5 null head then an effect,
set6 three mixed; the list header cells other than head were zero from
the start, so the zero stores of tail/count were unproven -> set7 seeds
tail (last node) and count (node count), this_init re-snapshotted after
the seeds (before, the seeded head was not part of the compared initial
state either).  Proof of set7: the seed given to one side only reads
EQUAL because that side stores 0 over it (orig: count 0x8A, 0x8E, tail
0x86, head 0x82, 0x92 -- the exe's RemoveAll; ours: head, tail, count);
the same one-sided seed in an unwritten cell reads DIFF.  NOT TESTED: a deleting dtor that changes the list node
(the stub does not write: the "next loaded before the call" order is read
from the code, not driven); the exe's freelist/blocks cells (0x8E/0x92,
no counterpart in ours); RemoveFromArea and the CString/CSound dtor
bodies (stubbed; receivers masked at the member offsets).
"""

import struct

CASE = {
    'name': 'CProjectile::~CProjectile',
    'short': 'CProjectile::dtor',
    'exe': 0x51E9B0,
    'ours': '??1CProjectile@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x400,
    'members': ('m_effectList', 'm_sound', 'm_sVisualEffect'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'effdel_orig': 0x499BE0,
              'effdel_ours': ('map', '??_ECGameEffect@@UAEPAXI@Z'),
              'rmall_orig': 0x7FB278,
              'opdel_orig': 0x7FC984,
              'opdel_ours': ['??3@YAXPAXI@Z', '??3@YAXPAX@Z'],
              'cstr_orig': 0x7FCC1A,
              'cstr_ours': ('map', '??1CString@@QAE@XZ'),
              'snd_orig': 0x7A8E20,
              'snd_ours': ('map', '??1CSound@@UAE@XZ'),
              'fxlist_orig': 0x7FB298,
              'fxlist_ours': ('map', '??1CGameEffectList@@UAE@XZ'),
              'rfa_orig': 0x4C7F60,
              'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    head_off = off['m_effectList'] + 4     # member vptr, then m_pNodeHead
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    alloc = []
    for d in reversed(inp['data']):        # tail -> head; same order both sides
        alloc.append((blk_alloc(0xC), d))
    for i in range(len(alloc) - 1, -1, -1):    # head -> tail: link both ways
        node, d = alloc[i]
        nxt = alloc[i - 1][0] if i else 0      # toward the tail
        prv = alloc[i + 1][0] if i + 1 < len(alloc) else 0   # toward the head
        m.uc.mem_write(node, struct.pack('<II', nxt, prv))
        if d:
            vtbl = blk_alloc(0x10)
            fx = blk_alloc(0x40)
            m.uc.mem_write(vtbl, struct.pack('<I', addrs['effdel_' + side]))
            m.uc.mem_write(fx, struct.pack('<I', vtbl))
            m.uc.mem_write(node + 8, struct.pack('<I', fx))
    head = alloc[-1][0] if alloc else 0
    m.set_this(head_off, struct.pack('<I', head))
    # set7: tail and count seeded like a real list would hold them (the last
    # node, the node count) -- the exe's RemoveAll and ours' inlined one
    # must both store 0 there; in sets 1-6 those cells were zero already
    if inp.get('hdr') and alloc:
        m.set_this(head_off + 4, struct.pack('<I', alloc[0][0]))
        m.set_this(head_off + 8, struct.pack('<I', len(alloc)))
    # final_state replays the write log onto the this_init snapshot taken in
    # Machine.__init__ (all zero): re-snapshot after the seeds, else the
    # header zero stores are invisible (the seeded head was, until set 7)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    m.add_stub({'name': 'CGameEffect::deleting dtor', 'kind': 'code',
                'addr': addrs['effdel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4})
    dels = addrs.get('opdel_' + side, [])
    if not isinstance(dels, list):
        dels = [dels]
    for a in dels:          # allocator scope: exe plex no-op / ours node frees
        m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    if side == 'orig':      # exe RemoveAll out-of-line: watch-only (c44bd40)
        m.add_watch({'name': 'CGameEffectList::RemoveAll',
                     'addr': addrs['rmall_orig'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    # inline_ok: the post-task-107 build inlines this member dtor into the
    # compiled ??1CProjectile (vptr + RemoveAll stores land in the compared
    # write log, norm_vptr zeroes the member-vtable values), so the stub
    # event is one-sided (exe out-of-line) -- c44bd40 inline-divergence
    # mirror, same treatment as the RemoveAll watch below.
    m.add_stub({'name': 'CGameEffectList::~CGameEffectList', 'kind': 'code',
                'addr': addrs['fxlist_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    return m


SETS = {
    'set1-empty-list': dict(data=[]),
    'set2-one-effect': dict(data=[True]),
    'set3-two-null-tail': dict(data=[True, False]),
    # second read (2026-12-29): no set ever ran TWO deleting-dtor rounds, and
    # the null-data arm only ever came last
    'set4-two-effects': dict(data=[True, True]),
    'set5-null-head': dict(data=[False, True]),
    'set6-three-mixed': dict(data=[True, False, True]),
    # tail/count seeded: their zero stores must land on both sides
    'set7-seeded-header': dict(data=[True, True], hdr=1),
}
