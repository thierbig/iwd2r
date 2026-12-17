"""0x5EFB60 CScreenCharacter::sub_5EFB60(FILE* file, STRREF strDescription)
-- static cdecl description line wrapper: sText = "     " + FetchString(str),
loop Mid(nStart, 70) while nStart < length: newline found -> SetAt(pos,0)
and fprintf("%s\n"), advance pos+1; no newline and length < 70 -> fputs and
stop; no newline, length == 70 -> ReverseFind(' '), SetAt(pos,0),
fprintf, advance pos+1 (the no-space SetAt(-1) original bug is avoided).

CString representation differs (exe MFC COW vs ours compat deep), so the
construct/operator+/Mid/dtors and the CRT emitters are stubbed with shared
contracts: the operator+ writes the sText pchData pointer (with its
length header at -8), Mid writes the line pchData pointer; Find/ReverseFind
are scripted; exe SetAt runs the real MFC byte store while ours is the
inline compat store -- both patch the planted line buffer (no call event on
either side).  fprintf/fputs compare their format/data bytes.
"""

import struct

CASE = {
    'name': 'CScreenCharacter::sub_5EFB60',
    'short': 'ScreenChar::DescriptionLines',
    'exe': 0x5EFB60,
    'ours': ('map', '?sub_5EFB60@CScreenCharacter@@SAXPAU_iobuf@@I@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'fetch_orig': 0x427B60,
        'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
        'cctor_orig': 0x7FCC88,
        'cctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cadd_orig': 0x7FCDFD,
        'cadd_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'cmid_orig': 0x7FA960,
        'cmid_ours': ('map', '?Mid@CString@@QBE?AV1@HH@Z'),
        'cfind_orig': 0x7FD095,
        'cfind_ours': ('map', '?Find@CString@@QBEHD@Z'),
        'crev_orig': 0x7FAB40,
        'crev_ours': ('map', '?ReverseFind@CString@@QBEHD@Z'),
        'fprintf_orig': 0x7E89C1,
        'fprintf_ours': ('map', '_fprintf'),
        'fputs_orig': 0x7E8973,
        'fputs_ours': ('import', 'fputs'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    dummy = blk_alloc(0x10)
    fileb = blk_alloc(4)
    strb = blk_alloc(4)
    tb = blk_alloc(0x80)
    lb = blk_alloc(0x80)
    fslot = blk_alloc(8)
    TEXTPTR = tb + 8
    LINEPTR = lb + 8
    m = Machine(side, pe, addrs[side], 'cdecl', dummy, 0x10,
                [('file', fileb, 4, 'val'), ('strref', strb, 4, 'val')])
    m.set_arg('file', 0, struct.pack('<I', 0x1234))
    m.set_arg('strref', 0, struct.pack('<I', inp.get('strref', 0x4321)))
    # pchData headers at -8/-4 (refs, len, alloc) + chars
    m.uc.mem_write(tb, struct.pack('<iii', 1, inp['text_len'], inp['text_len']))
    m.uc.mem_write(TEXTPTR, b'X' * 0x40 + b'\0')
    m.uc.mem_write(lb, struct.pack('<iii', 1, inp['line_len'], inp['line_len']))
    m.uc.mem_write(LINEPTR, b'Y' * 0x60 + b'\0')
    m.uc.mem_write(fslot, struct.pack('<I', TEXTPTR))

    m.add_stub({'name': 'CBaldurEngine::FetchString', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, None],
                'default': {'ret': fslot}})
    m.add_stub({'name': 'CString::CString(char const*)', 'kind': 'code',
                'addr': addrs['cctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0],
                'arg_cstr': [None, True], 'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator+', 'kind': 'code',
                'addr': addrs['cadd_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 12 if side == 'orig' else 0,
                'arg_masks': [0, 0, 0],
                'default': {'ret': 0, 'writes': [(0, [TEXTPTR])]}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'CString::Mid', 'kind': 'code',
                'addr': addrs['cmid_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, 0, None, None],
                'default': {'ret': 0, 'writes': [(0, [LINEPTR])]}})
    m.add_stub({'name': 'CString::Find', 'kind': 'code',
                'addr': addrs['cfind_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'default': {'ret': inp.get('find', -1)}})
    m.add_stub({'name': 'CString::ReverseFind', 'kind': 'code',
                'addr': addrs['crev_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'default': {'ret': inp.get('revfind', -1)}})
    m.add_stub({'name': 'fprintf', 'kind': 'code',
                'addr': addrs['fprintf_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [None, None, None],
                'arg_cstr': [None, True, True], 'default': {'ret': 0}})
    m.add_stub({'name': 'fputs', 'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['fputs_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [None, None],
                'arg_cstr': [True, None], 'default': {'ret': 0}})
    return m


SETS = {
    # short line, no newline: fputs once and break
    'short-fputs': dict(text_len=5, line_len=5, find=-1, revfind=-1),
    # newline at 3: SetAt(3), fprintf, nStart=4 >= text_len 4
    'newline-3': dict(text_len=4, line_len=4, find=3, revfind=-1),
    # 70-char line without newline: ReverseFind space at 60 -> fprintf,
    # nStart=61 < 75 -> second iteration -> nStart=122 stops
    'space-wrap-70': dict(text_len=75, line_len=70, find=-1, revfind=60),
    # exact 70-char line, ReverseFind at 0: SetAt(0), fprintf, nStart=1 < 71
    'space-at-zero': dict(text_len=71, line_len=70, find=-1, revfind=0),
    # empty text: loop never entered
    'empty': dict(text_len=0, line_len=0, find=-1, revfind=-1),
}
