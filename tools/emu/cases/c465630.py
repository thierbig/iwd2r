"""Case 0x465630 -- CGameAIBase::DisplayString(CGameSprite*).

exe 0x465630 takes a sprite pointer, returns ACTION_ERROR (word at
0x8485ca) when it is NULL, then the TYPE_SPRITE-gated portrait block
(GetObjectType via the sprite's vtab slot+4, compared against the
constant byte at 0x84c507; for sprites: color index byte [edi+0x5ca]
-> ebx = [eax*4+0x85e8d8] RANGE_COLORS and GetNameRef 0x71f820), the
fetch (gbc inline lea [eax+0x1cac] -> Fetch 0x7941d0 BOOLEAN(UINT,
STR_RES&) on the STACK strRes at [esp+0x10]; strRes.cSound at +4, so
exe's pRes gate reads [esp+0x1c] = cSound+8 and m_nLooping reads
[esp+0x5c] = cSound+0x48 -- identical to ours' STR_RES/CSound layout),
then routes on sprite->m_typeAI.GetEnemyAlly() ([edi+0x24] byte, inline
in the exe):

  EA_PC (2):  exe 0x46571a gates the whole sound block on pRes != NULL
              (FIX B -- ours' old body played unconditionally); inside
              the gate: m_nLooping == 0 -> SetFireForget(TRUE)
              0x7a8f60, SetChannel 0x7aa4b0 (GetChannel 0x70f270 for
              sprites, 14 for others) and -- FIX A -- the ONE-ARG Play
              `push 0; lea ecx,[esp+0x18]; call 0x7a9b10` at 0x465762
              (ours' old body called the 4-arg Play 0x7a9db0).  Either
              way control reaches 0x46576d.
  else (3):   0x4657b4 has NO pRes gate: SetFireForget, SetChannel
              (GetChannel), and the positional 4-arg Play 0x7a9db0 at
              0x4657f4 with m_pos.x/m_pos.y (this+6, this+8).

Both arms share the tail: szText != "" via cdecl 0x7e7a54 (exe-only,
scripted rets -- ours may run its inline operator!= or the free
??9@YA_NABVCString@@PBD@Z 0x472fa0; both linkages answer identically
for the blob contents used here) and DisplayTextRef 0x43e0e0 on
gbc+0x4888 with (name, m_curAction.m_specificID [this+0x52c], rgbColor,
background, -1 from the dword cell 0x84c960, m_id [this+0x5c],
sprite->GetId() [edi+0x5c]); background is 0xd7c8a0 in the EA arm and
0xbed7d7 in the else arm.  Epilogue 0x46584d loads ACTION_DONE from
0x8485c4 into si and dtors the stack strRes (0x7a8e20 cSound,
0x7fcc1a szText; ours also runs its out-of-line CSound ctor/dtor --
exe inlines the CSound ctor and never calls a CSound dtor on this path
-- both dropped with inline_ok).

Conventions:
 1. Layout: exe offsets are planted on both sides; ours-side asserts
    guard the ones ours reads with REAL code: CGameObject::m_objectType
    0x4 / m_id 0x5C / m_pArea 0x12, m_curAction.m_specificID 0x52C,
    STR_RES.cSound 4, CSound.pRes 8, CSound.m_nLooping 72 (exe
    [esp+0x5c]), CCreatureFileHeader::m_colors 36.  CBaldurChitin's
    member offsets are NOT asserted -- GetTlkTable/GetBaldurMessage are
    stubbed ours-only with the exe lea displacements as ret values
    (exe inlines both lea [eax+0x1cac]/[eax+0x4888]).
 2. Lanes: TEXT (the szText blob behind Fetch's rets_writes) preseeds
    in the compared heap lane; the sprite stats block (STATS, only
    m_colors[2] at +38 is read) too.  fake vtab/gbc chain live outside
    in blk_alloc/mem_map(0x20000000).
 3. Fetch is fully scripted on BOTH sides: rets [1] plus rets_writes
    slot 1 (&strRes, masked out of the arg compare): 20 dwords covering
    strRes+0x00..+0x4c -- szText := TEXT blob, pRes := PRES, and
    m_nLooping := loop as the m_nLooping flip witness; everything
    between zeroed.  arg_masks [None, 0xFFFF, 0]: receiver (gbc+0x1cac,
    same value both sides -- ours via the GetTlkTable stub ret) and the
    UINT strref compared, the word-pushed strref masked at declared
    width, &strRes masked (stack addresses differ).
 4. Sound layer: SetFireForget/SetChannel/Play1/Play4/DisplayTextRef
    are COMPARED (callee choice is the FIX A/B proof: pre-fix ours
    calls play4 or fires the sound block on PRES == 0 and DIFFs; the
    committed body matches).  GetChannel is inline_ok on both sides --
    its scripted ret 7 feeds the compared SetChannel arg.  Ctor/dtor
    family inline_ok (compiler shape noise; strRes fields beyond the
    scripted Fetch writes are never read).
 5. Virtual dispatch: sprite+0 holds a fake vtab whose slot+4 E9-thunks
    to the GetObjectType scratch stub (rets [ot]); ours dispatches
    through the same planted vptr.  GetNameRef/GetChannel are
    non-virtual (QAE) -- stubbed at the direct exe addresses.
 6. GetId: exe reads [edi+0x5c] inline; ours calls the out-of-line
    CGameObject::GetId -- stubbed ours-only, inline_ok, ret = planted
    sid.  GetEnemyAlly: exe reads the [edi+0x24] byte inline; ours
    calls the out-of-line const method -- stubbed ours-only, ret =
    planted ea.  GetBaseStats: exe reads [edi+0x5ca] inline (its stats
    block is embedded in CGameSprite); ours calls GetBaseStats --
    stubbed ours-only, ret = STATS, and ours' real code reads
    STATS+38 (m_colors[2]).
 7. rgbColor is a compared payload with NO stub: both sides index their
    own binary's RANGE_COLORS table (exe 0x85e8d8 / ours
    CVidPalette::RANGE_COLORS map symbol) with the same planted color
    byte -- table parity comes free.
 8. Runtime-const cells 0x84c507 (TYPE_SPRITE), 0x84c960 (-1),
    0x8485c4 (ACTION_DONE), 0x8485ca (ACTION_ERROR) are NOT planted:
    the emu-loaded images arbitrate them (c460300 precedent for
    0x8485c4).  If a first-run DIFF shows raw-file bytes there, that is
    a runtime-init finding, to be recorded -- not masked away silently.
 9. Not compared: ctor/dtor call shapes (4); the -1 dword cell content
    is compared but its runtime init is image-owned (8).  SetChannel's
    channel and area pointer and Play4's x/y (m_pos planted 0x111/0x222)
    ARE compared at full width.  Not tested: the szText != "" compare
    itself (operator!= is scripted by 'cmp'; TrimLeft is a no-op stub),
    so a wrong trim or compare inside CString would not show here.
    npc-nosound / npc-looping / npc-nonsprite drive the else arm's
    three arms (no pRes gate 0x4657b4, m_nLooping skip, channel 14 at
    0x4657e5).
"""

import struct
from pathlib import Path

EXE_GBC_CELL = 0x8CF6DC
EXE_TLK_OFF = 0x1CAC
EXE_MSG_OFF = 0x4888
EXE_OT_OFF = 0x4
EXE_ID_OFF = 0x5C
EXE_POS_OFF = 0x6
EXE_AREA_OFF = 0x12
EXE_SPEC_OFF = 0x52C
EXE_SPR_EA_OFF = 0x24
EXE_SPR_COLOR_OFF = 0x5CA
EXE_RGB_TABLE = 0x85E8D8

CASE = {
    'name': 'CGameAIBase::DisplayString (0x465630)',
    'short': 'displaystring',
    'exe': 0x465630,
    'ours': ('map', '?DisplayString@CGameAIBase@@QAEFPAV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x560,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'vptr_norm': True,
    'extra': {
        'gbc_cell_orig': EXE_GBC_CELL,
        'gbc_cell_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'csctor_orig': 0x7A8BB0,
        'csctor_ours': ('map', '??0CString@@QAE@XZ'),
        'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'snddtor_orig': 0x7A8E20,
        'snddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'getname_orig': 0x71F820,
        'getname_ours': ('map', '?GetNameRef@CGameSprite@@QAEIXZ'),
        'getch_orig': 0x70F270,
        'getch_ours': ('map', '?GetChannel@CGameSprite@@QAEEXZ'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'trim_orig': 0x7FAF47,
        'trim_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'sff_orig': 0x7A8F60,
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'setch_orig': 0x7AA4B0,
        'setch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play1_orig': 0x7A9B10,
        'play1_ours': ('map', '?Play@CSound@@QAEHH@Z'),
        'play4_orig': 0x7A9DB0,
        'play4_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'cmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '??9@YA_NABVCString@@PBD@Z'),
        'dtr_orig': 0x43E0E0,
        'dtr_ours': ('map',
                     '?DisplayTextRef@CBaldurMessage@@QAEHIIIIHHH@Z'),
        'getea_ours': ('map', '?GetEnemyAlly@CAIObjectType@@QBEEXZ'),
        'getbs_ours': ('map',
                       '?GetBaseStats@CGameSprite@@'
                       'QAEPAVCCreatureFileHeader@@XZ'),
        'gettlk_ours': ('map',
                        '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'getmsg_ours': ('map',
                        '?GetBaldurMessage@CBaldurChitin@@'
                        'QAEPAVCBaldurMessage@@XZ'),
        'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x600)
    # [9] NULL speaker: blk_alloc'd cell holding 0 pushed as 'val' (a 0
    # arg_block addr would fault Machine._build's zeroing pass).
    if inp['sprite']:
        sprite, mode = blk_alloc(0x600), 'ref'
    else:
        sprite, mode = blk_alloc(4), 'val'
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sprite', sprite, 4, mode)])
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        assert go['m_objectType'][0] == EXE_OT_OFF
        assert go['m_id'][0] == EXE_ID_OFF
        assert go['m_pArea'][0] == EXE_AREA_OFF
        assert layout.nested_offset(
            pdb, 'CGameAIBase', ('m_curAction', 'm_specificID')) == \
            EXE_SPEC_OFF
        assert layout.nested_offset(pdb, 'STR_RES', ('cSound',)) == 4
        so = layout.our_offsets(pdb, 'CSound')
        assert so['pRes'][0] == 8, 'CSound::pRes drift (exe gate cSound+8)'
        assert so['m_nLooping'][0] == 72, \
            'CSound::m_nLooping drift (exe gate cSound+0x48)'
        assert layout.our_offsets(pdb, 'CCreatureFileHeader')[
            'm_colors'][0] == 36

    def blob(content, slen, size=0x20, nrefs=0x100):
        pad = size - 12 - slen
        raw = m.preseed_heap(
            size, struct.pack('<iii', nrefs, slen, size - 12)
            + content + b'\0' * pad, 0)
        return raw + 12

    TEXT = blob(inp['text'], len(inp['text']))
    PRES = 0x20001100 if inp['pres'] else 0

    # this-object plants: exe offsets, read by REAL code on both sides
    # (exe inline loads; ours guarded by the asserts above)
    m.uc.mem_write(this + EXE_ID_OFF, struct.pack('<I', inp['mid']))
    m.uc.mem_write(this + EXE_POS_OFF, struct.pack('<ii', 0x111, 0x222))
    m.uc.mem_write(this + EXE_AREA_OFF, struct.pack('<I', this + 0x400))
    m.uc.mem_write(this + EXE_SPEC_OFF, struct.pack('<H', inp['spec']))

    STATS = 0
    GETOT_S = 0
    if inp['sprite']:
        # fake sprite vtable: slot+4 E9-thunks to the GetObjectType
        # scratch stub (exe `call [edx+4]`, ours through the vptr)
        fake = blk_alloc(0x60)
        GETOT_S = fake + 0x40
        m.uc.mem_write(fake + 0x10,
                       b'\xe9' + struct.pack('<i', GETOT_S - fake - 0x15))
        m.uc.mem_write(fake + EXE_OT_OFF, struct.pack('<I', fake + 0x10))
        m.uc.mem_write(sprite + 0, struct.pack('<I', fake))
        m.uc.mem_write(sprite + EXE_OT_OFF, bytes([inp['ot']]))
        m.uc.mem_write(sprite + EXE_SPR_EA_OFF, bytes([inp['ea']]))
        m.uc.mem_write(sprite + EXE_ID_OFF, struct.pack('<I', inp['sid']))
        m.uc.mem_write(sprite + EXE_SPR_COLOR_OFF, bytes([inp['color']]))
        STATS = m.preseed_heap(0x30, bytes(0x30), 0)
        m.uc.mem_write(STATS + 36 + 2, bytes([inp['color']]))

    # gbc chain outside the compared lanes; the exe lea's its tlk table
    # and message handler off gbc inline, ours gets the same values as
    # the GetTlkTable/GetBaldurMessage stub rets
    m.uc.mem_map(0x20000000, 0xa000)
    gbc = 0x20000000
    m.uc.mem_write(addrs['gbc_cell_' + side], struct.pack('<I', gbc))
    m.uc.mem_write(gbc + EXE_TLK_OFF, struct.pack('<I', gbc + 0x2000))
    m.uc.mem_write(gbc + EXE_MSG_OFF, struct.pack('<I', gbc + 0x3000))

    if inp['sprite']:
        m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                    'addr': GETOT_S, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': inp['ot']},
                    'rets': [inp['ot']]})
    m.add_stub({'name': 'CString::CString', 'kind': 'code',
                'addr': addrs['csctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the CSound ctor of the stack strRes.cSound
        m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                    'addr': addrs['sndctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snddtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        # exe reads [edi+0x5ca] (stats embedded in CGameSprite); ours
        # calls GetBaseStats and reads STATS+m_colors[2]
        m.add_stub({'name': 'CGameSprite::GetBaseStats', 'kind': 'code',
                    'addr': addrs['getbs_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': STATS}})
        # exe reads the [edi+0x24] EA byte inline
        m.add_stub({'name': 'CAIObjectType::GetEnemyAlly', 'kind': 'code',
                    'addr': addrs['getea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': inp['ea']}})
        # exe inlines lea [eax+0x1cac] / lea [eax+0x4888]
        m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                    'addr': addrs['gettlk_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': gbc + EXE_TLK_OFF}})
        m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage',
                    'kind': 'code', 'addr': addrs['getmsg_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': gbc + EXE_MSG_OFF}})
        # exe reads [edi+0x5c] inline for DTR arg 7
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['getid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': inp['sid']}})
    m.add_stub({'name': 'CGameSprite::GetNameRef', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0x5150}, 'rets': [0x5150]})
    # inline_ok both: scripted ret feeds the compared SetChannel arg
    m.add_stub({'name': 'CGameSprite::GetChannel', 'kind': 'code',
                'addr': addrs['getch_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': inp['ch']}, 'rets': [inp['ch']]})
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFFFF, 0],
                'default': {'ret': 1}, 'rets': [1],
                'rets_writes': [[(1, [TEXT, 0, 0, PRES] + [0] * 15
                                    + [inp['loop']])]]})
    m.add_stub({'name': 'CString::TrimLeft', 'kind': 'code',
                'addr': addrs['trim_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['sff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    # COMPARED pair -- the FIX A proof: exe's EA arm ends in the 1-arg
    # Play 0x7a9b10, its else arm in the 4-arg Play 0x7a9db0
    m.add_stub({'name': 'CSound::Play(BOOL)', 'kind': 'code',
                'addr': addrs['play1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::Play(x,y,flag,BOOL)', 'kind': 'code',
                'addr': addrs['play4_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 1}})
    # inline_ok both: exe calls cdecl 0x7e7a54, ours may inline the
    # compare or call ??9 -- scripted rets drive the szText gate either way
    m.add_stub({'name': 'CString::operator!=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['cmp_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                'inline_ok': True, 'default': {'ret': 0},
                'rets': list(inp['cmp'])})
    m.add_stub({'name': 'CBaldurMessage::DisplayTextRef', 'kind': 'code',
                'addr': addrs['dtr_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'arg_masks': [None, None, None, None, None, None,
                              0xFFFF, 0xFFFF],
                'default': {'ret': 0}})
    return m


_BASE = dict(sprite=1, ot=49, ea=2, color=3, ch=7, loop=0, pres=1,
             text=b'VOICE1', spec=0x1234, mid=0x777AAA, sid=0x00BEEF,
             cmp=(1,))

SETS = {
    'null': _BASE | dict(sprite=0, ot=0, sid=0, cmp=()),
    'pc-nonsprite': _BASE | dict(ot=30),
    'pc-sprite': _BASE,
    'pc-looping': _BASE | dict(loop=1),
    'pc-empty': _BASE | dict(text=b'', cmp=(0,)),
    'pc-nosound': _BASE | dict(pres=0),
    'npc-sprite': _BASE | dict(ea=3),
    'npc-empty': _BASE | dict(ea=3, text=b'', cmp=(0,)),
    # else arm 0x4657b4 has no pRes gate: the sound plays with pRes NULL
    'npc-nosound': _BASE | dict(ea=3, pres=0),
    'npc-looping': _BASE | dict(ea=3, loop=1),
    'npc-nonsprite': _BASE | dict(ea=3, ot=30),
}
