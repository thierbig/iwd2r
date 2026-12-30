"""0x554B70 CVisualEffect::AIUpdate() -- per-tick animation driver.

exe body (0x554B70..0x554D1F, disasm-verified in /tmp/t166/r14dis.txt):
prologue copies m_ptTargetPos ([esi+0x282]/[esi+0x286]) to a stack
CPoint @0x554B77-8E and tail-calls Move 0x554F00 @0x554B92 (thiscall,
&stack-target pushed) -- REAL on both sides, so the stack-target copy
is pinned through Move's dy/dx math (c554f00).  Then the inlined
m_activeAnimations walk from head [esi+0x232] @0x554B97 (node=ebx,
MFC GetNext semantics: pos=[node] taken FIRST @0x554BAF, id=[node+8],
the POSITION saved at [esp+0x14] @0x554B9F/0x554CE2 -- advance then
process).  Per node the CInfGame seam is re-read inline
([[0x8CF6DC]+0x1C54]+0x372C @0x554BB2-31) and GetDeny 0x599C70
@0x554BD4 as (nIndex=id, bAsync=[0x851873], &ppOb, bDeny=-1); SHARED
[0x851870] / DENIED [0x851871] retry the seam reload, non-SUCCESS
([0x85186C]) skips the node at 0x554CE2.  SUCCESS with [ppOb+0x86]&0x20
@0x554BF9 (delete-marked): CList::RemoveAt 0x7FB3E3 @0x554C0D
(thiscall ret 4, POSITION), NULL-guarded deleting-dtor virtual
`push 1; call [edx]` @0x554C1E (slot 0), ReleaseDeny 0x59A010
@0x554C3D, jmp loop tail 0x554C42->0x554CE6.  Healthy @0x554C47:
CVEFVidCell::SetDirection 0x551520 @0x554C59 (thiscall, ecx=ppOb,
args &m_pos edi=[esi+6], &m_posOld [esi+0x296], &stack-target, 0),
CalculatePos 0x551490 @0x554C63 (ecx=ppOb, &m_pos), then
`test BYTE PTR [esi+0x9A],0x1` @0x554C68 -- +0x9A is
CVisualEffectBase::m_flags (+0x6E base + 0x2C; the evidence doc's
"+0x2C" is base-relative) -- AND [ppOb+0x86]&4 @0x554C75 gate the
m_posZ copy `mov ecx,[esi+0xE]; mov [eax+0xE],ecx` @0x554C7E-81,
then FrameAdvance 0x5513F0 @0x554C8E (ecx=ppOb, [esi+0x29E]
m_nExistanceCounter); [ppOb+0x338] != 0 @0x554C98 (m_done) ->
RemoveAt @0x554CA6 + deleting dtor @0x554CB8, falling into the
shared ReleaseDeny @0x554CDD.  Loop tail 0x554CE2 (current=pos) /
0x554CE6 (test pos).  Epilogue 0x554CF0-14: m_nExistanceCounter++
@0x554CF0, m_posOld = m_pos ([esi+6]->[esi+0x296],
[esi+0xA]->[esi+0x29A]).

ours src CVisualEffect.cpp:215 matches arm for arm; the objects
lookup is hoisted out of ours' loop (exe re-reads the seam per node)
but both produce identical GetDeny this values, so the recorded
streams agree.

Fixtures -- stubs (both sides unless noted):
- Move 0x554F00 REAL on both sides (c554f00 scaffolding); its
  GetDirection 0x551670 callee is stubbed per c554f00 (static
  cdecl 3 args, arg0 masked, ret dirret) -- own case covers it.
- SetDirection 0x551520 / CalculatePos 0x551490 / FrameAdvance
  0x5513F0 stubbed at the boundary: each has its own case
  (c551520 / c551490 / c5513f0).  thiscall, ecx = the animation
  object, pops 16/4/4.  arg_masks mask the &m_pos / &m_posOld
  pointer args (raw 1/2 for SetDirection, raw 1 for CalculatePos):
  the CGameObject members m_pos (+6) / m_posOld (+0x296) sit at the
  drifted ours offsets (+8 / +0x2A0), so the pointer VALUES differ
  by the established +0xA/2 layout drift (c554f00 waiver); the
  &stack-target arg normalizes to STACK* on both sides and
  FrameAdvance's counter is a value arg.
- GetDeny/ReleaseDeny stubs verbatim from c5549d0 (arg_masks
  [None,None,0xFF,0,None]; the default writes the animation blob
  into the ppOb slot).  deny variants: absent = SUCCESS every call;
  'retry' = SHARED 4,4 then SUCCESS; 'miss' = 2 always (node
  retained, no ReleaseDeny).
- operator delete / CList::FreeNode release helpers as in c5549d0
  (orig opdel 0x7FC984 + FreeNode 0x7FBE35, ours sized ??3;
  inline_ok -- the established MFC recycle-vs-immediate-opdel
  divergence, c4c0830/c51e8b0); real RemoveAt stays real on the exe,
  COMDAT-inlined on ours.  FreeNode is action 'free_node', not
  'free': RemoveAt 0x7FB3E3 is unlink-only and the m_nCount-- lives
  in FreeNode 0x7FBE3E, so the stub must record that one store
  through ECX or the exe machine can never move the count lane ours
  moves inline (the park writes stay unrecorded rep-divergence).
- CVEFVidCell::~CVEFVidCell at STUB_PAGE+0x1A0 (both sides): the
  NULL-guarded deleting-dtor virtual lands there via the seeded
  animvt slot 0.
- NO tail machinery: AIUpdate has no list dtors / RemoveAll /
  base dtor, so c5549d0's plex seeding, count-fix hooks, base-dtor
  and CString stubs are all unneeded (the 'miss' node simply stays).

Seeds: identical allocation order both sides (this, animvt 0x40,
animblob 0x360, nodes, game, chitin) keeps every blk address
comparable; the animation blob is seeded at live offsets -- slot 0
-> animvt, m_bltFlagsExtra (gate byte), m_posZ (copy target),
m_done -- ours via layout.our_offsets(pdb,'CVEFVidCell'), never
hard-coded.  Effect seeds: m_pos (100,200), m_nSpeed 10,
m_ptStartDeltaV (8,-6), m_nDeltaVDec 2, m_posExact (1000,2000),
m_nNewDirection 3, m_posDelta sentinel, m_posOld sentinel
(epilogue overwrites it), m_nExistanceCounter 7 (epilogue ++ is
compared), m_flags/m_ptTargetPos per set.  CInfGame seam + the
SUCCESS/SHARED/DENIED/THREAD_ASYNCH constant bytes verbatim from
c405f60/c5549d0 (ours via live-PDB layout).

Expected verdict: EQUAL(state,layout) -- writes land inside
field-mapped members (list unlink/count from real-or-inlined
RemoveAt, Move's members, the epilogue counter/posOld copies) or in
blk machinery (the gated m_posZ copy into the animation blob, both
sides gated identically); vtable-pattern stores are absent (no
constructions), node/data releases are inline_ok on both sides
alike, leaving per node [GetDeny x retries, SetDirection,
CalculatePos, FrameAdvance, ReleaseDeny] on the healthy path,
[GetDeny, RemoveAt-internal releases dropped, ~CVEFVidCell,
ReleaseDeny] on the removal paths, and [] on deny-miss.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVisualEffect::AIUpdate',
    'short': 'CVisualEffect::AIUpdate',
    'exe': 0x554B70,
    'ours': 'CVisualEffect::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CVisualEffect',
    'this_size': 0x2C2,
    'members': ('m_pos', 'm_nSpeed', 'm_ptStartDeltaV', 'm_nDeltaVDec',
                'm_posExact', 'm_nNewDirection', 'm_posDelta',
                'm_flags', 'm_activeAnimations', 'm_ptTargetPos',
                'm_posOld', 'm_nExistanceCounter'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'gdir_orig': 0x551670,
        'gdir_ours': ('map', '?GetDirection@CVEFVidCell@@SAFABVCPoint'
                      '@@0F@Z'),
        'sd_orig': 0x551520,
        'sd_ours': ('map', '?SetDirection@CVEFVidCell@@QAEXABVCPoint@@'
                    '00F@Z'),
        'cp_orig': 0x551490,
        'cp_ours': ('map', '?CalculatePos@CVEFVidCell@@QAEXABVCPoint@@'
                    '@Z'),
        'fa_orig': 0x5513F0,
        'fa_ours': ('map', '?FrameAdvance@CVEFVidCell@@QAEXH@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAV'
                    'CGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}

EXE_ARRAY_OFF = 0x372C
ANIM_SIZE = 0x360


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]

    def base(v):
        return v[0] if isinstance(v, tuple) else v

    size = max(0x2C2, ctx['our_end'])
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    active_ids = inp.get('active', [])
    deny = inp.get('deny')

    # -- blobs, identical allocation order both sides -------------------
    # inp['blobs'] (per-node animation objects) hands every active node
    # its own CVEFVidCell so per-node flags/done can drive DIFFERENT
    # loop arms in one pass; without it the single shared blob keeps
    # the original one-flags-for-all behaviour.
    blobs_spec = inp.get('blobs')
    animvt = blk_alloc(0x40)
    animblobs = [blk_alloc(ANIM_SIZE) for _ in (blobs_spec or [inp])]
    animblob = animblobs[0]
    active_nodes = [blk_alloc(12) for _ in active_ids]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    pobj = animblob

    # -- animation object contents (addresses fixed above) --------------
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ao = {k: v[0] for k, v in
              layout.our_offsets(pdb, 'CVEFVidCell').items()}
    else:
        ao = {'m_bltFlagsExtra': 0x86, 'm_posZ': 0xE, 'm_done': 0x338}
    m.uc.mem_write(animvt, struct.pack('<I', STUB_PAGE + 0x1A0))
    for i, blob in enumerate(animblobs):
        spec = blobs_spec[i] if blobs_spec else inp
        m.uc.mem_write(blob, struct.pack('<I', animvt))
        m.uc.mem_write(blob + ao['m_bltFlagsExtra'],
                       struct.pack('<I', spec.get('animflags', 0)))
        m.uc.mem_write(blob + ao['m_posZ'],
                       struct.pack('<i', spec.get('posz', 0x1357)))
        m.uc.mem_write(blob + ao['m_done'],
                       struct.pack('<I', spec.get('done', 0)))

    # -- stubs ----------------------------------------------------------
    # Move callee GetDirection (c554f00 verbatim).
    m.add_stub({'name': 'CVEFVidCell::GetDirection', 'kind': 'code',
                'addr': addrs['gdir_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [0, None, None],
                'default': {'ret': inp.get('dirret', 5)}})
    # Healthy-branch callees, stubbed at the boundary (own cases).
    m.add_stub({'name': 'CVEFVidCell::SetDirection', 'kind': 'code',
                'addr': addrs['sd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0, 0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVEFVidCell::CalculatePos', 'kind': 'code',
                'addr': addrs['cp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVEFVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if deny == 'miss':
        gd['default'] = {'ret': 2}
    elif blobs_spec:
        # Per-node objects: lockstep per-call writes, call i outs blob i
        # (one call per active node); 'default' still supplies ret=0.
        gd['default'] = {'ret': 0}
        gd['rets_writes'] = [[(2, [b])] for b in animblobs]
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if deny == 'retry':
            gd['rets'] = [4, 4]
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    # Node/data releases (c5549d0 rationale): the exe hands each removed
    # node to MFC CList::FreeNode -- which parks it in the free list --
    # where ours opdel's it immediately; established project scope
    # (c4c0830, c51e8b0), so the release calls drop from calls_eq on both
    # sides.  FreeNode is NOT a pure free, though: MFC's RemoveAt 0x7FB3E3
    # is unlink-only and the m_nCount-- lives in FreeNode 0x7FBE3E
    # (`dec DWORD PTR [ecx+0xc]`, ECX = the list from RemoveAt's thiscall
    # ECX, untouched 0x7fb3d0..0x7fb411) while ours' inlined RemoveAt
    # decrements inline -- so the FreeNode stub carries action 'free_node'
    # (machine.py) to record exactly that count store; only the park
    # writes (node pNext = old m_pNodeFree 0x7FBE3C, m_pNodeFree = node
    # 0x7FBE41) stay unrecorded per the established rep-divergence scope.
    # A plain 'free' here left the exe machine unable to move the count
    # lane ours moves for real (s09 list 3->2->1 read as a phantom 0x23A
    # state diff).
    if side == 'orig':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': 0x7FC984, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'CList::FreeNode', 'kind': 'code',
                    'addr': 0x7FBE35, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'action': 'free_node',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})

    m.add_stub({'name': 'CVEFVidCell::~CVEFVidCell', 'kind': 'code',
                'addr': STUB_PAGE + 0x1A0, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})

    # -- m_activeAnimations link ----------------------------------------
    for i, node in enumerate(active_nodes):
        nxt = active_nodes[i + 1] if i + 1 < len(active_nodes) else 0
        prv = active_nodes[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv,
                                         active_ids[i] & 0xFFFFFFFF))
    abase = base(off['m_activeAnimations'])
    if active_nodes:
        m.set_this(abase + 4, struct.pack('<I', active_nodes[0]))
        m.set_this(abase + 8, struct.pack('<I', active_nodes[-1]))
    m.set_this(abase + 0xC, struct.pack('<I', len(active_nodes)))

    # -- effect member seeds (exe-anchored comments, ours live offsets) --
    def seed(name, fmt, *vals):
        m.set_this(base(off[name]), struct.pack(fmt, *vals))

    seed('m_pos', '<ii', 100, 200)
    seed('m_nSpeed', '<i', 10)
    seed('m_ptStartDeltaV', '<ii', 8, -6)
    seed('m_nDeltaVDec', '<i', 2)
    seed('m_posExact', '<ii', 1000, 2000)
    seed('m_nNewDirection', '<i', 3)
    seed('m_posDelta', '<II', 0x7A7B7C7D, 0x11223344)
    seed('m_posOld', '<II', 0x5A5B5C5D, 0x2B2C3D4E)
    seed('m_nExistanceCounter', '<i', 7)
    seed('m_flags', '<I', inp.get('flags', 0))
    seed('m_ptTargetPos', '<ii', inp.get('tx', 100), inp.get('ty', 50))

    # -- CInfGame seam + result constants (c405f60 verbatim) ------------
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin, game_pad = 0x1C54, 0
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(shr, bytes([4]))
    m.uc.mem_write(den, bytes([5]))
    m.uc.mem_write(ta, bytes([4]))
    return m


SETS = {
    # no animations: Move runs on the default target, loop skipped,
    # epilogue counter++ / m_pos -> m_posOld compared.
    's01-empty': {},
    # one healthy animation, zcopy arm ON (m_flags&1 and +0x86&4):
    # [GetDeny, SetDirection, CalculatePos, FrameAdvance, ReleaseDeny],
    # the m_posZ copy lands in the animation blob.
    's02-healthy-zcopy': {'active': [44], 'flags': 1, 'animflags': 4,
                          'posz': 0x1357},
    # zcopy arm gated OFF by m_flags&1=0: no blob write, target varied
    # (300,400) so the stack-target copy feeds Move differently.
    's03-zcopy-skip': {'active': [44], 'flags': 0, 'animflags': 4,
                       'tx': 300, 'ty': 400},
    # m_done set: full healthy chain, then RemoveAt + deleting dtor +
    # ReleaseDeny at the loop tail.
    's04-finished': {'active': [44], 'flags': 0, 'animflags': 0,
                     'done': 1},
    # delete-marked (+0x86 & 0x20): RemoveAt + dtor + ReleaseDeny with
    # the healthy calls skipped entirely.
    's05-delete-marked': {'active': [44], 'flags': 1,
                          'animflags': 0x20, 'posz': 0x99},
    # GetDeny returns 2: node retained, no calls past the deny.
    's06-deny-miss': {'active': [44], 'deny': 'miss'},
    # SHARED twice then SUCCESS: the seam-reload retry arm.
    's07-shared-retry': {'active': [44], 'deny': 'retry', 'flags': 1,
                         'animflags': 4},
    # two healthy animations: first/middle unlink positions unused
    # (m_done=0) but the GetNext advance and both ReleaseDeny calls
    # are pinned; ids 7 / 9.
    's08-twonode': {'active': [7, 9], 'flags': 1, 'animflags': 4},
    # per-node objects (inp['blobs']): healthy X -> delete-marked Y ->
    # finished Z.  The exe delete-marked arm jmps 0x554C42 -> 0x554CE6,
    # SKIPPING the current=pos update at 0x554CE2, so `current` stays
    # the just-freed Y node; the next m_done arm then RemoveAt()s that
    # stale node a second time (idempotent relinks, count-- again) and
    # Z stays linked with its object deleted.  Decides whether ours
    # must reproduce the stale `current` (0x554C02 mov [esp+0x14]).
    's09-stale-current': {'active': [1, 2, 3], 'flags': 1,
                          'blobs': [{'animflags': 4},
                                    {'animflags': 0x20},
                                    {'animflags': 4, 'done': 1}]},
}
