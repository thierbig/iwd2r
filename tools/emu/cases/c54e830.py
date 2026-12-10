"""emu case 0x54E830 CTiledObject::Initialize (ours 0x7E03C0).

void CTiledObject::Initialize(CResWED* pResWed, CResRef resID, POSITION
posAreaList, WORD wInitialState): store m_pResWed = pResWed and
m_posAreaList = posAreaList before the scan (all paths), take the WED's
tiled-object table (CResWED::GetTiledObjects, gated on m_bParsed) and
count (GetNumTiledObjects), linear-scan the 0x1A-stride
WED_TiledObject_st entries comparing the resID ARGUMENT (canonicalized:
uppercased) with each entry's resID; on a match store the index in
m_nWedIndex.  After the scan copy resID into m_resId via the plain
CResRef copy operator= (again on all paths, BEFORE the exhaust check),
then on exhaust assert (CUtil::UtilAssert, noreturn both sides) leaving
m_nWedIndex untouched.  Otherwise set m_wAIState = (WORD)wInitialState
and m_wRenderState = 1, and if the index != -1 clear bit 1 (& 0xFD) of
the first nNumPrimaryPolys wall-poly flag bytes at parsed +
nOffsetToPrimaryPolys + 8 + 18*i (skipped when the count is the 0xFFFF
sentinel or 0) and set bit 1 (| 2) of the first nNumSecondaryPolys flag
bytes at parsed + nOffsetToSecondaryPolys + 8 + 18*i (same skips).
Source parity verified arm-for-arm (exe
/tmp/task97-nsb9h/exe-54E830.txt, ours
/tmp/task97-nsb9h/ours-7e03c0.txt).

Deltas vs SetNewResWED (c54e980): the scan compares the resID ARGUMENT
against the entries (not this->m_resId); m_posAreaList is stored up
front; m_resId is copied from the argument after the scan on all paths;
the assert fires on scan exhaust (index == count) rather than only
no-match -- identical condition, the loop leaves m_nWedIndex untouched
when no entry matches; and m_wAIState is stored (word width) alongside
m_wRenderState = 1.

Waivers (both sides listing-verified):

1. Assert-arm source metadata: on the exhaust/no-match arm the exe
   pushes UtilAssert(0xba, 0x8ae524, 0x8a636c, 0x8ae56c) (line/file/
   expr literals, 0x54e8c2-0x54e8d8) while ours pushes (0x8f, 0xc732bc,
   0xc43bfc, 0xc73358) (0x7e04e0..).  Line numbers and string-literal
   addresses are source metadata that differ by construction between
   independently compiled sources; the stub is noreturn on both sides
   with arg_masks [0, 0, 0, 0] so the termination zeroes all four
   slots.  The exe's dead post-assert store `mov dword [edi],-1`
   (0x54e8dd) and ours' int3 never execute under the noreturn stub;
   the BEHAVIOR -- terminate on exhaust with m_nWedIndex,
   m_wAIState/m_wRenderState and the wall-poly flags untouched (only
   m_pResWed, m_posAreaList and the m_resId copy stored) -- is pinned
   by the sets.
2. Natively-run callees: everything but the assert runs as real code on
   BOTH sides -- exe CResRef ctor 0x78A960 / canonicalize+copy
   0x78AC50 / plain copy operator= 0x78AC30 (two-dword copy into this
   and the sret slot, ret 8) / table getters 0x4012A0 (GetTiledObjects)
   + 0x401150 (GetNumTiledObjects); ours ctor ??0CResRef@@QAE@XZ
   0x6EBCF0 (ILT 0x40E5E3) / decode operator= 0x6EBDB0 (0x40427D,
   canonicalizer 0x6EC260) / copy operator=
   ??4CResRef@@QAE?AV0@ABV0@@Z 0x6EBD00 (0x409F98; routes through the
   no-op GetResRef 0x6EC160 `mov eax,ecx; ret`, then the same two-dword
   copy into this and the sret slot, ret 8) / operator== 0x6EBE60
   (0x409F52) / getters GetTiledObjects 0x6ED8F0 (0x40B2B7) +
   GetNumTiledObjects 0x6ED730 (0x419A38).  The exe compares the resID
   argument inline (two dword compares against the decoded entry name,
   0x54e876-0x54e889) while ours calls its real CResRef::operator==
   with &resID -- behaviorally identical (same two-dword compare), and
   it runs natively on our side with no recorded side effects, so no
   stub/waiver is needed.  Ours' canonicalizer only reaches its memset
   import on a NUL byte; every fixture name is 8 non-NUL chars, so the
   NUL path stays unexercised.
3. Frame-shape differences are inert: ours carries the /GS security
   cookie prologue/epilogue and keeps its locals at [ebp-...] vs the
   exe's [esp+...] -- all stack traffic, untracked; identical stack
   layouts give identical local addresses on both sides.  The scan loop
   is top-tested in the exe (`add esi,0x1a; inc ebx; and/cmp; jae`
   0x54e88a) and bottom-tested in ours (`inc edi; add esi,0x1a;
   movzx/cmp; jb` 0x7e041e); the flag loops likewise (exe reads the
   flag byte into bl and stores separately, ours uses `and byte [..],
   0xfd` / `or byte [..], 2` memory operands with a top-tested count
   guard) -- same iteration counts and same byte writes.
4. Ours offsets are PDB-read in build() and asserted equal to the exe
   literals: CTiledObject m_nWedIndex 0 / m_pResWed 4 / m_wAIState 8 /
   m_wRenderState 0xA / m_posAreaList 0xC / m_resId 0x10 (sizeof 0x18),
   WED_TiledObject_st resID 0 / nNumPrimaryPolys 0xE /
   nNumSecondaryPolys 0x10 / nOffsetToPrimaryPolys 0x12 /
   nOffsetToSecondaryPolys 0x16 (stride 0x1A), CResWED m_pHeader 0x50 /
   m_bParsed 0x68, CResRef 8 bytes.  No packing drift in any member
   this function touches.
5. The by-value CResRef argument rides the stack as two dwords on both
   sides (exe [esp+0x28]/[esp+0x2c], ours [ebp+0xc]/[ebp+0x10]; ret
   0x14 = 4 + 8 + 4 + 4); the case passes it as two adjacent 4-byte
   slots holding the 8 name bytes, so &resID is a valid 8-byte CResRef
   for ours' native operator== / copy operator=.  wInitialState is read
   as a WORD on both sides (exe `mov dx,word [esp+0x34]`, ours
   `mov ax,word [ebp+0x18]`); set 'state-garbage-upper' seeds garbage
   in the upper half to pin the word-width store.
"""

import struct

# exe listing literals (/tmp/task97-nsb9h/exe-54E830.txt).
EXE_IDX_OFF = 0x0      # m_nWedIndex, LONG (dword store, canary on assert)
EXE_WED_OFF = 0x4      # m_pResWed, CResWED*
EXE_AI_OFF = 0x8       # m_wAIState, WORD store of wInitialState
EXE_RS_OFF = 0xA       # m_wRenderState, WORD (set to 1)
EXE_POS_OFF = 0xC      # m_posAreaList (stored before the scan, all paths)
EXE_RES_OFF = 0x10     # m_resId, CResRef (plain copy of the argument)
EXE_WEDHDR_OFF = 0x50  # CResWED::m_pHeader -> parsed blob
EXE_PARSED_OFF = 0x68  # CResWED::m_bParsed (demand gate)
# WED_TiledObject_st member offsets (PDB = exe, stride 0x1A).
EXE_T_RES = 0x0
EXE_T_PRIM = 0xE       # nNumPrimaryPolys (& 0xFD loop)
EXE_T_SEC = 0x10       # nNumSecondaryPolys (| 2 loop)
EXE_T_OPRIM = 0x12     # nOffsetToPrimaryPolys
EXE_T_OSEC = 0x16      # nOffsetToSecondaryPolys
EXE_ASSERT = 0x780C00

TABLE_OFF = 0x40       # parsed + 0x18 points here (parsed+[parsed+0x18])
OFF_PRIM = 0x140       # entry nOffsetToPrimaryPolys value (rel to parsed)
OFF_SEC = 0x240        # entry nOffsetToSecondaryPolys value
N_ENTRIES = 3

# ours: PDB-read in build() and asserted against these exe literals.
OURS_EXPECTED = (EXE_IDX_OFF, EXE_WED_OFF, EXE_AI_OFF, EXE_RS_OFF,
                 EXE_POS_OFF, EXE_RES_OFF, EXE_T_RES, EXE_T_PRIM,
                 EXE_T_SEC, EXE_T_OPRIM, EXE_T_OSEC)
OURS_WED_EXPECTED = (EXE_WEDHDR_OFF, EXE_PARSED_OFF)

CASE = {
    'name': 'CTiledObject::Initialize',
    'short': 'spawn init: m_pResWed/m_posAreaList stores, resID scan over '
             'the parsed tiled-object table (m_nWedIndex or UtilAssert), '
             'm_resId = resID copy, m_wAIState/m_wRenderState=1, primary '
             '&=0xFD / secondary |=2 wall-poly flag loops',
    'exe': 0x54E830,
    'ours': ('map',
             '?Initialize@CTiledObject@@QAEXPAVCResWED@@VCResRef@@'
             'PAU__POSITION@@G@Z'),
    'convention': 'thiscall',
    'this_class': 'CTiledObject',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'assert_orig': EXE_ASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}

_OURS = {}


def _to_offsets(side, pe):
    """CTiledObject/WED_TiledObject_st offsets, ours PDB-read with
    asserts (waiver 4)."""
    if side not in _OURS:
        if side == 'orig':
            _OURS[side] = OURS_EXPECTED + OURS_WED_EXPECTED
        else:
            from pathlib import Path
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            to = layout.our_offsets(pdb, 'CTiledObject')
            two = layout.our_offsets(pdb, 'WED_TiledObject_st')
            got = (to['m_nWedIndex'][0], to['m_pResWed'][0],
                   to['m_wAIState'][0], to['m_wRenderState'][0],
                   to['m_posAreaList'][0], to['m_resId'][0],
                   two['resID'][0], two['nNumPrimaryPolys'][0],
                   two['nNumSecondaryPolys'][0],
                   two['nOffsetToPrimaryPolys'][0],
                   two['nOffsetToSecondaryPolys'][0])
            assert got == OURS_EXPECTED, \
                'CTiledObject/WED_TiledObject_st offsets drift vs exe: ' \
                '%s' % (got,)
            assert to['m_resId'][1] == 8, to['m_resId']
            assert two['nOffsetToSecondaryPolys'][0] + \
                two['nOffsetToSecondaryPolys'][1] == 0x1A, \
                'WED_TiledObject_st stride drift: %s' % (two,)
            wed = layout.our_offsets(pdb, 'CResWED')
            wgot = (wed['m_pHeader'][0], wed['m_bParsed'][0])
            assert wgot == OURS_WED_EXPECTED, \
                'CResWED offsets drift vs exe: %s' % (wgot,)
            _OURS[side] = got + wgot
    return _OURS[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO  # per side: identical fixture addresses both sides
    (idx_off, wed_off, ai_off, rs_off, pos_off, res_off,
     t_res, t_prim, t_sec, t_oprim, t_osec, hdr_off, parsed_off) = \
        _to_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    wed = blk_alloc(0x70)     # fake CResWED: only m_pHeader/m_bParsed read
    parsed = blk_alloc(0x300)  # parsed blob: count, table offset, flags
    arg_wed = blk_alloc(4)
    arg_res_lo = blk_alloc(4)  # by-value CResRef: two adjacent dwords
    arg_res_hi = blk_alloc(4)  # (waiver 5)
    arg_pos = blk_alloc(4)
    arg_state = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pResWed', arg_wed, 4, 'val'),
                 ('resID_lo', arg_res_lo, 4, 'val'),
                 ('resID_hi', arg_res_hi, 4, 'val'),
                 ('posAreaList', arg_pos, 4, 'val'),
                 ('wAIState', arg_state, 4, 'val')])
    name = inp['res'].encode()
    assert len(name) == 8 and b'\0' not in name, inp['res']
    m.set_arg('pResWed', 0, struct.pack('<I', wed))
    m.set_arg('resID_lo', 0, name[:4])
    m.set_arg('resID_hi', 0, name[4:])
    m.set_arg('posAreaList', 0, struct.pack('<I', inp['pos']))
    m.set_arg('wAIState', 0, struct.pack('<I', inp['state']))

    # this: pre-store canaries -- m_nWedIndex 0x999 (untouched on the
    # assert path), m_wAIState 7 / m_wRenderState 0x33 / m_posAreaList
    # 0x1234 / m_resId 'SEEDRES1' all differ from the arguments so the
    # stores are pinned (m_posAreaList and the m_resId copy happen on
    # the assert path too).
    m.set_this(idx_off, struct.pack('<i', 0x999))
    m.set_this(wed_off, struct.pack('<I', 0))
    m.set_this(ai_off, struct.pack('<H', 7))
    m.set_this(rs_off, struct.pack('<H', 0x33))
    m.set_this(pos_off, struct.pack('<I', 0x1234))
    m.set_this(res_off, b'SEEDRES1')

    # fake CResWED: m_pHeader -> parsed blob, m_bParsed = demand gate.
    m.uc.mem_write(wed + hdr_off, struct.pack('<I', parsed))
    m.uc.mem_write(wed + parsed_off, struct.pack('<I', inp['dem']))
    m.uc.mem_write(parsed, bytes(0x300))
    m.uc.mem_write(parsed + 0xC, struct.pack('<I', inp['count']))
    m.uc.mem_write(parsed + 0x18, struct.pack('<I', TABLE_OFF))

    # tiled-object entries: 8-char non-NUL names (waiver 2), per-entry
    # poly counts, identical poly-offset fields.
    table = parsed + TABLE_OFF
    for i, nm in enumerate(inp['names']):
        e = table + 0x1A * i
        m.uc.mem_write(e + t_res, nm.encode())
        m.uc.mem_write(e + t_prim, struct.pack('<H', inp['prim'][i]))
        m.uc.mem_write(e + t_sec, struct.pack('<H', inp['sec'][i]))
        m.uc.mem_write(e + t_oprim, struct.pack('<I', OFF_PRIM))
        m.uc.mem_write(e + t_osec, struct.pack('<I', OFF_SEC))

    # wall-poly flag bytes at parsed + off + 8 + 18*i: primary seeded
    # 0xFF (expect 0xFD where written), secondary seeded 0x00 (expect
    # 0x02 where written); the per-set counts gate which bytes change.
    for i in range(N_ENTRIES):
        m.uc.mem_write(parsed + OFF_PRIM + 8 + 0x1A * i, b'\xff')
        m.uc.mem_write(parsed + OFF_SEC + 8 + 0x1A * i, b'\x00')

    # CUtil::UtilAssert is noreturn on both sides; all four raw cdecl
    # args are line/string-literal source metadata (waiver 1).
    assert_masks = [0, 0, 0, 0]
    if side == 'orig':
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_orig'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'noreturn': True,
                    'arg_masks': assert_masks})
    else:
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_ours'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'noreturn': True,
                    'arg_masks': assert_masks})
    return m


_A = 'AAAAAAAA'
_C = 'CCCCCCCC'
_S = 'skulltrp'

SETS = {
    # baseline: match at index 0 -- 3 primary flags 0xFF->0xFD,
    # 2 secondary flags 0x00->0x02, m_wAIState -> 7,
    # m_wRenderState -> 1, m_resId = 'AAAAAAAA'.
    'found-first': dict(dem=1, count=3, res=_A, state=7, pos=0x5678,
                        names=(_A, _S, _C), prim=(3, 0, 0), sec=(2, 0, 0)),
    # lowercase entry vs uppercase resID argument: canonicalize transform
    # hits, match at index 1 -- 1 primary, 3 secondary.
    'found-lowercase': dict(dem=1, count=3, res='SKULLTRP', state=2,
                            pos=0x1111, names=(_A, _S, _C),
                            prim=(0, 1, 0), sec=(0, 3, 0)),
    # scan exhausts entries 0 and 1 first, match at index 2.
    'found-last': dict(dem=1, count=3, res=_C, state=0, pos=0x2222,
                       names=(_A, _S, _C), prim=(0, 0, 2), sec=(0, 0, 1)),
    # garbage upper half on wAIState: both sides read only the low WORD
    # (waiver 5) -- m_wAIState = 7, everything else as baseline.
    'state-garbage-upper': dict(dem=1, count=3, res=_A,
                                state=0xABCD0007, pos=0x5678,
                                names=(_A, _S, _C), prim=(3, 0, 0),
                                sec=(2, 0, 0)),
    # no match: both sides terminate at CUtil::UtilAssert (waiver 1) --
    # m_nWedIndex keeps its 0x999 canary, m_wAIState keeps 7,
    # m_wRenderState keeps 0x33, no flag writes; m_pResWed,
    # m_posAreaList and the m_resId copy WERE stored (all before the
    # exhaust check).
    'not-found': dict(dem=1, count=3, res='NOENTRY1', state=7, pos=0x5678,
                      names=(_A, _S, _C), prim=(3, 0, 0), sec=(2, 0, 0)),
    # count 0: scan skipped entirely -> assert path.
    'empty-wed': dict(dem=1, count=0, res=_A, state=7, pos=0x5678,
                      names=(_A, _S, _C), prim=(3, 0, 0), sec=(2, 0, 0)),
    # m_bParsed 0: both getters return 0 -> count 0 -> assert path.
    'no-demand': dict(dem=0, count=3, res=_A, state=7, pos=0x5678,
                      names=(_A, _S, _C), prim=(3, 0, 0), sec=(2, 0, 0)),
    # nNumPrimaryPolys 0xFFFF sentinel: primary loop skipped, secondary
    # loop still runs (2 flags).
    'skip-primary-ffff': dict(dem=1, count=3, res=_A, state=7, pos=0x5678,
                              names=(_A, _S, _C), prim=(0xFFFF, 0, 0),
                              sec=(2, 0, 0)),
    # nNumPrimaryPolys 0: primary loop skipped; secondary loop runs.
    'skip-primary-zero': dict(dem=1, count=3, res=_A, state=7, pos=0x5678,
                              names=(_A, _S, _C), prim=(0, 0, 0),
                              sec=(2, 0, 0)),
    # nNumSecondaryPolys 0: secondary loop skipped, primary loop runs.
    'skip-secondary-zero': dict(dem=1, count=3, res=_A, state=7,
                                pos=0x5678, names=(_A, _S, _C),
                                prim=(2, 0, 0), sec=(0, 0, 0)),
    # nNumSecondaryPolys 0xFFFF sentinel: secondary loop skipped.
    'skip-secondary-ffff': dict(dem=1, count=3, res=_A, state=7,
                                pos=0x5678, names=(_A, _S, _C),
                                prim=(2, 0, 0), sec=(0xFFFF, 0, 0)),
    # both counts 0: only the index store and the state/render stores
    # happen.
    'both-zero': dict(dem=1, count=3, res=_A, state=7, pos=0x5678,
                      names=(_A, _S, _C), prim=(0, 0, 0), sec=(0, 0, 0)),
}
