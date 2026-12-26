"""0x403BD0 CAIAction::Read(CString).

Parse an action line: token -> strtol -> word m_actionID (exe 403C64 /
ours 46B630 `mov word [reg],ax`); three CAIObjectType members
(this+2/0x3E/0x7A) built through CAIObjectType::Read; five numeric
fields via sscanf (exe 0x7E7B99 / ours _sscanf 0x46B990, targets
this+0xB6/0xCA/0xCE/0xBA/0xBE pushed right-to-left); two quoted strings
-> m_string1/m_string2 (this+0xC2/0xC6) through CString
operator=(const CString&) (exe x2 real-member stores 403DC5/403E05;
ours x5 sites -- 2 members + 3 temps, stream noise).  All callees
stubbed; every consumer of stub output is real code on both sides:
strtol ret -> word store, sscanf out-param writes -> comparable this
block, CString op= assign_ecx -> member pch literals.

Per-side shapes: ReadTo ours takes an extra int (H) arg; sscanf buf is
a ReadBetween temp on the exe vs the raw param pch on ours (arg
masked); empty-string init is inlined exe stores vs ours CString
default-ctor calls; DH ctor (ch,rep) args compared unmasked as a
first-run probe.  m_internalFlags is expected untouched by Read on both
sides (planted 0).

Fixture: SRC CStringData (nRefs/len/alloc + line bytes) at 0x10020000,
param CString pch = SRC+12; RTB/RBB cells hold M1/M2 pch literals the
ReadTo/ReadBetween stubs return.  this planted zeros.

Expected verdict: EQUAL(state) per set (store order of temps differs;
final member state identical).  Driven: populated/empty/extreme lines.
Not driven: malformed-token fallback paths, SEH unwind.
"""

import struct

CASE = {
    'name': 'CAIAction::Read(CString)',
    'short': 'Read: strtol + sscanf + CAIObjectType::Read + strings',
    'exe': 0x403BD0,
    'ours': ('map', '?Read@CAIAction@@QAEXVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'readto_orig': 0x421260,     # CAIUtil::ReadTo
        'readto_ours': ('map', '?ReadTo@CAIUtil@@SA?AVCString@@AAV2@V2@H@Z'),
        'readbet_orig': 0x421390,    # CAIUtil::ReadBetween
        'readbet_ours': ('map', '?ReadBetween@CAIUtil@@SA?AVCString@@AAV2@V2@@Z'),
        'strtol_orig': 0x7E7BCD,     # CRT strtol (exe import)
        'strtol_ours': ('import', 'strtol'),   # PE import name (map _strtol is C decoration)
        'sscanf_orig': 0x7E7B99,     # CRT sscanf (exe import)
        'sscanf_ours': ('map', '_sscanf'),
        'objread_orig': 0x40D450,    # CAIObjectType::Read(CString)
        'objread_ours': ('map', '?Read@CAIObjectType@@QAEXVCString@@@Z'),
        'copy_orig': 0x7FC98F,       # CString::CString(CString const&)
        'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'pbd_orig': 0x7FCC88,        # CString::CString(char const*)
        'pbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dh_orig': 0x7FA7C1,         # CString::CString(char, int)
        'dh_ours': ('map', '??0CString@@QAE@DH@Z'),
        'dtor_orig': 0x7FCC1A,       # ~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'xz_ours': ('map', '??0CString@@QAE@XZ'),
        'opstr_orig': 0x7FCD07,      # CString::operator=(const CString&)
        'opstr_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    },
}

SRC = 0x10020000            # CStringData header + line bytes
RTB = 0x10021000            # ReadTo stub ret; cell holds M1
RBB = 0x10022000            # ReadBetween stub ret; cell holds M2
M1 = 0x10020100             # pch literal -> m_string1
M2 = 0x10020104             # pch literal -> m_string2
EMPTY_PCH = 0x8C176C        # exe afxEmptyString m_pchData ([0x8C1758])

SETS = {
    'plain': dict(line=b'OB "Hero" "Orc" 15 100 200 7 9',
                  actionid=0x4F42, x1=15, x2=100, x3=200, x4=7, x5=9,
                  nmatch=5),
    'empty': dict(line=b'', actionid=0, x1=0, x2=0, x3=0, x4=0, x5=0,
                  nmatch=0),
    'extreme': dict(line=b'"-1"', actionid=0xFFFF8000, x1=0x7FFFFFFF,
                    x2=0x80000000, x3=0x1F, x4=0xFFFF, x5=0x10000,
                    nmatch=5),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)           # zeros: flags/strings/dest pre-state
    dblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('sdata', dblk, 4, 'val')])
    m.uc.mem_write(SRC, struct.pack('<iii', 0, len(inp['line']),
                                    len(inp['line'])) + inp['line'])
    m.uc.mem_write(RTB, struct.pack('<I', M1))
    m.uc.mem_write(RBB, struct.pack('<I', M2))
    # param CString: by-value bits = its pch -> the line buffer
    m.set_arg('sdata', 0, struct.pack('<I', SRC + 12))

    def a(key):
        return addrs[key + ('_orig' if side == 'orig' else '_ours')]

    m.add_stub({'name': 'CAIUtil::ReadTo',
                'addr': a('readto'),
                'conv': 'cdecl',
                'nargs': 2 if side == 'orig' else 3,   # ours extra H arg
                'pop': 0,
                'arg_masks': [0, 0, 0xFF],
                'inline_ok': True,   # arity pair: drop from call compare
                'default': {'ret': RTB}})
    m.add_stub({'name': 'CAIUtil::ReadBetween',
                'addr': a('readbet'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, 0],
                'default': {'ret': RBB}})
    m.add_stub({'name': 'strtol',
                'addr': a('strtol'),
                # ours calls through the IAT slot: call dword ptr [0x103fafc]
                'kind': 'iat' if side == 'ours' else None,
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'arg_masks': [0, 0, 0],   # per-image temp pch/len/ptr
                'default': {'ret': inp['actionid'] & 0xFFFFFFFF}})
    m.add_stub({'name': 'sscanf',
                'addr': a('sscanf'),
                'conv': 'cdecl', 'nargs': 7, 'pop': 0,
                'arg_masks': [0] * 7,   # buf/fmt are per-image temp ptrs
                # out-params through the pushed target ptrs (slots 2..6:
                # this+0xB6 / +0xCA / +0xCE / +0xBA / +0xBE)
                'rets_writes': [[(2, [(inp['x1'] & 0xFFFFFFFF, 4)]),
                                 (3, [(inp['x2'] & 0xFFFFFFFF, 4)]),
                                 (4, [(inp['x3'] & 0xFFFFFFFF, 4)]),
                                 (5, [(inp['x4'] & 0xFFFFFFFF, 4)]),
                                 (6, [(inp['x5'] & 0xFFFFFFFF, 4)])]],
                'default': {'ret': inp['nmatch']}})
    m.add_stub({'name': 'CAIObjectType::Read',
                'addr': a('objread'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],
                'rets': [0x11, 0x12, 0x13]})
    m.add_stub({'name': 'CString::copy-ctor',
                'addr': a('copy'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx',
                'ret': 'ecx'})
    m.add_stub({'name': 'CString::ctor(PBD)',
                'addr': a('pbd'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'arg_cstr': [None, 1],
                'store_this': [(0, 4, EMPTY_PCH)],
                'inline_ok': True})
    m.add_stub({'name': 'CString::ctor(DH)',
                'addr': a('dh'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, None],   # (ch, rep) probe
                'inline_ok': True})
    m.add_stub({'name': 'CString::dtor',
                'addr': a('dtor'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::ctor-default',
                    'addr': addrs['xz_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0],
                    'stores': [(0, 4, EMPTY_PCH)], 'ret': 'ecx',
                    'inline_ok': True})
    m.add_stub({'name': 'CString::op=',
                'addr': a('opstr'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx',
                'ret': 'ecx', 'inline_ok': True})
    return m
