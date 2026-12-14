"""CASE 0x461190 CGameAIBase::ForceSpell(PAI CGameAIBase*) -> WORD --
cast spell at the PAI target.  Gates: the dead-action flag BYTE at
this+0x25 compared against the ds:0x847c48 image byte 0x03 (flag==3 ->
return -1 with NO calls); NULL PAI -> -2.  Otherwise resolve the spell:
m_curAction wType WORD at +0x476 (!= 0xB5 selects the CResRef-from-
string1 path over the DecodeSpell path), CheckAppropriateTarget 0x45DED0
gate, CSpell ctor 0x78AD40 / Demand, GetAbilityCount 0x54A3E0 /
GetAbility 0x54A4A0 loop aborting on a NULL ability; EVERY failure arm
destroys the CSpell (exe operator delete 0x7FC984 / ours virtual
??_GCSpell) and returns -2.  The success FIRE arm is undriven (see
waiver 5).  ours ?ForceSpell@CGameAIBase@@QAEFPAV1@@Z.

Fixture: this = CGameSprite blob (0x7300) INSIDE the emulator STACK
region (writes normalize to 'stack' and drop): dead-flag byte +0x25,
wType WORD +0x476 = 0x130, m_specificID DWORD +0x52C = 2; the PAI
argument is pushed BY VALUE from an arg block holding its own page
address (NULL for the nullarg set).  String pages are planted with real
bytes ("MAGICMISS" / "") AND MFC CStringData headers at -12 so BOTH
models read them (exe strcmp over bytes, ours deep length at ptr-8).

Waivers (all confirmed against the two listings before writing this):
1. Dead-path local lifetime: ours declares CString locals whose default
   ctor runs BEFORE the gates (dt0, ours-only); the exe dtors the
   UNINITIALIZED [esp+0x14] CString on the dead/nullarg exit paths
   (exe UB -- x1a stub) while ours dtors its own constructed locals
   (dt1).  Both dtors stubbed inline_ok; no real free fires either side.
2. Tail assembler: ours' shared tail runs its real __security_check_cookie
   (left un-stubbed: a stub would clobber EAX via _apply_stub's
   unconditional retval write AFTER ours' mov eax,-2) and materializes
   eax=0xFFFF/0xFFFE in registers; the exe tail loads si from 0x8485C4
   (dead) / 0x8485CA (-2) and runs x1a.  inline_ok both sides.
3. CString model: exe COW (bare pchData writes; strcmp runs real over
   the planted byte pages) vs ours deep (CStringData headers planted so
   length reads see 0/9).  All CString/CResRef/CSpell plumbing is
   stubbed inline_ok PER SIDE: exe c7d 0x7FCD07 op=(CString), x1a
   0x7FCC1A dtor, a97 0x78A970 CResRef ctor (returns a ptr whose
   [0]/[+4] the caller derefs -- TWOPTR zero page), a96 0x78A960,
   ad4 0x78AD40 CSpell ctor, espc 0x4699F0, s80 0x54A380, sc0 0x54A3C0,
   n 0x7FC95B operator new (rets SPL) / del 0x7FC984 operator delete;
   ours dt0/dt1/eq, CResRef ctor crr (ret 'ecx'), CSpell ctor spc (ret
   'ecx'), Demand dem, Release osc0, deleting dtor osdl, nw ??2 (rets
   SPLO), malloc/free/memcpy/memset imports, ??3.  All object writes
   land in the STACK region and drop; the compared evidence for the
   construction is the COMPARED stub sequence itself.
4. The COMPARED stub set (identical lists both sides) is exactly:
   gs1 GetString1 0x41E1B0 (VC6 sret: rets_writes plants the pchData
   pointer into the temp, ret 'arg0'), gs2 DecodeSpell 0x45D3E0 (writes
   the always-empty page into the caller's out CString), sp
   CheckAppropriateTarget 0x45DED0 (rets inp['sp_ret']), cnt
   GetAbilityCount 0x54A3E0 (rets [1,1]), gab GetAbility 0x54A4A0 (rets
   [ABIL,ABIL,0] -- ABIL+0x10 WORD 1 planted for the level read).
5. Undriven arms (no set reaches them; the decode always yields "" and
   no ability survives the fixture): the FIRE arm (exe call site at
   0x461463 through CProjectile_DecodeProjectile 0x51EAF0; ours' the
   same call through its map-named DecodeProjectile), the exe
   [ebp+4]!=0 deferred-cleanup branch (0x77E370/ReleaseShare/0x787CE0),
   the new-null arm (exe 0x461320 je -2; operator new always rets
   SPL/SPLO), and the decode-hit continuation (exe 461472+ STAGE0/MID/
   FIRE: virtual GetObjectType + BYTE [this+0x966] caster level;
   DecodeSpell always yields the empty page so only its empty tail is
   driven).
6. Empty-string gate semantics: name=0 plants GetString1 = "" ->
   both sides take the DecodeSpell arm and exit -2 on the always-empty
   decode ([gs1,gs2]); name=1 plants "MAGICMISS" -> both take the
   CResRef path ([gs1,gs1,sp,...]).
7. Loop predicate: ours cmp [ebp-0x58],eax/jl vs exe cmp
   ecx,[esp+0x20]/jg over the same level < ability-count bound -- the
   aborting-on-NULL-ability loop performs cnt,gab,gab,cnt,gab on both
   sides before the delete/-2 tail.
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): fixture/object pages -- every
# write into them is recorded as 'stack' and drops from the compare.
THIS = 0x10040000  # sprite blob 0x7300 (+0x25 flag / +0x476 wType / +0x52C spec)
ARG = 0x10042000  # the PAI pointer VALUE ('val' arg block reads this)
NAMEPAGE = 0x10044000  # "MAGICMISS" bytes + CStringData header at -12
EMPTYPAGE = 0x10045000  # "" bytes + header (length 0) at -12
TWOPTR = 0x10048000  # exe a97 ret: caller derefs [it]/[+4] (zeros)
SPL = 0x10049000  # exe operator-new result (the CSpell blob)
SPLO = 0x1004A000  # ours ??2 result
ABIL = 0x1004B000  # GetAbility ret; WORD[+0x10] planted 1

CASE = {
    'name': 'CGameAIBase::ForceSpell',
    'short': 'ForceSpell',
    'exe': 0x461190,
    'ours': ('map', '?ForceSpell@CGameAIBase@@QAEFPAV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal / ours map-resolved)
        'gs1': 0x41E1B0,  # CAIAction::GetString1 (VC6 sret CString)
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'gs2': 0x45D3E0,  # CGameAIBase::DecodeSpell(int, CString&)
        'gs2_ours': ('map', '?DecodeSpell@CGameAIBase@@QAEXHAAVCString@@@Z'),
        'sp': 0x45DED0,  # CGameAIBase::CheckAppropriateTarget
        'sp_ours': ('map',
                    '?CheckAppropriateTarget@CGameAIBase@@QAEHPAVCSpell@@'
                    'PAV1@@Z'),
        'cnt': 0x54A3E0,  # CSpell::GetAbilityCount
        'cnt_ours': ('map', '?GetAbilityCount@CSpell@@QAEHXZ'),
        'gab': 0x54A4A0,  # CSpell::GetAbility(int)
        'gab_ours': ('map',
                     '?GetAbility@CSpell@@QBEPAUSpell_ability_st@@H@Z'),
        # exe-only inline plumbing (inline_ok, never compared)
        'c7d': 0x7FCD07,  # CString::operator=(CString)
        'x1a': 0x7FCC1A,  # CString dtor (shared exit tail)
        'n': 0x7FC95B,  # operator new
        'a97': 0x78A970,  # CResRef ctor from CString
        'a96': 0x78A960,
        'ad4': 0x78AD40,  # CSpell ctor
        'espc': 0x4699F0,
        's80': 0x54A380,
        'sc0': 0x54A3C0,
        'del': 0x7FC984,  # operator delete
        # ours-only inline plumbing (inline_ok, never compared)
        'dt0_ours': ('map', '??0CString@@QAE@XZ'),
        'dt1_ours': ('map', '??1CString@@QAE@XZ'),
        'eq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'crr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'spc_ours': ('map', '??0CSpell@@QAE@VCResRef@@@Z'),
        'dem_ours': ('map', '?Demand@CSpell@@QAEHXZ'),
        'osc0_ours': ('map', '?Release@CSpell@@QAEHXZ'),
        'osdl_ours': ('map', '??_GCSpell@@QAEPAXI@Z'),
        'dl3_ours': ('map', '??3@YAXPAXI@Z'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}

# flag = the dead-action gate byte (3 = dead like ds:0x847c48, 0 = live);
# arg = the PAI pointer value (0 = nullarg); name = plant "MAGICMISS" (1)
# or "" (0) as GetString1's result; spec = m_specificID; wType = the
# m_curAction WORD (0x130 != 0xB5 -> CResRef path); sp_ret drives
# CheckAppropriateTarget.
W = dict(flag=0, arg=ARG, name=1, spec=2, wtype=0x130, sp_ret=1)
SETS = {
    'dead': dict(W, flag=3),  # -1/-1, no calls either side
    'nullarg': dict(W, arg=0),  # -2/-2, no calls either side
    'empty2': dict(W, name=0),  # -2/-2, [gs1, gs2]
    'spfail': dict(W, sp_ret=0),  # -2/-2, [gs1, gs1, sp]
    'noability': dict(W),  # -2/-2, [gs1, gs1, sp, cnt, gab, gab, cnt, gab]
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        ai = layout.our_offsets(pdb, 'CGameAIBase')
        ca = layout.our_offsets(pdb, 'CAIAction')
        off_cur = ai['m_curAction'][0]
        off_flag = ai['m_typeAI'][0] + 5  # dead-gate byte (exe +0x25)
        off_spec = off_cur + ca['m_specificID'][0]
        assert off_flag == 0x29, hex(off_flag)
        assert off_cur == 0x480, hex(off_cur)
        assert off_spec == 0x538, hex(off_spec)
    else:
        # exe literals, each verified against the vanilla listing: the
        # dead-gate flag BYTE at +0x25 is compared to ds:0x847c48 (byte
        # 3, image bytes 03 04 05 06); the wType WORD at +0x476 is the
        # [esi] fetch feeding cmp 0xB5; m_specificID DWORD at +0x52C.
        off_flag, off_cur, off_spec = 0x25, 0x476, 0x52C

    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], THIS, 0x7300, [('arg', ARG, 4, 'val')])

    # fixtures (STACK region: recorded as 'stack', drop from compare)
    m.uc.mem_write(THIS + off_flag, pack('<B', inp['flag']))
    m.uc.mem_write(THIS + off_cur, pack('<H', inp['wtype']))
    m.uc.mem_write(THIS + off_spec, pack('<I', inp['spec']))
    m.uc.mem_write(ARG, pack('<I', inp['arg']))
    # string pages: real bytes AND MFC CStringData headers (-12) so the
    # exe strcmp reads bytes while ours' deep length reads see 9 / 0
    m.uc.mem_write(NAMEPAGE - 0xC, pack('<iii', 1, 9, 9))
    m.uc.mem_write(NAMEPAGE, b'MAGICMISS' + bytes(1))
    m.uc.mem_write(EMPTYPAGE - 0xC, pack('<iii', 1, 0, 0))
    m.uc.mem_write(EMPTYPAGE, bytes(1))
    m.uc.mem_write(ABIL + 0x10, pack('<H', 1))

    # COMPARED stubs -- identical spec shape on both sides
    for spec in (
        {'name': 'gs1', 'addr': a('gs1'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets_writes': [[(0, [NAMEPAGE if inp['name'] else EMPTYPAGE])]
                         for _ in range(8)],
         'ret': 'arg0'},
        {'name': 'gs2', 'addr': a('gs2'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets_writes': [[(1, [EMPTYPAGE])] for _ in range(8)]},
        {'name': 'sp', 'addr': a('sp'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets': [inp['sp_ret']]},
        {'name': 'cnt', 'addr': a('cnt'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [1, 1]},
        {'name': 'gab', 'addr': a('gab'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets': [ABIL, ABIL, 0]},
    ):
        m.add_stub(spec)

    if side == 'orig':
        for spec in (
            {'name': 'c7d', 'addr': a('c7d'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
            {'name': 'x1a', 'addr': a('x1a'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'n', 'addr': a('n'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None],
             'rets': [SPL for _ in range(8)], 'inline_ok': True},
            {'name': 'a97', 'addr': a('a97'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'rets': [TWOPTR for _ in range(8)], 'inline_ok': True},
            {'name': 'a96', 'addr': a('a96'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'ad4', 'addr': a('ad4'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
             'inline_ok': True},
            {'name': 'espc', 'addr': a('espc'), 'conv': 'thiscall',
             'nargs': 3, 'pop': 12,
             'arg_masks': [0, None, None, None], 'inline_ok': True},
            {'name': 's80', 'addr': a('s80'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'sc0', 'addr': a('sc0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'del', 'addr': a('del'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None], 'inline_ok': True},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'dt0', 'addr': a('dt0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'dt1', 'addr': a('dt1'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'eq', 'addr': a('eq'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'ret': 'arg0', 'inline_ok': True},
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None],
             'rets': [SPLO for _ in range(8)], 'inline_ok': True},
            {'name': 'crr', 'addr': a('crr'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'ret': 'ecx', 'inline_ok': True},
            {'name': 'spc', 'addr': a('spc'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
             'ret': 'ecx', 'inline_ok': True},
            {'name': 'dem', 'addr': a('dem'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [1],
             'inline_ok': True},
            {'name': 'osc0', 'addr': a('osc0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'osdl', 'addr': a('osdl'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
            # ck (@__security_check_cookie@4) is left UN-stubbed on
            # purpose: _apply_stub writes EAX=retval unconditionally and
            # ours' epilogue calls it AFTER mov eax,-2, so a stub would
            # clobber the return lane.  The real cookie check preserves
            # registers and is self-consistent (canary folded at the
            # prologue over the same frame pointer).
            {'name': 'dl3', 'addr': a('dl3'), 'conv': 'cdecl', 'nargs': 2,
             'pop': 0, 'arg_masks': [None, None], 'inline_ok': True},
            {'name': 'malloc', 'addr': a('malloc'), 'conv': 'cdecl',
             'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': [SPLO for _ in range(8)], 'inline_ok': True},
            {'name': 'free', 'addr': a('free'), 'conv': 'cdecl',
             'nargs': 1, 'pop': 0, 'arg_masks': [None], 'inline_ok': True},
            {'name': 'mcpy', 'addr': a('mcpyiat'), 'conv': 'cdecl',
             'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'inline_ok': True},
            {'name': 'mset', 'addr': a('msetiat'), 'conv': 'cdecl',
             'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'inline_ok': True},
        ):
            m.add_stub(spec)

    return m
