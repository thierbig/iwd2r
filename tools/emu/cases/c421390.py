# Emulator case: CAIUtil::ReadBetween (exe 0x421390, ours via map).
#
# static CString CAIUtil::ReadBetween(CString& line, CString sep)
#   cdecl, sret on both sides (returns CString by value) -> returns 'ptr'.
#   args: sret | &line | sep (by-value CString: the arg slot IS the object,
#   its content is the pch). Both sides verified identical:
#     exe 0x421390: arg1=[esp+0x30] sret (receives CString("") in both early
#       arms at 0x421413/0x421438), arg2=[esp+0x34] &line (edi), arg3=[esp+0x38]
#       sep; bare ret, caller pops 0xC.
#     ours 0x4896b0: ebp+8 sret, ebp+0xC &line, ebp+0x10 sep.
#
# Callee tables (thunk targets resolved against iwd2r.map for ours):
#   role              exe      ours                count/side
#   ctor(LPCTSTR)     0x7fcc88 ??0..PBD@@Z         locals x3 + 1 early-arm per set
#   def-ctor          -        ??0..XZ@@Z          ours locals x3 (flavor asym)
#   Find(LPCTSTR)     0x7fab62 ?Find..PBD@Z        x2 (line, sTemp)
#   Right(int)        0x7fa9f6 ?Right..H@Z         x2 (sTemp, sRemainder)
#   Left(int)         0x7faa72 ?Left..H@Z          x1 (sBetween)
#   op=(const CStr&)  0x7fcd07 ??4..ABV0@@Z        x4 (sTemp,sBetween,sRemainder,line)
#   op=(LPCTSTR)      0x7fcd57 ??4..PBD@Z          x2 (sTemp="", sRemainder="")
#   ~CString          0x7fcc1a ??1..XZ@@Z          x7 (3 temps + epilogue x4)
#   copy-ctor         0x7fc98f ??0..ABV0@@Z        x1 (return sBetween / sTemp arm)
#
# Compiler notes absorbed by the case:
#   - exe constructs the three locals with CString(LPCTSTR ""); ours uses the
#     default ctor. One spec name, inline_ok on both hooks (args differ in
#     arity, never compared). exe's early-return arms and ours' single merged
#     arm both call ctor(LPCTSTR "") on the sret slot -> same per-set count.
#   - both sides park the nested Right/Left sret in a dead arg slot
#     (exe [esp+0x38]-family lea, ours lea eax,[ebp+0xC]) -> STACK*.
#   - both sides compile `sTemp = ""` / `sRemainder = ""` to op=(LPCTSTR).
#
# Stub doctrine (mirrors c4215f0 = ReadToChar, same shape):
#   RECORDED: Find (rets scripted per set: [start, end] - these drive the js/
#     jge control flow, so the scripts ARE the branch input), Right/Left
#     (rets scripted to planted page pchs), op=(const CString&) (action copies
#     [src]->[this] so sTemp.pch becomes real and the native sTemp.GetLength()
#     reads planted data), op=(LPCTSTR) (arg_cstr; action plants EMPTY_PCH so
#     the literal addresses 0x8c5cf8/ours never leak), copy-ctor (copy action),
#     ~CString (no-op; arg/ret compared -> pins the temp count).
#   INLINE_OK: ctors only (arity asym above).
# The returned sret object content is compared as STACK* (c4215f0 precedent).

import struct

# exe CString callee entry points (from the exe disasm of 0x421390's body).
EXE_CTOR = 0x7fcc88   # CString::CString(LPCTSTR)
EXE_FIND = 0x7fab62   # int CString::Find(LPCTSTR) const
EXE_RIGHT = 0x7fa9f6  # CString CString::Right(int) const (sret)
EXE_LEFT = 0x7faa72   # CString CString::Left(int) const (sret)
EXE_EQREF = 0x7fcd07  # CString& CString::operator=(const CString&)
EXE_EQPTR = 0x7fcd57  # CString& CString::operator=(LPCTSTR)
EXE_COPY = 0x7fc98f   # CString::CString(const CString&) (sret)
EXE_DTOR = 0x7fcc1a   # CString::~CString

CASE = {
    'name': 'CAIUtil::ReadBetween',
    'short': 'ReadBetween: text before 2nd sep, remainder back into line',
    'exe': 0x421390,
    'ours': ('map', '?ReadBetween@CAIUtil@@SA?AVCString@@AAV2@V2@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 4,
    'members': (),
    'extra': {
        'find_orig': EXE_FIND, 'find_ours': ('map', '?Find@CString@@QBEHPBD@Z'),
        'right_orig': EXE_RIGHT, 'right_ours': ('map', '?Right@CString@@QBE?AV1@H@Z'),
        'left_orig': EXE_LEFT, 'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'eq_orig': EXE_EQREF, 'eq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'eqz_orig': EXE_EQPTR, 'eqz_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'copy_orig': EXE_COPY, 'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': EXE_DTOR, 'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'defctor_ours': ('map', '??0CString@@QAE@XZ'),
        'ctorlit_ours': ('map', '??0CString@@QAE@PBD@Z'),
    },
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',  # sret on both sides -> STACK*
}

# Fixture pages (all inside one span, fixed on both sides so pointers compare
# as identical literals). CStringData = {nRefs, dataLength, allocLength} then
# chars at +0xC.
SRC = 0x10020000
SEP = SRC + 0x40
ST = SRC + 0x80
SB = SRC + 0xC0
SR = SRC + 0x100
EMPTY = SRC + 0x140
LINE_PCH = SRC + 12
SEP_PCH = SEP + 12
ST_PCH = ST + 12
SB_PCH = SB + 12
SR_PCH = SR + 12
EMPTY_PCH = EMPTY + 12
# Object cells for scripted sret stub returns: Right/Left return a CString
# OBJECT pointer (caller pushes EAX as the src of op=(const CString&)), so the
# scripted rets must point at mapped cells holding the pchs, not at the pchs.
OBJ = SRC + 0x180
ST_OBJ = OBJ
SB_OBJ = OBJ + 4
SR_OBJ = OBJ + 8
SRET = 0x10030000  # parked sret object, STACK* lane


def _copy_ref(m, raw):
    # op=(const CString&) / copy-ctor: this=dst, stack arg 0=src obj; copy the
    # pch cell so the destination aliases the planted page.
    m.uc.mem_write(raw[0], bytes(m.uc.mem_read(raw[1], 4)))
    return (raw[0], [])


def _assign_empty(m, raw):
    # op=(LPCTSTR) for "": ignore the (per-image) literal address, plant the
    # shared empty page so later native GetLength/Find reads are identical.
    m.uc.mem_write(raw[0], struct.pack('<I', EMPTY_PCH))
    return (raw[0], [])


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    lblk = blk_alloc(4)
    cblk = blk_alloc(4)
    rblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', lblk, 4,
                [('sret', rblk, 4, 'val'), ('line', lblk, 4, 'ref'),
                 ('sep', cblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('line', 0, struct.pack('<I', LINE_PCH))
    m.set_arg('sep', 0, struct.pack('<I', SEP_PCH))

    def page(base, text):
        b = text.encode('latin-1')
        m.uc.mem_write(base, struct.pack('<iii', 0, len(b), len(b)) + b + b'\0' * 4)

    page(SRC, inp['line'])
    page(SEP, inp['sep'])
    page(ST, inp['st'])  # intended sTemp: line after the first sep
    page(SB, inp['sb'])  # intended sBetween
    page(SR, inp['sr'])  # intended sRemainder
    m.uc.mem_write(EMPTY, struct.pack('<iii', 0, 0, 0))
    m.uc.mem_write(OBJ, struct.pack('<III', ST_PCH, SB_PCH, SR_PCH) + b'\0' * 20)

    def stub(name, addr, nargs, pop, rets=None, cstr=None, inline=False,
             action=None):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall', 'nargs': nargs,
             'pop': pop, 'inline_ok': inline}
        if rets is not None:
            d['rets'] = rets
        else:
            d['default'] = {'ret': 0}
        if cstr is not None:
            d['arg_cstr'] = cstr
        if action is not None:
            d['action'] = action
        m.add_stub(d)

    # Recorded: args + (scripted) rets compared.
    stub('CString::Find', addrs['find_' + side], 1, 4,
         rets=inp['find_rets'], cstr=[None, 1])
    stub('CString::Right', addrs['right_' + side], 2, 8,
         rets=inp['right_rets'])
    stub('CString::Left', addrs['left_' + side], 2, 8,
         rets=inp['left_rets'])
    stub('CString::op=', addrs['eq_' + side], 1, 4, action=_copy_ref)
    stub('CString::op=empty', addrs['eqz_' + side], 1, 4, cstr=[None, 1],
         action=_assign_empty)
    stub('CString::copy-ctor', addrs['copy_' + side], 1, 4, action=_copy_ref)
    stub('CString::dtor', addrs['dtor_' + side], 0, 0)
    # Absorbed: local-ctor flavor differs (exe ctor(LPCTSTR "") x3 + early-arm
    # call; ours def-ctor x3 + ctor(LPCTSTR) at the merged early arm).
    if side == 'orig':
        stub('CString::ctor', EXE_CTOR, 1, 4, cstr=[None, 1], inline=True)
    else:
        stub('CString::ctor', addrs['defctor_ours'], 0, 0, inline=True)
        stub('CString::ctor', addrs['ctorlit_ours'], 1, 4, cstr=[None, 1],
             inline=True)
    return m


# st/sb/sr hold the intended Right/Left results so the scripted pchs point at
# genuinely-sized pages (the subject reads sTemp.GetLength() natively).
SETS = {
    'short-line': dict(line='RE', sep='RE\n', st='', sb='', sr='',
                       find_rets=[], right_rets=[], left_rets=[]),
    'no-tag': dict(line='HELLO', sep='RE\n', st='', sb='', sr='',
                   find_rets=[-1], right_rets=[], left_rets=[]),
    'tag-at-end': dict(line='ABRE\n', sep='RE\n', st='', sb='', sr='',
                       find_rets=[2, -1], right_rets=[], left_rets=[]),
    'no-second-tag': dict(line='ABRE\nCDEF', sep='RE\n', st='CDEF', sb='',
                          sr='', find_rets=[2, -1], right_rets=[ST_OBJ],
                          left_rets=[]),
    'normal-split': dict(line='AARE\nB\nRE\nCC', sep='RE\n', st='B\nRE\nCC',
                         sb='B\n', sr='CC', find_rets=[2, 2],
                         right_rets=[ST_OBJ, SR_OBJ], left_rets=[SB_OBJ]),
    'remainder-boundary': dict(line='AARE\nBRE\n', sep='RE\n', st='BRE\n',
                               sb='B', sr='', find_rets=[2, 1],
                               right_rets=[ST_OBJ], left_rets=[SB_OBJ]),
}
