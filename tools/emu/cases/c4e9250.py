"""0x4E9250 CItem::sub_4E9250 (CItem::PrepareSomeString)
    (this, CString& sAnimation, CGameSprite* pSprite) -> BYTE.

Evidence docs/evidence/4E9250.md; survey row 237.  Exe body
0x4E9250..0x4E95A1 (ret 8).  Clears sAnimation, reads
pRes->m_pHeader (item pRes at this+8, m_pHeader at +0x58, itemType WORD
at header+0x1C, animationType[2] at header+0x22), then switches on
itemType:
  0        weapon: local sCode = header animationType; 17 strcmp checks
           against S1 FS S2 AX BW CL FL WH HB MC MS SP SL CB DD QS SS
           (exe calls CRT strcmp 0x7E7A54; ours inlines the constants as
           byte loops) -> nType 4 + sAnimation = animationType on match,
           else 0 and sAnimation stays empty.
  7,72     nType 2 + animationType.
  15..23,25..27,29,30,44,57,69  nType 4 + animationType.
  24,28    nType 4, no assignment.
  41,47,49,53  nType 3 + animationType.
  60..68   armor: nType 1; condition
           (animationType[1]=='W' && (sprite.anim & 0xF00)!=0x200) ||
           (animationType[1]!='W' && (sprite.anim & 0xF00)==0x200)
           -> sAnimation = "1"; else sAnimation = repeated char
           animationType[0] (once).
  default  UtilAssert(FALSE) (noreturn on both sides in the emu).
  tail     TrimLeft + TrimRight on sAnimation, return nType.

Stubbing/fixture: the CItem and CResItem/item header pointers plus the
sprite block are deterministic blk fixtures (pRes +8, header pointer at
pRes+0x58, itemType +0x1C, animationType +0x22); the output sAnimation
CString object lives at a fixed emulator STACK address (writes drop).
CString operations are stubbed with shared names on both sides:
  CString::operator=(const char*)  -- action assign_ecx stores the raw
        char* into the CString object (so case 0's local sCode actually
        points at the header animation bytes for exe strcmp / ours inline
        compares); args compared by cstr content.
  CString::CString(const char*) / CString::CString(char,int) -- compare
        the literal/repeated char + count args (arg_cstr on the literal),
        return this via ret='ecx'.
  CString::operator=(const CString&), destructor, TrimLeft/TrimRight --
        no-ops (temps/sAnimation live in the stack region; Trim* are
        identities on the preseeded values).
The exe-only CRT strcmp is an inline_ok stub (ours has no call because
its constant compares were unrolled by the compiler) whose rets script
is the honest outcome of comparing the header animation code against
the 17 literals in source order.  Sets cover type 0 match/mismatch, the
no-op group, helmet/weapon/shield/no-animation groups, all four armor
condition combinations, and the default UtilAssert termination.
"""

import struct

CASE = {
    'name': 'CItem::sub_4E9250',
    'short': 'CItem::PrepareSomeString',
    'exe': 0x4E9250,
    'ours': ('map', '?sub_4E9250@CItem@@QAEEAAVCString@@PAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CItem',
    'this_size': 0xEE,
    'members': ('m_numSounds',),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'opc_orig': 0x7FCD57,
        'opc_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'opcs_orig': 0x7FCD07,
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctor_orig': 0x7FCC88,
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctorch_orig': 0x7FA7C1,
        'ctorch_ours': ('map', '??0CString@@QAE@DH@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'triml_orig': 0x7FAF47,
        'triml_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'trimr_orig': 0x7FAEFB,
        'trimr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'strcmp_orig': 0x7E7A54,
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# Source / exe listing order of the 17 case-0 weapon codes.
CODES = (b'S1', b'FS', b'S2', b'AX', b'BW', b'CL', b'FL', b'WH', b'HB',
         b'MC', b'MS', b'SP', b'SL', b'CB', b'DD', b'QS', b'SS')

SANIM = 0x10050000     # output CString object in emulator STACK region


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    res = blk_alloc(0x60)          # fake CResItem: m_pHeader @ +0x58
    hdr = blk_alloc(0x80)          # ITEM_HEADER
    sprite = blk_alloc(0x600)      # CGameSprite: m_baseStats.m_animationType @ 0x5C4
    sanim_blk = blk_alloc(4)
    spr_blk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sAnimation', sanim_blk, 4, 'val'),
                 ('pSprite', spr_blk, 4, 'val')])
    m.set_arg('sAnimation', 0, pack('<I', SANIM))
    m.set_arg('pSprite', 0, pack('<I', sprite))

    m.set_this(8, pack('<I', res))
    m.uc.mem_write(res + 0x58, pack('<I', hdr))
    anim = inp['anim'].encode('latin-1')
    if inp['itype'] == 0:
        m.uc.mem_write(hdr + 0x1C, pack('<H', inp['itype']))
        # header animationType[2] + guaranteed NUL at +0x24 (hdr is zeroed)
        m.uc.mem_write(hdr + 0x22, anim[:2])
    else:
        m.uc.mem_write(hdr + 0x1C, pack('<H', inp['itype']))
        m.uc.mem_write(hdr + 0x22, anim[:2])
    m.uc.mem_write(sprite + 0x5C4, pack('<I', inp['san'] & 0xFFFFFFFF))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    stub('CString::operator=(const char*)', addrs['opc_' + side],
         'thiscall', 1, 4, action='assign_ecx', deref=False,
         arg_cstr=[None, True], default={'ret': 0})
    stub('CString::operator=(const CString&)', addrs['opcs_' + side],
         'thiscall', 1, 4, default={'ret': 0})
    stub('CString::CString(const char*)', addrs['ctor_' + side],
         'thiscall', 1, 4, arg_cstr=[None, True], ret='ecx',
         default={'ret': 0})
    stub('CString::CString(char, int)', addrs['ctorch_' + side],
         'thiscall', 2, 8, ret='ecx', default={'ret': 0})
    stub('CString::~CString', addrs['dtor_' + side], 'thiscall', 0, 0)
    stub('CString::TrimLeft', addrs['triml_' + side], 'thiscall', 0, 0)
    stub('CString::TrimRight', addrs['trimr_' + side], 'thiscall', 0, 0)

    if side == 'orig':
        # honest 17-compare outcome against the source/literal order
        if inp['itype'] == 0:
            raw = anim[:2].split(b'\0', 1)[0]
            try:
                idx = CODES.index(raw)
            except ValueError:
                rets = [1] * len(CODES)
            else:
                rets = [1] * idx + [0]
        else:
            rets = [1] * len(CODES)
        stub('strcmp', addrs['strcmp_orig'], 'cdecl', 2, 0,
             inline_ok=True, rets=rets, default={'ret': 1})

    stub('CUtil::UtilAssert', addrs['ua_' + side], 'cdecl', 4, 0,
         noreturn=True, arg_masks=[0, 0, 0, 0], default={'ret': 0})
    return m


SETS = {
    # case 0 weapon match (first code) -> nType 4 + animation
    's01-type0-match': dict(itype=0, anim='S1', san=0),
    # case 0 weapon no match -> nType 0, no assignment
    's02-type0-nomatch': dict(itype=0, anim='ZZ', san=0),
    # no-op group type 1 -> nType 0, no assignment
    's03-noop': dict(itype=1, anim='AX', san=0),
    # helmet type 7 -> nType 2 + animation
    's04-helmet': dict(itype=7, anim='HL', san=0),
    # shield group type 41 -> nType 3 + animation
    's05-shield': dict(itype=41, anim='SH', san=0),
    # no-animation group type 24 -> nType 4, no assignment
    's06-noanim': dict(itype=24, anim='AX', san=0),
    # armor: second char 'W', sprite anim class != 0x200 -> "1"
    's07-armor-w-mismatch-one': dict(itype=60, anim='AW', san=0x000),
    # armor: second char != 'W', sprite anim class == 0x200 -> "1"
    's08-armor-now-match-two': dict(itype=68, anim='AX', san=0x200),
    # armor: second char != 'W', sprite anim class != 0x200 -> repeated char
    's09-armor-now-repeat': dict(itype=64, anim='SX', san=0x100),
    # armor: second char 'W', sprite anim class == 0x200 -> repeated char
    's10-armor-w-repeat': dict(itype=62, anim='MW', san=0x0200),
    # default item type -> UtilAssert termination both sides
    's11-default-assert': dict(itype=0xFF, anim='AX', san=0),
}
