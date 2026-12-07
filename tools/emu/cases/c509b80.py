"""0x509B80 CMessage51::Run.

Shape (exe 0x509B80-0x509C3A, /tmp/task97-nsb10c/b80.txt):

    do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE); }
        while (rc == SHARED || rc == DENIED)   -- GetDeny 0x599C70 on
        g_pBaldurChitin -> +0x1C54 game -> +0x372C array (stubbed;
        THREAD_ASYNCH byte [0x851873] = 0 both sides -- pefile-verified
        byte-equal statics, no planting, c4668b0 rule).  The exe pushes
        the flags arg CLEAN (xor edx,edx / mov dl at 0x509b8f); ours
        (0x693a42) loads the static into ecx holding the GetObjectArray
        leftover -- only cl is meaningful -> compare the flags arg at
        BYTE width (0xFF mask).
        The &out slot: exe frameless, lea ecx,[esp+8] = the saved-esi
        slot E-4 (0x509b99); ours has an ebp frame, lea edx,[ebp-0x4]
        (0x693a48) -> the recorded &out pointers differ -> mask (the
        stub still writes the sprite THROUGH each side's real pointer,
        so the later pObject reads compare).  Dead-slot reuse: the exe
        then reads the SAME slot as the pObject local (mov ecx,[esp+4]
        at 0x509bd9/0x509bed/0x509c06 -- callee-popped GetDeny leaves
        ESP at E-8); ours uses [ebp-0x4] -- same value, same behavior.
    rc != SUCCESS (0x509bd7 jne): plain epilogue, NO ReleaseDeny.
    pObject->GetObjectType() (0x509bdf call dword ptr [eax+4], then
        cmp al,0x31 -- TYPE_SPRITE as an IMMEDIATE; ours compares its
        real static ?TYPE_SPRITE@CGameObject@@2EB @0xC563E7 = 0x31,
        pefile-verified byte-equal -- compare-by-value, no planting):
        stubbed at the vtable slot +4.  Exe anchor 0x599A50 = the exe's
        real GetShare -- mapped code 0x509B80 never executes (it uses
        GetDeny); ours hooks its real virtual GetObjectType 0x5993B0.
    type != TYPE_SPRITE (0x509be4 jne): straight to ReleaseDeny.
    m_pSearchRequest == NULL (0x509beb jne not taken):
        pObject->SetTarget(m_ptTarget, FALSE) via vtable slot +0xB8
        (0x509bf8 call dword ptr [edx+0xb8]; args &this+0xC point --
        SAME this block both sides -> compares unmasked -- and 0).
        Exe anchor 0x599E70 = the exe's real ReleaseShare, off-path.
        Ours hooks its real virtual SetTarget(CPoint const&, BOOL)
        0x5F42E0 -- so ours' planted vtable equals its true vtable
        content at the two live slots.
    m_pSearchRequest != NULL (0x509c00): DIRECT non-virtual call
        0x707D40 SetTarget(CSearchRequest*, BOOL, BYTE) with (pReq, 0,
        front): front is CLEAN on both sides (exe xor ecx,ecx / mov cl
        [esi+0x18]; ours movzx byte [esi+0x18]); ours' thunk
        0x41C71F -> its real 0x5F4030 -- stubbed both sides at the
        direct target.
    ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE) 0x59A010
        (0x509c33) runs on EVERY SUCCESS path (type-mismatch included),
        never on non-SUCCESS; flags CLEAN on both sides (exe xor
        edx,edx / mov dl 0x509c21; ours movzx 0x693abf) -> no mask.

ours (src/CMessage.cpp CMessage51::Run): same shape; GetDeny/
ReleaseDeny/SetTarget(search) stubbed at their ('map', ...) addresses;
GetObjectType/SetTarget(point) dispatched through the planted fake
vtable (slots +4 / +0xB8, remaining slots 0xDEADBEEF sentinel); the
g2 seam's outlined GetObjectGame/GetObjectArray accessors run REAL
unstubbed (trivial-accessor rule, c432a10/c503e60 precedent).

Seams: g2.plant_g2 dual-plants chitin -> CInfGame -> +0x372C array
(inp['tstop']/inp['tcast'] planted 0 -- this function has no time-stop
gate); game_pad makes ours' outlined accessors land on game + 0x372C
exactly like the exe's inline lea.  Sprite blob: only its vtable
pointer is read, so the plant is the pointer + the fake vtable; the
search blob is a value-passed sentinel only.

this is allocated 0x40 (exe fields end 0x19, ours the same + padding;
Run only READS this).  Returns 'void'.

SETS cover:
  point        NULL m_pSearchRequest, sprite typed 0x31: GetDeny
               SUCCESS first try -> vtable+0xB8 SetTarget(&m_ptTarget,
               0) -> ReleaseDeny (the common path).
  search       non-NULL m_pSearchRequest: direct SetTarget(pReq, 0,
               front=3) instead of the vtable call, still ReleaseDeny.
  not-sprite   GetObjectType returns 0x20: NO SetTarget of either
               shape, ReleaseDeny STILL runs (0x509be4 jne target).
  retry        SHARED(4) then DENIED(5) then SUCCESS: three GetDeny
               recordings, one body pass.
  deny-fail    GetDeny DELETED(2): plain epilogue -- NO SetTarget, NO
               ReleaseDeny (0x509bd7 jne).
  edges        id 0xFFFFFFFF, front 0xFF, &m_ptTarget = (-1, INT_MIN)
               through the search path.
"""

import struct
from pathlib import Path

THIS_SIZE = 0x40

CASE = {
    'name': 'CMessage51::Run',
    'short': 'CMessage51::Run',
    'exe': 0x509B80,
    'ours': 'CMessage51::Run',
    'convention': 'thiscall',
    'this_class': 'CMessage51',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_ptTarget', 'm_pSearchRequest',
                'm_frontList'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (Deny chain)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'reldeny_orig': 0x59A010,
        'reldeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        # vtable slot +4 type check: exe hooks GetShare 0x599A50 (mapped,
        # never executed by 0x509B80); ours hooks its real virtual.
        'gettype_orig': 0x599A50,
        'gettype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        # vtable slot +0xB8 SetTarget(CPoint const&, BOOL): exe hooks
        # ReleaseShare 0x599E70 (off-path); ours its real virtual.
        'stpoint_orig': 0x599E70,
        'stpoint_ours': ('map', '?SetTarget@CGameSprite@@UAEXABVCPoint@@H@Z'),
        # SetTarget(CSearchRequest*, BOOL, BYTE): NON-virtual, exe direct
        # 0x707D40 / ours direct thunk -> 0x5F4030.
        'stsearch_orig': 0x707D40,
        'stsearch_ours': ('map', '?SetTarget@CGameSprite@@QAEXPAVCSearchRequest@@HE@Z'),
    },
    'returns': 'void',
}

W = dict(id=0x1234, sprite_type=0x31, search=False, front=3,
         tx=100, ty=-200, share=(), tstop=0, tcast=0)

SETS = {
    # NULL search: vtable+0xB8 SetTarget(&m_ptTarget, 0) + ReleaseDeny
    'point': dict(W),
    # non-NULL search: direct SetTarget(pReq, 0, front), still ReleaseDeny
    'search': dict(W, search=True),
    # type 0x20 != TYPE_SPRITE: no SetTarget, ReleaseDeny still runs
    'not-sprite': dict(W, sprite_type=0x20),
    # SHARED(4) -> DENIED(5) -> SUCCESS: three GetDeny recordings
    'retry': dict(W, share=(4, 5)),
    # DELETED(2): epilogue only -- no SetTarget, NO ReleaseDeny
    'deny-fail': dict(W, share=(2,)),
    # boundaries: id -1, front byte 0xFF, (-1, INT_MIN) point, search path
    'edges': dict(W, id=0xFFFFFFFF, front=0xFF, tx=-1, ty=-2**31,
                  search=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        g2offs = None

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    sprite = blk_alloc(0x40)   # fetched object; only its vtable ptr read
    vtbl = blk_alloc(0x100)    # fake vtable: +4 typecheck, +0xB8 point
    search = blk_alloc(0x20)   # CSearchRequest* sentinel, passed by value

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)   # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen listing offsets (b80.txt 0x509b9e/0x509bf4/0x509be6/
        # 0x509c02)
        assert off['m_targetId'] == 4
        assert off['m_ptTarget'] == 0xC
        assert off['m_pSearchRequest'] == 0x14
        assert off['m_frontList'] == 0x18
    m.set_this(off['m_targetId'], struct.pack('<I', inp['id']))
    m.set_this(off['m_ptTarget'], struct.pack('<ii', inp['tx'], inp['ty']))
    m.set_this(off['m_pSearchRequest'],
               struct.pack('<I', search if inp['search'] else 0))
    m.set_this(off['m_frontList'], struct.pack('<B', inp['front']))

    # chitin -> CInfGame -> +0x372C array on both sides (tstop/tcast
    # planted 0; no time-stop gate in 0x509B80)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)

    # fake vtable: only the two slots the exe's displacements name
    # ([eax+4] / [edx+0xb8]) hold real per-side stub anchors; the rest
    # is a loud sentinel.  ours' anchors ARE its true virtual targets,
    # so ours' plant equals its real vtable content.
    slots = {0x4: addrs['gettype_' + side], 0xB8: addrs['stpoint_' + side]}
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(sprite, struct.pack('<I', vtbl))

    # stack slot 2 (after this) = &pSprite; the stub writes the sprite
    # through each side's real &out pointer.  masks: flags arg at BYTE
    # width (ours pushes ecx dirty, exe xor-clears edx); &out is a
    # per-side stack local (exe frameless E-4 vs ours ebp-4) -> masked;
    # id/timeout compare in full.
    hit = {'writes': [(2, [sprite])], 'ret': 0}
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['share']:
        gd['rets'] = list(inp['share'])   # SHARED/DENIED/DELETED scripting
    m.add_stub(gd)
    # ReleaseDeny flags CLEAN both sides (exe xor edx,edx; ours movzx)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['reldeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    # type check through vtable slot +4: receiver = the fetched sprite
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['gettype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['sprite_type']}})
    # vtable slot +0xB8: receiver = sprite, args &m_ptTarget (same this
    # block both sides) and 0
    m.add_stub({'name': 'CGameSprite::SetTarget(point)', 'kind': 'code',
                'addr': addrs['stpoint_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # direct non-virtual SetTarget(CSearchRequest*, BOOL, BYTE):
    # (pReq, 0, front), all clean on both sides
    m.add_stub({'name': 'CGameSprite::SetTarget(search)', 'kind': 'code',
                'addr': addrs['stsearch_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m
