"""0x5140D0 CMessage97::Run -- the subtype-97 "run area script" message,
differential against our port (src/CMessage.cpp:26089).

exe (listing /tmp/task97-nsb9k/exe-5140d0.txt): loop over
g_pBaldurChitin[0x8cf6dc]->m_pObjectGame[+0x1c54]->objectArray[+0x372c]:
GetShare(m_targetId, THREAD_ASYNCH const [0x851873], &pObject, -1) with the
share-retry loop (rc == SHARED [0x851870] / DENIED [0x851871] -> retry,
rc != SUCCESS [0x85186c] -> straight out, NO ReleaseShare).  On SUCCESS:
pObject->vtable[+4] GetObjectType, `cmp al, 0x31` (TYPE_SPRITE immediate);
sprite arm: operator new 0x28, the CAIScript ctor chain (0x78a960 base +
0x7fb239 typed-list, both REAL here), CResRef(BYTE*) temporaries 0x78a9d0
(whose callee 0x78ac50 copies AND uppercases -- the exe's MakeUpper lives
inside its CResRef byte-pointer ctor), SetResRef (0x514220 -> 0x78ac30 copy
into pScript->m_cResRef), Read(temp2, TRUE) `call 0x40f160`, SetScript via
the sprite vtable slot +0x94 (WORD m_nScript [esi+0xc], pScript), then
ReleaseShare on the way out.

ours (0x690520): same shape -- g_pBaldurChitin map symbol -> real leaf
getter GetObjectGame 0x48e380 -> real getter GetObjectArray 0x63a490
(objectArray EMBEDDED at ours' CInfGame+0x36dc, exe +0x372c -- hence the
masked GetShare/ReleaseShare receivers), same retry loop against ours' own
rc globals (map symbols ?SUCCESS/?SHARED/?DENIED@CGameObjectArray@@2EB,
?THREAD_ASYNCH read live per image), TYPE_SPRITE global 0xc52483 (asserted
== 0x31), ONE merged CAIScript ctor 0x4768a0 (real -- it zero-fills
+0x10..+0x24 and stores the list vptr itself, where the exe's two-step
chain + Run-inline stores write the same bytes in a different order, so
the verdict rides the EQUAL(state,layout) fallback: final bytes equal,
call seq equal), explicit MakeUpper 0x6ec1e0 (pure loop, real) +
CResRef::operator= 0x6ebc80 (real, via GetResRef leaf) reaching the same
m_cResRef bytes, Read through the same by-value-CResRef+BOOL ABI, SetScript
vcall, ReleaseShare.

Stubbed both sides: GetShare/ReleaseShare (seam into the object array,
receivers masked), GetObjectType/SetScript (dispatch through a planted
fake sprite vtable: vptr at the GetShare-returned sprite -> this+FAKE_VT,
slots +4 / +0x94), operator new (bump_new: zero-fill recorded; sizes
really are 0x28 on both sides so the size arg stays raw), Read (the
out-of-scope script engine body).  Read's by-value CResRef stack args are
compared by VALUE, so the uppercase transform itself is under test: both
sides must hand Read the uppercased bytes of m_resScript.  The rc byte
values (SUCCESS=0, SHARED=4, DENIED=5, THREAD_ASYNCH=0) are read out of
each loaded image at build time -- exe const table at 0x85186c.., ours
from its .data globals -- never hard-coded.
"""

import struct
from pathlib import Path

import layout

# exe call sites / data (listing-verified in /tmp/task97-nsb9k/exe-5140d0.txt)
EXE_GBPBC = 0x8CF6DC         # g_pBaldurChitin variable          0x5140ea-ish
EXE_POG = 0x1C54             # CBaldurChitin::m_pObjectGame offset
EXE_OBJARRAY = 0x372C        # CInfGame objectArray (inline lea)  0x51410c
EXE_GETSHARE = 0x599A50      # direct call                       0x514112
EXE_RELEASE = 0x599E70       # direct call                       0x5141e4+call
EXE_READ = 0x40F160          # ILT thunk hit first               0x5141cb
EXE_NEW = 0x7FC95B           # VC6 allocator                     0x514159
# exe const rc table (.rdata bytes, read live in build)
EXE_RC = {'SUCCESS': 0x85186C, 'SHARED': 0x851870, 'DENIED': 0x851871,
          'THREAD_ASYNCH': 0x851873}
RC_FAIL = 0x42               # neither SUCCESS/SHARED/DENIED -> no ReleaseShare
V_GETTYPE = 0x4              # CGameObject vtable slot (both sides)
V_SETSCRIPT = 0x94           # CGameSprite vtable slot (both sides)
FAKE_VT = 0x100              # fake vtable pocket inside this, past our_end
CHITIN_SZ = 0x1C60           # CBaldurChitin (m_pObjectGame at 0x1c54)
GAME_SZ = 0x4B50             # CInfGame (objectArray inside)

CASE = {
    'name': 'CMessage97::Run',
    'short': 'RunMessage97',
    'exe': 0x5140D0,
    'ours': ('map', '?Run@CMessage97@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessage97',
    'this_size': 0x200,
    'field_mapped': True,
    # ctor vptrs (exe 0x847d8c/0x85f9a0 vs ours 0xc43c68) are own-image
    # pointers into the new'd block -- normalize so the state compare asks
    # "vptr stored at +0xC", not "which image's table"
    'vptr_norm': True,
    'returns': 'void',
    'members': ('m_targetId', 'm_nScript', 'm_resScript'),
    'extra': {
        'pbc_orig': EXE_GBPBC,
        'pbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rc_suc_orig': EXE_RC['SUCCESS'],
        'rc_suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'rc_shr_orig': EXE_RC['SHARED'],
        'rc_shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'rc_den_orig': EXE_RC['DENIED'],
        'rc_den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'rc_thr_orig': EXE_RC['THREAD_ASYNCH'],
        'rc_thr_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # exe has no TYPE_SPRITE global (`cmp al, 0x31` immediate 0x51414f)
        'rc_typ_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'gs_orig': EXE_GETSHARE,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rl_orig': EXE_RELEASE,
        'rl_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rd_orig': EXE_READ,
        'rd_ours': ('map', '?Read@CAIScript@@QAEXVCResRef@@H@Z'),
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        # ours' MakeUpper tail zero-fills through the import thunk
        # (vcruntime memset: call jmp [slot] -- must be an 'iat' stub or
        # the slot's raw file value is jumped through)
        'memset_ours': ('import', 'memset'),
    },
}

W = dict(tgt=0x1234, nscript=2, res=b'ar1000\0\0',
         rcs=('SHARED', 'DENIED', 'SUCCESS'), type=0x31)

SETS = {
    # full retry loop: SHARED + DENIED then SUCCESS, sprite path to the end
    'retry-loop': dict(W),
    # one retry then through, still the sprite arm
    'denied-once': dict(W, rcs=('DENIED', 'SUCCESS')),
    # SUCCESS but the object is no sprite: new/ctor/Read/SetScript skipped
    'success-nonsprite': dict(W, rcs=('SUCCESS',), type=0x2F),
    # a non-success rc on the first GetShare: straight out, NO ReleaseShare
    'fail-no-release': dict(W, rcs=(RC_FAIL,)),
    # different id / script index / resref bytes (uppercase proof)
    'fields-varied': dict(W, tgt=0x7F, nscript=5, res=b'ar4103\0\0'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(CHITIN_SZ)
    game = blk_alloc(GAME_SZ)
    sprite = blk_alloc(0x30)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    off = ctx['off'][side]
    if side == 'orig':
        # the exe listing reads these offsets inline
        assert off['m_targetId'] == 4
        assert off['m_nScript'] == 0xC
        assert off['m_resScript'] == 0x10
        assert EXE_POG == 0x1C54 and EXE_OBJARRAY == 0x372C
    assert (ctx.get('our_end') or 0) <= FAKE_VT
    assert FAKE_VT + V_SETSCRIPT + 4 <= size

    # message state: the three members Run reads
    m.set_this(off['m_targetId'], pack('<i', inp['tgt']))
    m.set_this(off['m_nScript'], pack('<H', inp['nscript']))
    m.set_this(off['m_resScript'], inp['res'].ljust(8, b'\0'))

    # chitin -> game seam (c711d90 pattern), per-side live offset
    pdb = Path(pe.path).with_suffix('.pdb')
    pog = EXE_POG if side == 'orig' else \
        layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    assert pog < CHITIN_SZ
    m.uc.mem_write(addrs['pbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + pog, pack('<I', game))

    # the sprite GetShare will hand back: vptr -> the fake table inside
    # this, slots +4 GetObjectType and +0x94 SetScript -- BOTH sides
    # dispatch through the same planted slots
    m.uc.mem_write(sprite, pack('<I', this + FAKE_VT))
    m.uc.mem_write(this + FAKE_VT + V_GETTYPE, pack('<I', STUB_PAGE + V_GETTYPE))
    m.uc.mem_write(this + FAKE_VT + V_SETSCRIPT,
                   pack('<I', STUB_PAGE + V_SETSCRIPT))

    # rc bytes live out of each image; TYPE_SPRITE: exe compares the
    # immediate 0x31, ours a global that must hold the same byte
    rc = {k: m.uc.mem_read(addrs['rc_' + sfx + '_' + side], 1)[0]
          for k, sfx in (('SUCCESS', 'suc'), ('SHARED', 'shr'),
                         ('DENIED', 'den'), ('THREAD_ASYNCH', 'thr'))}
    if side == 'ours':
        # exe compares the immediate 0x31; ours' global must hold the same
        assert m.uc.mem_read(addrs['rc_typ_ours'], 1)[0] == 0x31
    rcs = list(inp['rcs'])
    rets = [rc.get(r, r) if isinstance(r, str) else r for r in rcs]
    rets_writes = [[(2, [sprite])] if r == 'SUCCESS' else [] for r in rcs]
    if side == 'orig':
        assert rc['SUCCESS'] == 0 and rc['SHARED'] == 4 and rc['DENIED'] == 5 \
            and rc['THREAD_ASYNCH'] == 0

    # the object-array seam: receivers masked (exe leas game+0x372c, ours
    # its embedded +0x36dc through the real getter); scripted per-call rc
    # sequence drives the retry loop, the SUCCESS call writes *out
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                # flag arg (idx 2) masked: ours' `mov ecx,eax` (game) then
                # `mov cl,[THREAD_ASYNCH]` pushes (game & ~0xff) | flag --
                # garbage in the upper bytes the callee never reads
                # (exe's `mov dl,[...]` happens to have edx=0 there)
                'arg_masks': [0, None, 0, None, None],
                'rets': rets, 'rets_writes': rets_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rl_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # sprite dispatch through the planted table; receiver raw (sprite)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + V_GETTYPE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['type']]})
    m.add_stub({'name': 'CGameSprite::SetScript', 'kind': 'code',
                'addr': STUB_PAGE + V_SETSCRIPT, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    # the 0x28 CAIScript block: bump_new zero-fills + records; sizes are
    # 0x28 on both sides so the arg stays raw as size parity proof.  The
    # ctor chain behind it runs REAL on both sides (exe 0x78a960+0x7fb239
    # vs ours' merged 0x4768a0) -- unrecorded calls, compared writes.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    if side == 'ours':      # the exe's ctor uppercases inline; ours' loop
        # ends in a CRT memset through the import-lib thunk jmp [slot]
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': addrs['memset_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    # Read: the script-engine body is out of scope; the by-value CResRef
    # stack args are compared by VALUE -- the uppercase transform lands here
    m.add_stub({'name': 'CAIScript::Read', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    return m
