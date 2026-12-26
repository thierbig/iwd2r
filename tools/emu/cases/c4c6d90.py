"""0x4C6D90 CGameJournal::ChangeEntry(STRREF strRef, CString szNewText) -> void.

The chapter-scoped forwarding wrapper (survey row; ours
src/CGameJournal.cpp:414).  Listing 0x4c6d90..0x4c6e16 (exe, SEH
prologue verified) vs ours:

    nChapter  = g_pBaldurChitin->                [0x8cf6dc] BOTH sides;
                m_pEngineJournal->m_nChapter     [baldur+0x1C6C] load +
                                                [j+0x442] load INLINED
                                                both sides (no getters)
    nCharacter= g_pBaldurChitin->                (exe) INLINED load
                GetObjectGame()->                [baldur+0x1C54] at
                GetCharactersControlled()        0x4c6dbb vs ours REAL
                                                CBaldurChitin::GetObjectGame
                                                0x48d420 -- ours-only
                                                inline_ok, VALUE pinned by
                                                rets (objgame blk) flowing
                                                into the recorded gctl
                                                receiver on both sides
                                                (c424180 rule)
    tmp = CString(szNewText)                     copy ctor (exe
                                                0x7fc98f ret 4 / ours
                                                ??0CString@@QAE@ABV0@@Z):
                                                receiver = the reserved
                                                4-arg param slot, arg =
                                                &the by-value param --
                                                BOTH lanes frame-stack
                                                (exe lea [esp+0x2c] at
                                                0x4c6dd9) -> masked
                                                (c425c10 receiver-mask
                                                rule)
    ChangeEntry(strRef, tmp, nChapter,           4-arg (exe 0x4c6e20 /
    nCharacter)                                  ours
                                                ?ChangeEntry@CGameJournal@@
                                                QAEXIVCString@@HE@Z),
                                                thiscall ret 16 pops its
                                                4 args; recorded lanes
                                                this/strRef/nChapter +
                                                nCharacter, temp slot
                                                masked
    ~CString() on the szNewText                  dtor (exe 0x7fcc1a /
    param copy (callee destroys                  ours ??1CString@@QAE@XZ)
    its by-value param, ret 8)                   receiver = &param, frame
                                                stack -> masked

Comparison surface = stub stream (gctl ret byte, ctor/dtor pairing
around the fwd call) + the recorded fwd this/strRef/nChapter lanes.
No stores anywhere in the body outside the dropped stack region: the
scope slot, the nCharacter byte spill, the temp-ptr spill and the
param-object writes all land on the emulated stack (machine.py drops
the stack region on both sides).

Dropped lane: the upper 3 bytes of the exe's nCharacter dword -- exe
reloads the byte spill slot as a dword (0x4c6dd2) and the slot is the
saved-this spill, so they carry this-bits; ours reloads its own slot.
The low byte (the only one the callee can use) is pinned via the gctl
rets on both sides.

Plants: g_pBaldurChitin (exe 0x8CF6DC, live-asserted map symbol), the
engine-journal object (m_nChapter planted at exe 0x442 / live ours
offset), m_pObjectGame (NULL or an objgame blk), a 4-byte CString
object at cstr (never dereferenced -- ctor/dtor stubbed), strRef
scalar through blk_alloc + set_arg, szNewText as a 'ref' block.

Expected verdicts: all three sets EQUAL -- same stub stream, no
non-stack writes on either side.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
EXE_JOURN_REL = 0x1C6C   # CBaldurChitin::m_pEngineJournal
EXE_OBJG_REL = 0x1C54    # CBaldurChitin::m_pObjectGame
EXE_MNCH_REL = 0x442     # engine journal::m_nChapter

CASE = {
    'name': 'CGameJournal::ChangeEntry',
    'short': 'CGameJournal-ChangeEntry',
    'exe': 0x4C6D90,
    'ours': ('map', '?ChangeEntry@CGameJournal@@QAEXIVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gctl': 0x5C1090,
        'gctl_ours': ('map', '?GetCharactersControlled@CInfGame@@QAEEXZ'),
        'ctor': 0x7FC98F,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'fwd': 0x4C6E20,
        'fwd_ours': ('map', '?ChangeEntry@CGameJournal@@QAEXIVCString@@HE@Z'),
        # ours-only: exe inlines the [baldur+0x1C54] load
        'objg_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    j_rel = obj_rel = mn_rel = None
    if side == 'ours':
        import layout
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        j_rel = bc['m_pEngineJournal'][0]
        obj_rel = bc['m_pObjectGame'][0]
        mn_rel = layout.our_offsets(pdb, 'CScreenJournal')['m_nChapter'][0]

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    baldur = blk_alloc(0x1D00)
    j_obj = blk_alloc(0x450)
    objgame = blk_alloc(0x40)
    cstr = blk_alloc(0x10)
    sr = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('strRef', sr, 4, 'val'),
                 ('szNewText', cstr, 4, 'ref')])
    m.set_arg('strRef', 0, struct.pack('<I', inp['strref']))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', baldur))
    m.uc.mem_write(baldur + (EXE_JOURN_REL if side == 'orig' else j_rel),
                   struct.pack('<I', j_obj))
    m.uc.mem_write(baldur + (EXE_OBJG_REL if side == 'orig' else obj_rel),
                   struct.pack('<I', objgame if inp['haveobj'] else 0))
    m.uc.mem_write(j_obj + (EXE_MNCH_REL if side == 'orig' else mn_rel),
                   struct.pack('<i', inp['chapter']))

    # -- stubs -------------------------------------------------------------
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': a('objg'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'rets': [objgame if inp['haveobj'] else 0],
                    'inline_ok': True})
    m.add_stub({'name': 'CInfGame::GetCharactersControlled', 'kind': 'code',
                'addr': a('gctl'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [inp['ctrl']]})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameJournal::ChangeEntry(4-arg)', 'kind': 'code',
                'addr': a('fwd'), 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, None, None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0]})
    return m


W = dict(strref=0xBEEF, chapter=2, ctrl=0x05, haveobj=True)

SETS = {
    # full path: journal read + gctl byte + ctor/fwd/dtor stream
    'full': dict(W),
    # different strRef/chapter/ctrl: value flow-through on every lane
    'alt-values': dict(W, strref=0x7FFFFFFF, chapter=0, ctrl=0xFF),
    # m_pObjectGame NULL: gctl receiver 0 both sides, no deref anywhere
    'null-objgame': dict(W, strref=0x1234, chapter=5, ctrl=0x21,
                         haveobj=False),
}
