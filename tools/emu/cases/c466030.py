"""0x466030 CGameAIBase::RevealAreaOnMap() -- reveal an area on the
world map: sArea = m_curAction.GetString1(); pWorldMap =
g_pBaldurChitin->GetObjectGame()->GetWorldMap(sArea);
pWorldMap->EnableArea(pWorldMap->sub_55A3A0(), CResRef(sArea), TRUE);
g_pBaldurChitin->GetObjectGame()->FeedBack(FEEDBACK_WORLDMAP_UPDATE, 0,
TRUE); g_pBaldurChitin->GetBaldurMessage()->SendMapWorldRevealArea(
m_curAction.GetString1()); return ACTION_DONE.

Evidence docs/evidence/466030.md.  Exe body (SEH frame) at
/tmp/466030.dis, ours (src/CGameAIBase.cpp:4639) at
/tmp/466030.ours.dis -- same shape with ONE known asymmetry: the exe
INLINES the second GetObjectGame as `mov edx,[0x8CF6DC]; mov
ecx,[edx+0x1C54]` (CBaldurChitin::m_pObjectGame read) while ours keeps
it out-of-line (two 0x4E- / 0x40D55D-thunk calls, src calls the getter
twice) -- Task 208 doctrine: both-side inline_ok stub with default ret
= the inline-read value (the planted game block), so the count
asymmetry is absorbed and the exe's inlined read still sees the same
pointer via the planted global.

Global plumbing: exe reads g_pBaldurChitin from its .data global
0x8CF6DC (exe literal, src/CBaldurChitin.cpp); ours reads its own
g_pBaldurChitin (resolved via the build map -- no ours address
literal).  Both are planted with the same chitin block, and the exe's
inlined m_pObjectGame read [chitin+0x1C54] is planted with the game
block on both sides so FeedBack's this compares too.

Out-of-scope contracts stubbed on both sides (c404090/c45fd20 seams):
GetString1 x2 (sret = per-side stack temp -> mask 0), CString copy
ctor (in-place temp, callee pops 4), GetObjectGame (inline_ok,
default ret game block), GetWorldMap (CString temp masked, ret
world-map block), CResRef ctor (copy_ecx n=0 -- ours READS EAX right
after the call at 0x4E5AF3 `mov esi,eax`, same quirk c45fd20 fixed),
sub_55A3A0 (ret = the per-set varied plumbing value), EnableArea (idx
and TRUE compared at raw slots 1/3, CResRef temp ptr raw slot 2 ->
mask 0),
FeedBack (SHORT id 10 = FEEDBACK_WORLDMAP_UPDATE exe 0x8518D0 /
src/CInfGame.cpp:131 vs ours static, 0, TRUE -- all compared),
GetBaldurMessage (ret message block), SendMapWorldRevealArea (CString
temp masked), ~CString (receiver = stack temp).  The varied axis is
the sub_55A3A0 -> EnableArea(UINT, ...) plumbing value: 0, 1,
0xFFFFFFFF, 0x1234 -- there is no branch in the body, so the sets
prove every compared lane end to end.
"""

import struct

CASE = {
    'name': 'CGameAIBase::RevealAreaOnMap',
    'short': 'RevealAreaOnMap: GetWorldMap + EnableArea(sub_55A3A0(), CResRef, TRUE) + FeedBack + SendMapWorldRevealArea',
    'exe': 0x466030,
    'ours': ('map', '?RevealAreaOnMap@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u16',
    'extra': {
        'gpc_orig': 0x8CF6DC,
        'gpc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gs1_orig': 0x41E1B0,
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'cscc_orig': 0x7FC98F,
        'cscc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'gog_orig': 0x40CB10,
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gwm_orig': 0x5C78F0,
        'gwm_ours': ('map', '?GetWorldMap@CInfGame@@QAEPAVCWorldMap@@VCString@@@Z'),
        'crr_orig': 0x78A970,
        'crr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        's55_orig': 0x55A3A0,
        's55_ours': ('map', '?sub_55A3A0@CWorldMap@@QAEIXZ'),
        'ea_orig': 0x55A320,
        'ea_ours': ('map', '?EnableArea@CWorldMap@@QAEXIABVCResRef@@H@Z'),
        'fb_orig': 0x5C2630,
        'fb_ours': ('map', '?FeedBack@CInfGame@@QAEXFHE@Z'),
        'gbm_orig': 0x425CA0,
        'gbm_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'smw_orig': 0x436050,
        'smw_ours': ('map', '?SendMapWorldRevealArea@CBaldurMessage@@QAEEVCString@@@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

THIS_SIZE = 0x5A0
CURACTION = 0x476             # m_curAction (static_asserted in src)
MOBJGAME = 0x1C54             # CBaldurChitin::m_pObjectGame (exe pins the inline read here)
CHITIN_SIZE = 0x2000          # covers MOBJGAME + 4
WM_SIZE = 0x100
BM_SIZE = 0x100


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(max(THIS_SIZE, ctx.get('our_end') or 0))
    pg = blk_alloc(CHITIN_SIZE)     # CBaldurChitin
    pwm = blk_alloc(WM_SIZE)        # CWorldMap
    pbm = blk_alloc(BM_SIZE)        # CBaldurMessage

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    blob = b'\xAA' * max(THIS_SIZE, ctx.get('our_end') or 0)
    m.set_this(0, blob)

    # g_pBaldurChitin = chitin block, both sides (exe .data literal;
    # ours resolved through the build map -- no ours address literal)
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', pg))
    # exe inlines GetObjectGame as `mov ecx,[edx+0x1C54]` for the
    # FeedBack call -- plant m_pObjectGame = game block so the inlined
    # read and ours' stubbed call hand FeedBack the same this
    m.uc.mem_write(pg + MOBJGAME, struct.pack('<I', pg))

    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})       # sret = per-side stack temp
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['cscc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'arg_masks': [0, 0]})          # in-place temp + src temp
    # exe: 1 out-of-line call (0x46607B) + 1 INLINED read [gpc+0x1C54];
    # ours: 2 out-of-line calls.  inline_ok absorbs the count asymmetry
    # (Task 208); default ret = the planted game block either way.
    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': addrs['gog_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': pg}})
    m.add_stub({'name': 'CInfGame::GetWorldMap', 'kind': 'code',
                'addr': addrs['gwm_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],        # CString by-value temp
                'default': {'ret': pwm}})
    # ours READS EAX right after this call (0x4E5AF3 `mov esi,eax` --
    # passes the CResRef by value as two pushes), so the stub must
    # return ECX (= temp both sides); copy_ecx with n=0 copies nothing
    # (c45fd20 quirk).
    m.add_stub({'name': 'CResRef::CResRef(CString const&)', 'kind': 'code',
                'addr': addrs['crr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'copy_ecx', 'n': 0, 'ret': 'ecx'})
    # the varied plumbing value -> EnableArea's UINT arg
    m.add_stub({'name': 'CWorldMap::sub_55A3A0', 'kind': 'code',
                'addr': addrs['s55_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['idx']}})
    m.add_stub({'name': 'CWorldMap::EnableArea', 'kind': 'code',
                'addr': addrs['ea_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                # masks align to RAW args [this, idx, &CResRef, TRUE]:
                # idx + TRUE compared full width, per-side &CResRef stack
                # temp masked out (stack addrs normalize to 'STACK*'
                # anyway -- mask 0 documents the intent).
                'arg_masks': [None, None, 0, None]})
    m.add_stub({'name': 'CInfGame::FeedBack', 'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12})         # id=10, 0, TRUE + this all compared
    m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage', 'kind': 'code',
                'addr': addrs['gbm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': pbm}})
    m.add_stub({'name': 'CBaldurMessage::SendMapWorldRevealArea', 'kind': 'code',
                'addr': addrs['smw_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})        # CString temp on stack
    m.add_stub({'name': '~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'arg_masks': [0]})              # receiver = stack temp
    return m


SETS = {
    'idx-one': dict(idx=1),
    'idx-zero': dict(idx=0),
    'idx-u32-max': dict(idx=0xFFFFFFFF),
    'idx-mid': dict(idx=0x1234),
}
