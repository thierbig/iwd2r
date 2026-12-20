"""0x6B5D80 CGameAnimationTypeMonsterMulti::ChangeDirection(this, SHORT nDirection)

Exe 0x6B5D80-0x6B61D6 (1110 B), ours src/CGameAnimationTypeMonsterMulti.cpp:403.
Entry UTIL_ASSERT(m_currentVidCell != NULL) (UtilAssert 0x780C00, line
0x28BA) noreturn both sides.  Stores m_currentBamDirection, sets
m_currentVidCell = m_currentVidCellBase, then computes
m_splitDirectionBamChar:
  dir > m_extendDirectionTest -> '0' + 16 - (CHAR)dir  (exe 0x40 - cl)
  otherwise                   -> '0' + (CHAR)dir       (exe 0x30 + cl)
and loops quad = 0 .. m_nQuadrants-1 over the CVidCell array at
m_currentVidCell (stride 0xDA):
  if m_bSplitBams (dword):
      rebuild the cell's resref from GetResRef().GetResRefStr().Left(7) +
      m_splitDirectionBamChar through a CResRef temp and inlined
      CVidCell::SetResRef (exe: GetResRefStr 0x78AA30, CString_Left 0x7FAA72,
      CString operator+ 0x7FA83C, CResRef ctor 0x78A970, CResHelper
      SetResRef 0x4428A0/0x442990, and the non-extend compare 0x40F940;
      ours: GetResRefStr, CString::Left, operator+, CResRef ctor,
      CVidCell::SetResRef, CString::Release); all resref-chain calls are
      stubbed inline_ok on their own side, and the exe's 0x40F940 compare
      returns 1 so its non-extend arm skips the resource request block
      (both sides' StubSetResRef only reproduce the real consumer effect,
      m_bDoubleSize = m_bDoubleBlit at cell+0xD6);
      m_cPalette.m_nAUCounterBase (cell+0xC) = (int)m_currentVidCell.
  SequenceSet(9*seq - dir + 16 if dir > test else 9*seq + dir) on
  m_currentVidCell[quad].

Cells are one external zeroed block of 4*0xDA bytes at the same address on
both sides; the cell palette-counter store (cell+0xC) and the stub-emulated
m_bDoubleSize store (cell+0xD6) compare in the write log, and the ordered
SequenceSet receiver tokens (base+quad*0xDA) and args compare in the call
log.  Sets sweep m_bSplitBams 0/1, extend/noextend, dir == test, neg dir,
nQuadrants 0/1/3, m_bDoubleBlit 0/1, zero and large seq, and the null-cell
assert.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::ChangeDirection',
    'short': 'MonsterMulti::ChangeDirection',
    'exe': 0x6B5D80,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterMulti@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 0x820,
    'members': ('m_currentVidCell', 'm_currentVidCellBase',
                'm_currentBamSequence', 'm_currentBamDirection',
                'm_extendDirectionTest', 'm_nQuadrants', 'm_bDoubleBlit',
                'm_bSplitBams', 'm_splitDirectionBamChar'),
    'field_mapped': True,
    'extra': {
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # exe resref chain (all inline_ok)
        'getresstr_orig': 0x78AA30,
        'left_orig': 0x7FAA72,
        'plus_orig': 0x7FA83C,
        'cresctor_orig': 0x78A970,
        'setres_a_orig': 0x4428A0,
        'setres_b_orig': 0x442990,
        'opeq_orig': 0x78ABB0,
        'cstrdtor_orig': 0x7FCC1A,
        'compare_orig': 0x40F940,
        # ours resref chain (all inline_ok)
        'getresstr_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'plus_ours': ('map', '??H@YA?AVCString@@ABV0@D@Z'),
        'cresctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'setres_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'release_ours': ('map', '?Release@CString@@AAEXXZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

STRIDE = 0xDA


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cells = blk_alloc(0x400)
    cur0 = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur0))
    m.set_this(off['m_currentVidCellBase'], pack('<I', cells))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_currentBamDirection'], pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], pack('<B', inp['test'] & 0xFF))
    m.set_this(off['m_nQuadrants'], pack('<B', inp['nquad'] & 0xFF))
    m.set_this(off['m_bDoubleBlit'], pack('<I', inp['dblblit']))
    m.set_this(off['m_bSplitBams'], pack('<I', inp['split']))
    m.set_this(off['m_splitDirectionBamChar'], b'\0')

    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})

    def sub(name, key, conv, nargs, pop, **kw):
        m.add_stub(dict({'name': name, 'kind': 'code',
                         'addr': addrs[key + '_' + side], 'conv': conv,
                         'nargs': nargs, 'pop': pop,
                         'inline_ok': True, 'default': {'ret': 0}}, **kw))

    if side == 'orig':
        sub('CResRef::GetResRefStr', 'getresstr', 'thiscall', 1, 4)
        sub('CString::Left', 'left', 'thiscall', 2, 8)
        sub('CString operator+', 'plus', 'cdecl', 3, 12)
        sub('CResRef::CResRef(CString)', 'cresctor', 'thiscall', 1, 4)
        sub('CVidCell::SetResRef#1', 'setres_a', 'thiscall', 3, 12)
        sub('CVidCell::SetResRef#2', 'setres_b', 'thiscall', 3, 12)
        sub('CResRef::operator==', 'opeq', 'thiscall', 1, 4)
        sub('CString::~CString', 'cstrdtor', 'thiscall', 0, 0)
        # non-extend arm compare: return 1 so the inlined request block is
        # skipped (no stub would otherwise model its resource side effects)
        sub('CResRef::operator==', 'compare', 'thiscall', 1, 4,
            default={'ret': 1})
    else:
        sub('CResRef::GetResRefStr', 'getresstr', 'thiscall', 1, 4)
        sub('CString::Left', 'left', 'thiscall', 2, 8)
        sub('CString operator+(CString,char)', 'plus', 'cdecl', 3, 0)
        sub('CResRef::CResRef(CString)', 'cresctor', 'thiscall', 1, 4)
        # reproduce CVidCell::SetResRef's only cell-visible store
        sub('CVidCell::SetResRef', 'setres', 'thiscall', 4, 16,
            action='store_this', stores=[(0xD6, 4, inp['dblblit'])])
        sub('CString::Release', 'release', 'thiscall', 0, 0)
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True, 'keep_eax': True,
                    'default': {'ret': 0}})
    return m


_W = dict(seq=3, dir=2, test=15, split=0, nquad=3, dblblit=0, gate_null=0)
SETS = {
    'split0-noextend-q3': dict(_W),
    'split0-extend-q3': dict(_W, dir=16),
    'split0-dir-eq-test': dict(_W, dir=15, test=15),
    'split0-test0-dir1': dict(_W, dir=1, test=0),
    'split1-noextend-q3': dict(_W, split=1),
    'split1-extend-q3': dict(_W, split=1, dir=16),
    'split1-noextend-dblblit1': dict(_W, split=1, dblblit=1),
    'split1-extend-dirl17': dict(_W, split=1, dir=17, test=15),
    'split1-noextend-neg-dir': dict(_W, split=1, dir=-1),
    'split1-noextend-q1': dict(_W, split=1, nquad=1),
    'split1-extend-q0': dict(_W, split=1, dir=16, nquad=0),
    'split1-dir-eq-test': dict(_W, split=1, dir=15, test=15),
    'split1-zero': dict(_W, split=1, seq=0, dir=0, test=0, nquad=2),
    'split1-large-seq': dict(_W, split=1, seq=3600, dir=16, nquad=2, dblblit=1),
    'gate-null': dict(_W, gate_null=1),
}
