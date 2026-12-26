"""c41dbd0 -- differential emu case for CAIScriptFile::ParseObjectFunction.

exe 0x41DBD0 vs ours ?ParseObjectFunction@CAIScriptFile@@QAE?AVCAIObjectType@@
VCString@@@Z.

Shape: sret-thiscall, ret 8 -- hidden sret CAIObjectType (0x3C bytes, EAX =
sret) plus the CString sLine parameter BY VALUE (a 4-byte CString object copy
on the stack).  Body: element = ReadToChar(sLine, '(');  restOfString =
ReadAfterChar(sLine, '(');  restOfString = restOfString.Left(GetLength()-1)
(strips the trailing ')');  object = ParseObjectType(restOfString);
specialCase = DecodeSpecialCase(element);  then the five-slot guard loop over
object.m_SpecialCase (16-bit count, break on the first zero byte) -- if
count < 5 the special case is stored at the break index and SetSpecialCase
copies the array back onto itself, else ParseError("Too many nested
functions.");  return object.

Fixture (c41d3c0 recipe): every object-producing stub (11-param ctor,
ParseObjectType, op=) carries the same per-set designed CAIObjectType image
via store_this / assign-through-receiver, so exe's stack object + epilogue
op= and ours' call sequence converge on the tracked sret block.  ParseObjectType
is stubbed (its own differential is case c41d3c0) and plants the image
through the tracked `this` lane (machine.py store_this writes via ECX; the
writes are symmetric on both sides).  The special-case loop drives off the
designed m_SpecialCase array baked into the op= image: the first zero byte
picks the break index on both sides, the all-nonzero set runs the loop to
five and fires ParseError instead -- the pe call (arg_cstr records the
literal) is the tracked control-flow proof of the guard loop.  SetSpecialCase
is a 5-byte copy_ecx of its arg through the receiver, mirroring both real
bodies' self-copy.  NOTE: the tArr[count] = specialCase byte store and the
idempotent SetSpecialCase copy land in each side's own stack frame -- the
dropped lane -- so the stored byte VALUE is compared through nothing; the
loop's break position and the error arm are what the differential tracks
here (store_this docstring, machine.py:928).

CString plumbing hidden inline_ok (c41d3c0 recipe): op= 0x7FCD07 and copy
ctor 0x7FC98F assign_ecx deref=True; literal ctor 0x7FCC88 assign_ecx
deref=False (ParseError's argument); Left ret='arg0' + rets_writes payload
blob (sret-thiscall 2/8 -- CString by value returns take the hidden sret as
stack arg 0); dtor 0x7FCC1A stubbed so planted blobs are never freed;
ReadToChar/ReadAfterChar ret='arg0' + rets_writes blob scripts; our /GS
cookie check keeps EAX.  DecodeSpecialCase is a thiscall 1/4 stub (CString
by value) whose recorded arg_cstr proves `element` reached it.

Sets (all distinct images, no store can pass as a constant):
  basic      'NEAREST([EA.GENERAL])' -> element NEAREST, rest
             '[EA.GENERAL]', sc array [1,2,0,0,0] breaks at index 2, dsc=3
  zero0      'NEARESTENEMY([EA])' -> sc array all zero, breaks at index 0,
             dsc=0 (stores a zero -- the write is still made)
  full4      'MYSELF([EA])' -> sc [9,8,7,6,0] breaks at index 4, dsc=5
  toomany    sc [1,2,3,4,5] -> loop exhausts, ParseError("Too many nested
             functions."), dsc=7, no store call after the loop... SetSpecialCase
             is inside the count<5 arm only, so ssc must NOT fire
  empty_line '' -> rtc/rac/Left all hand back empty blobs, Left(-1) on the
             zero-length rest, dsc('')=0, sc [4,3,0,0,0] breaks at 2

Expected verdict EQUAL(state) (exe's epilogue re-inits the sret with its
image's empty CString singleton before op=, and name/pointer lanes
normalize per side); plain EQUAL is also accepted.  The toomany set flips
the error arm (pe fires, ssc must not), the others flip the break index
and every image byte.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CAIScriptFile::ParseObjectFunction',
    'short': 'ParseObjectFunction(CString) -> CAIObjectType: ReadToChar/'
             'ReadAfterChar/Left(-1) split, ParseObjectType, special-case '
             'guard loop, "Too many nested functions." arm',
    'exe': 0x41DBD0,
    'ours': ('map', '?ParseObjectFunction@CAIScriptFile@@QAE?AVCAIObjectType@@VCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScriptFile',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rtc_orig': 0x41DF20,       # exe ReadToChar(CString&, char)
        'rtc_ours': ('map', '?ReadToChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
        'rac_orig': 0x41DFE0,       # exe ReadAfterChar(CString&, char)
        'rac_ours': ('map', '?ReadAfterChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
        'pot_orig': 0x41D3C0,       # exe ParseObjectType(CString&) (case c41d3c0)
        'pot_ours': ('map', '?ParseObjectType@CAIScriptFile@@QAE?AVCAIObjectType@@AAVCString@@@Z'),
        'dsc_orig': 0x41CF90,       # exe DecodeSpecialCase(CString)
        'dsc_ours': ('map', '?DecodeSpecialCase@CAIScriptFile@@QAEEVCString@@@Z'),
        'ssc_orig': 0x40D430,       # exe CAIObjectType::SetSpecialCase(const BYTE*)
        'ssc_ours': ('map', '?SetSpecialCase@CAIObjectType@@QAEXPBE@Z'),
        'pe_orig': 0x41D310,        # exe ParseError(CString)
        'pe_ours': ('map', '?ParseError@CAIScriptFile@@QAEXVCString@@@Z'),
        'otct_orig': 0x40AE80,      # exe CAIObjectType 11-param ctor
        'otct_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'otop_orig': 0x40B6E0,      # exe CAIObjectType::operator=
        'otop_ours': ('map', '??4CAIObjectType@@QAEAAV0@ABV0@@Z'),
        'csleft_orig': 0x7FAA72,    # exe CString::Left(int)
        'csleft_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'csop_orig': 0x7FCD07,      # exe CString::operator=(const CString&)
        'csop_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cscopy_orig': 0x7FC98F,    # exe CString copy ctor (element -> DecodeSpecialCase)
        'cscopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cspbd_orig': 0x7FCC88,     # exe CString::CString(const char*)
        'cspbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdt_orig': 0x7FCC1A,      # exe CString::~CString (must not free)
        'csdt_ours': ('map', '??1CString@@QAE@XZ'),
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'ptr',       # hidden sret; EAX = sret block, bytes via writes
}


# CAIObjectType field offsets (exe-side frozen invariants; src/CAIObjectType.h
# pins the same layout with static_asserts, so both sides share these).
_OFF_FIELDS = [(0x04, 1), (0x05, 1), (0x06, 1), (0x07, 1), (0x08, 1),
               (0x13, 1), (0x14, 1), (0x15, 1), (0x16, 1)]


def image_stores(inp, name_pch):
    """Full final CAIObjectType image as (offset, nbytes, value) stores.

    m_SpecialCase (0x0E..0x12) carries the set's designed loop array: the
    guard loop in the code under test reads these bytes and breaks at the
    first zero, so the array IS the control-flow input.
    """
    t = inp.get('t') or [0] * 10
    sc = inp.get('sc') or [0] * 5
    st = [(0x00, 4, name_pch)]
    st += [(off, 1, v & 0xFF) for (off, _), v in zip(_OFF_FIELDS, t[:9])]
    st += [(0x0A, 4, 0xFFFFFFFF)]                    # m_nInstance = -1
    st += [(0x0E + i, 1, sc[i] & 0xFF) for i in range(5)]
    cx, cy = inp.get('c') or (0, 0)
    st += [(0x18, 4, t[9] & 0xFFFFFFFF),             # m_nClassMask
           (0x1C, 4, inp['lt'] & 0xFFFFFFFF),
           (0x20, 4, cx & 0xFFFFFFFF),
           (0x24, 4, cy & 0xFFFFFFFF),
           (0x28, 4, (inp.get('r') or 0) & 0xFFFFFFFF)]
    rc = inp.get('rc') or (0, 0, 0, 0)
    st += [(0x2C + 4 * i, 4, rc[i] & 0xFFFFFFFF) for i in range(4)]
    # cover the padding bytes too: the op= stub below copies the whole
    # 0x40-byte struct image, and every copied byte must be deterministic
    st += [(0x09, 1, 0), (0x17, 1, 0), (0x3C, 4, 0)]
    return st


def image_dwords(inp, name_pch):
    """The same 0x40-byte image as 16 dwords (rets_writes items sit at
    4*j strides, so byte gaps must be packed into their containing dword).
    Carries the padding bytes (0x09, 0x17, 0x3C..0x3F) as zeros because
    ParseObjectType's real contract copies the whole struct.
    """
    t = inp.get('t') or [0] * 10
    sc = inp.get('sc') or [0] * 5
    cx, cy = inp.get('c') or (0, 0)
    r = inp.get('r') or 0
    rc = inp.get('rc') or (0, 0, 0, 0)
    cm = t[9] & 0xFFFFFFFF
    lt = inp['lt'] & 0xFFFFFFFF

    def h(v, w):
        return (v & 0xFFFF) | (w & 0xFFFF) << 16

    return [
        name_pch & 0xFFFFFFFF,
        (t[0] | t[1] << 8 | t[2] << 16 | t[3] << 24) & 0xFFFFFFFF,
        (t[4] | 0xFFFF0000) & 0xFFFFFFFF,           # pad 0x09, m_nInstance -1
        (sc[0] | sc[1] << 8 | sc[2] << 16 | sc[3] << 24) & 0xFFFFFFFF,
        (sc[4] | t[5] << 8 | t[6] << 16 | t[7] << 24) & 0xFFFFFFFF,
        h(t[8], 0) | (cm & 0xFFFF) << 16,           # pad 0x17
        h(cm >> 16, lt),
        h(lt >> 16, cx),
        h(cx >> 16, cy),
        h(cy >> 16, r),
        h(r >> 16, rc[0]),
        h(rc[0] >> 16, rc[1]),
        h(rc[1] >> 16, rc[2]),
        h(rc[2] >> 16, rc[3]),
        (rc[3] >> 16) & 0xFFFF,
        0,                                          # pad 0x3C..0x3F
    ]


SETS = {
    'basic': {
        'line': 'NEAREST([EA.GENERAL])',
        'rtc': ['NEAREST'], 'rac': ['[EA.GENERAL])'],
        'left': '[EA.GENERAL]', 'name': 'EA.GENERAL',
        't': [7, 20, 0, 0, 0, 0, 0, 0, 0, 3], 'lt': 0,
        'sc': [1, 2, 0, 0, 0], 'dsc': 3,
    },
    'zero0': {
        'line': 'NEARESTENEMY([EA])',
        'rtc': ['NEARESTENEMY'], 'rac': ['[EA])'],
        'left': '[EA]', 'name': 'EA',
        't': [8, 21, 0, 0, 0, 0, 0, 0, 0, 5], 'lt': 0,
        'sc': [0, 0, 0, 0, 0], 'dsc': 0,
    },
    'full4': {
        'line': 'MYSELF([EA])',
        'rtc': ['MYSELF'], 'rac': ['[EA])'],
        'left': '[EA]', 'name': 'MYSELF',
        't': [9, 22, 0, 0, 0, 0, 0, 0, 0, 7], 'lt': 1,
        'sc': [9, 8, 7, 6, 0], 'dsc': 5,
    },
    'toomany': {
        'line': 'SHORTEST([EA])',
        'rtc': ['SHORTEST'], 'rac': ['[EA])'],
        'left': '[EA]', 'name': 'Z',
        't': [10, 23, 0, 0, 0, 0, 0, 0, 0, 9], 'lt': 0,
        'sc': [1, 2, 3, 4, 5], 'dsc': 7, 'perr': 1,
    },
    'empty_line': {
        'line': '',
        'rtc': [''], 'rac': [''],
        'left': '', 'name': '',
        't': [11, 24, 0, 0, 0, 0, 0, 0, 0, 11], 'lt': 0,
        'sc': [4, 3, 0, 0, 0], 'dsc': 0,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rblk = blk_alloc(0x40)                 # sret CAIObjectType return block
    slv = blk_alloc(4)                     # by-value CString cell (holds pch)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('sret', rblk, 0x40, 'ref'),
        ('sline', slv, 4, 'val')])

    def sblob(b):
        data = b.encode() if isinstance(b, str) else b
        hdr = struct.pack('<iii', -1, len(data), len(data))
        base = m.preseed_heap(len(hdr) + len(data) + 1, hdr + data + b'\0',
                              0xFF)
        return base + len(hdr)

    which = 'ours' if side == 'ours' else 'orig'
    A = lambda k: addrs[k + '_' + which]

    b_sl = sblob(inp['line'])              # sLine's CString object (its pch)
    b_rtc = [sblob(s) for s in inp['rtc']]
    b_rac = [sblob(s) for s in inp['rac']]
    b_left = sblob(inp['left'])
    name_pch = sblob(inp.get('name', ''))
    stores = image_stores(inp, name_pch)
    m.set_arg('sline', 0, struct.pack('<I', b_sl))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        if masks is not None:
            d['arg_masks'] = masks
        m.add_stub(d)

    # ---- designed-image stubs (converged both sides) --------------------
    # op= as a REAL struct copy: exe's epilogue copies its stack temp
    # (carrying the loop-written m_SpecialCase byte) into the sret block;
    # ours calls op= earlier (`object = ParseObjectType(...)`, NRVO makes
    # both operands the sret block, so it is an idempotent self-copy).
    # Both receivers are the sret block, so the ECX retval tokens match;
    # inline_ok drops the call from calls_eq because the two sides call it
    # at different program points.
    stub('CAIObjectType::op=', A('otop'), 'thiscall', 1, 4,
         action='copy_ecx', n=0x40, masks=[0, 0],
         default={'ret': 0}, inline_ok=True)
    stub('CAIObjectType::ctor11', A('otct'), 'thiscall', 11, 44,
         action='store_this', stores=stores, default={'ret': 0},
         masks=[0] + [0xFF] * 8 + [0xFFFFFFFF, 0xFF, 0xFFFFFFFF])
    # full-contract sret callee: the real ParseObjectType fills the hidden
    # sret target its caller passes as stack arg0 and returns that pointer
    # in EAX (exe pushes EAX as the op= source at 0x41dcfb).  ret='arg0'
    # + rets_writes is the machine's VC6-sret stub idiom; ours NRVOs the
    # same target straight into `object`, so both sides converge on
    # image + loop-written m_SpecialCase byte.
    stub('ParseObjectType', A('pot'), 'thiscall', 2, 8,
         ret='arg0', rets_writes=[[(0, image_dwords(inp, name_pch))]],
         arg_cstr=[None, None, True])

    # ---- parse plumbing --------------------------------------------------
    stub('ReadToChar', A('rtc'), 'thiscall', 3, 12, ret='arg0',
         rets_writes=[[(0, [p])] for p in b_rtc],
         arg_cstr=[None, None, True])
    stub('ReadAfterChar', A('rac'), 'thiscall', 3, 12, ret='arg0',
         rets_writes=[[(0, [p])] for p in b_rac],
         arg_cstr=[None, None, True])
    stub('CString::Left', A('csleft'), 'thiscall', 2, 8, ret='arg0',
         rets_writes=[[(0, [b_left])]], inline_ok=True)
    stub('DecodeSpecialCase', A('dsc'), 'thiscall', 1, 4,
         rets=[inp['dsc']], arg_cstr=[None, True], masks=[0, 0])
    # no-op: both real bodies copy the 5 bytes onto themselves (dest is
    # this->m_SpecialCase); under ours' NRVO `this` is the sret block, so a
    # copy_ecx through ECX would stomp sret+0 -- and the ECX retval would
    # normalize to per-side lane tokens.  The call itself (order + masked
    # args) is what the differential tracks here.
    stub('CAIObjectType::SetSpecialCase', A('ssc'), 'thiscall', 1, 4,
         masks=[0, 0], default={'ret': 0})
    stub('ParseError', A('pe'), 'thiscall', 1, 4, default={'ret': 0},
         arg_cstr=[None, True])

    # ---- CString substrate (hidden inline_ok both sides) -----------------
    stub('CString::op=', A('csop'), 'thiscall', 1, 4, action='assign_ecx',
         masks=[0, 0], inline_ok=True)
    stub('CString::copy', A('cscopy'), 'thiscall', 1, 4,
         action='assign_ecx', masks=[0, 0], inline_ok=True)
    stub('CString::litctor', A('cspbd'), 'thiscall', 1, 4,
         action='assign_ecx', deref=False, arg_cstr=[None, True],
         masks=[0, 0], inline_ok=True)
    stub('CString::dtor', A('csdt'), 'thiscall', 0, 0, default={'ret': 0},
         inline_ok=True)

    # ours-only /GS cookie check must not clobber the sret handback in EAX
    if side == 'ours':
        stub('@security_check_cookie', A('sec'), 'cdecl', 0, 0,
             keep_eax=True, inline_ok=True)

    return m
