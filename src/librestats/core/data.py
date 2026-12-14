"""Spreadsheet-independent input assembly. No implicit positional joins across sheets."""
from dataclasses import dataclass
import re

_CELL = r'\$?[A-Za-z]+\$?[1-9][0-9]*'
_RANGE = re.compile(_CELL + r'(?::' + _CELL + r')?')
MAX_CELLS = 2_000_000


def column_name(index):
    out = ''
    index += 1
    while index:
        index, rem = divmod(index-1, 26)
        out = chr(65+rem) + out
    return out


def parse_ranges(text, default_sheet):
    """Semicolon-separated local A1 ranges; optional literal Sheet! prefix."""
    result = []
    for item in text.replace('\n', ';').split(';'):
        if not item.strip():
            continue
        sheet, sep, address = item.strip().rpartition('!')
        if not sep:
            sheet = default_sheet
        else:
            sheet = sheet.strip()
        address = address.strip()
        if not sheet or not _RANGE.fullmatch(address):
            raise ValueError(f'Invalid range / Plage invalide : {item}')
        result.append((sheet, address))
    if not result:
        raise ValueError('Specify at least one range / Indiquer au moins une plage.')
    return result


@dataclass(frozen=True)
class Block:
    sheet: str
    row: int  # zero-based header row
    col: int
    values: tuple


@dataclass(frozen=True)
class Dataset:
    ids: tuple
    names: tuple
    rows: tuple
    mode: str
    sources: tuple
    lengths: tuple

    def legacy(self):
        return list(self.ids), list(self.names), [list(r) for r in self.rows]


def missing(value):
    return value is None or (isinstance(value, str) and not value.strip())


def assemble(blocks, mode='aligned', id_mode='auto', id_block=None):
    """Aligned data preserve physical row identity. Independent groups may differ in length.

    A separate ID range must be one column on the same observation rows and sheet,
    with or without its header.
    No data are changed, coerced or silently dropped. Padding exists only in
    independent mode and is represented by empty strings, never zeros.
    """
    if mode not in ('aligned','independent') or id_mode not in ('auto','first','separate','rows'):
        raise ValueError('Invalid data mode / Mode de données invalide.')
    if not blocks:
        raise ValueError('No data / Aucune donnée.')
    if mode == 'independent' and id_mode != 'auto':
        raise ValueError('Independent samples do not use IDs / Groupes indépendants sans identifiant.')
    first = blocks[0]
    names, cols, sources, positions = [], [], [], {}
    total = 0
    for b in blocks:
        if len(b.values) < 2 or not b.values[0]:
            raise ValueError('Header and observations required / En-tête et observations requis.')
        width = len(b.values[0])
        if any(len(r) != width for r in b.values):
            raise ValueError('Non-rectangular block / Bloc non rectangulaire.')
        total += len(b.values)*width
        if total > MAX_CELLS:
            raise ValueError('Too many cells / Trop de cellules.')
        if mode == 'aligned' and (b.sheet, b.row, len(b.values)) != (first.sheet, first.row, len(first.values)):
            raise ValueError('Aligned ranges must share sheet and rows / Plages alignées : mêmes feuille et lignes.')
        for j in range(width):
            pos = (b.sheet, b.col+j, b.row, b.row+len(b.values)-1)
            if any(max(lo,pos[2])<=min(hi,pos[3]) for lo,hi in positions.get(pos[:2],())):
                raise ValueError('Overlapping ranges / Plages superposées.')
            positions.setdefault(pos[:2],[]).append(pos[2:])
            name = b.values[0][j]
            names.append('' if missing(name) else str(name).strip())
            cols.append(tuple('' if missing(r[j]) else r[j] for r in b.values[1:]))
            letter = column_name(b.col+j)
            sources.append(f'{b.sheet}!{letter}{b.row+1}:{letter}{b.row+len(b.values)}')
    if id_mode == 'first':
        ids = cols.pop(0); names.pop(0); sources.pop(0)
    elif id_mode == 'separate':
        b=id_block
        if b is None or b.sheet!=first.sheet or (b.row,len(b.values)) not in ((first.row,len(first.values)),(first.row+1,len(first.values)-1)) or any(len(r)!=1 for r in b.values):
            raise ValueError('ID range must be one aligned column / Plage ID : une colonne alignée.')
        if (b.sheet,b.col) in positions:
            raise ValueError('ID range must be separate / Plage ID distincte des variables.')
        ids=tuple(r[0] for r in b.values[1 if b.row==first.row else 0:])
    else:
        n=max(map(len,cols))
        ids=tuple(str(first.row+i+2) if id_mode=='rows' else str(i+1) for i in range(n))
    if not cols or any(not v for v in names) or len(set(names)) != len(names):
        raise ValueError('Unique nonempty variable names required / Noms de variables uniques et non vides requis.')
    if any(missing(v) for v in ids):
        raise ValueError('Missing IDs / Identifiants manquants.')
    ids=tuple(str(v).strip() for v in ids)
    if len(set(ids))!=len(ids):
        raise ValueError('Duplicate IDs / Identifiants en double.')
    n=max(map(len,cols))
    if n<2:
        raise ValueError('At least two rows required / Au moins deux lignes requises.')
    if n*len(cols)>MAX_CELLS:
        raise ValueError('Assembled table too large / Tableau assemblé trop grand.')
    lengths=tuple(map(len,cols))
    rows=tuple(tuple(c[i] if i<len(c) else '' for c in cols) for i in range(n))
    return Dataset(ids,tuple(names),rows,mode,tuple(sources),lengths)
