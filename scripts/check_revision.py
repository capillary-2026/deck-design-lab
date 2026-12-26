"""Compare two trusted local PPTX files in presentation order. No network or text dumps."""
import argparse
import hashlib
import io
import json
import math
import re
import sys
import unicodedata
import zipfile
from itertools import zip_longest
from xml.etree import ElementTree as ET

from inspect_deck import R, inspect, rels, value, xml

EMBED = R[:-2] + 'embed'
# Preserve order, signs, precision, scale and time reference. Also catch adjacent CJK units.
TOKEN = re.compile(
    r'(?:给药后|给药前|造模后|造模前|基线|访视|第|高于|低于|增加|下降|提高|减少|降低|'
    r'[≤≥<>~≈±−+-]?\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][+-]?\d+)?|'
    r'(?:[munpμk]?g|[munpμ]?mol|[munpμ]?M|[munpμ]?L|[munpμ]?m[23]?|kDa|Da|'
    r'ETDRS|AUC|BCVA|IC50|BLQ|LLOQ|h|d)(?![a-zA-Z])|'
    r'周|天|日|小时|个月|分钟|年|字母|例|只|眼|份|倍|万|百万|[%‰/×·])'
)


def tokens(text):
    return TOKEN.findall(unicodedata.normalize("NFKC", text.replace("，", " ")).replace("–", "−"))


def metrics(lines):
    # Ignore incidental characters in prose, e.g. the last character of 示例.
    return [tokens(line) for line in lines if re.search(r'\d', line)]


def paragraphs(root):
    return tuple(value(p) for p in root.findall('.//{*}p') if value(p))


def file_digest(archive, part):
    digest = hashlib.sha256()
    with archive.open(part) as stream:
        for chunk in iter(lambda: stream.read(131072), b''):
            digest.update(chunk)
    return digest.hexdigest()


def workbook_digest(archive, part):
    """Ignore ZIP order, compression and timestamps. Compare each part by name and bytes."""
    if archive.getinfo(part).file_size > 128 * 1024**2:
        raise ValueError('workbook too large')
    with zipfile.ZipFile(io.BytesIO(archive.read(part))) as book:
        names = book.namelist()
        if (len(names) > 10000 or len(names) != len(set(names))
                or sum(f.file_size for f in book.infolist()) > 256 * 1024**2):
            raise ValueError('workbook size or duplicate parts')
        return tuple((part, file_digest(book, part)) for part in sorted(names)
                     if not part.endswith('/'))


def point_value(key, text):
    # Excel may serialize the same double as e.g. 0.004 or 4E-3.
    if key not in ('val', 'xVal', 'yVal', 'bubbleSize') or text is None:
        return text
    try:
        number = float(text)
        return number if math.isfinite(number) else text
    except ValueError:
        return text


def series_cache(chart):
    """Compare labels, formulas, point counts and indexed values for each chart."""
    result = []
    for series in chart.findall('.//{*}ser'):
        fields = []
        for key in ('tx', 'cat', 'val', 'xVal', 'yVal', 'bubbleSize'):
            seq = series.find('{*}' + key)
            if seq is None:
                continue
            points = tuple((pt.get('idx'), point_value(key, pt.findtext('{*}v'))) for pt in seq.findall('.//{*}pt'))
            counts = tuple(n.get('val') for n in seq.findall('.//{*}ptCount'))
            fields.append((key, seq.findtext('.//{*}f'), seq.findtext('{*}v'), counts, points))
        result.append(tuple(fields))
    return tuple(result)


def snapshot(filename):
    inventory = inspect(filename)
    if inventory['errors']:
        raise ValueError('chart reference')
    pages = []
    with zipfile.ZipFile(filename) as z:
        part = 'ppt/presentation.xml'
        links = rels(z, part)
        for node in xml(z, part).find('{*}sldIdLst'):
            _, name = links[node.attrib[R]]
            slide = xml(z, name)
            targets = rels(z, name)
            charts, books, pictures, notes, review = [], [], [], [], set()
            if any(not f for _, f in targets.values()):
                review.add('external-link')
            for kind, target in targets.values():
                if kind == 'notesSlide' and target:
                    notes.extend(paragraphs(xml(z, target)))
            for pic in slide.findall('.//{*}pic'):
                image = pic.find('.//{*}blip')
                ref = image.get(EMBED) if image is not None else None
                kind, target = targets.get(ref, ('', None))
                if kind != 'image' or not target:
                    review.add('unresolved-image')
                    continue
                crop = pic.find('.//{*}srcRect')
                geometry = pic.find('./{*}spPr/{*}xfrm')
                box = () if geometry is None else tuple(
                    (n.tag.split('}')[-1], tuple(sorted(n.attrib.items()))) for n in geometry.iter())
                cut = tuple(int(crop.get(k, '0')) for k in 'ltrb') if crop is not None else (0,)*4
                pictures.append((file_digest(z, target), cut, box))
            for ref in slide.findall('.//{*}chart'):
                _, path = targets[ref.attrib[R]]
                chart = xml(z, path)
                data = series_cache(chart)
                if not data or any(not any(k in ('val', 'yVal') and pts
                        for k, _, _, _, pts in fields) for fields in data):
                    review.add('unsupported-chart')
                charts.append(data)
                link = chart.find('.//{*}externalData')
                kind, book = rels(z, path).get(link.get(R) if link is not None else None, ('',None))
                if kind == 'package' and book:
                    books.append(workbook_digest(z, book))
                else:
                    review.add('unresolved-workbook')
            tables = [tuple(tuple(value(tc) for tc in tr.findall('{*}tc'))
                            for tr in tbl.findall('{*}tr')) for tbl in slide.findall('.//{*}tbl')]
            body = tuple(t for sp in slide.findall('.//{*}sp') for t in paragraphs(sp))
            pages.append(dict(body=body, metrics=metrics(body),
                              tables=tables, table_metrics=[[[tokens(v) for v in row] for row in t]
                                                          for t in tables],
                              notes=notes, note_metrics=metrics(notes),
                              chart_series=charts, embedded_files=books, pictures=pictures,
                              hidden=slide.get('show', '1') in ('0','false','off'),
                              review=sorted(review)))
    return pages


def compare(before, after):
    changes = []
    for i, (a, b) in enumerate(zip_longest(before, after), 1):
        if a is None or b is None:
            changes.append(dict(page=i, changed=['added' if a is None else 'removed']))
            continue
        changed = [k for k in a if k != 'review' and a[k] != b[k]]
        flags = sorted(set(a['review']) | set(b['review']))
        if changed or flags:
            changes.append(dict(page=i, changed=changed, review=flags))
    def counts(deck):
        return {k: sum(len(s[k]) for s in deck) for k in
                ('tables','chart_series','embedded_files','pictures')}
    return dict(pages=[len(before),len(after)], before=counts(before), after=counts(after),
                differences=changes, needs_review=bool(changes))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('original')
    p.add_argument('revision')
    args = p.parse_args()
    try:
        result = compare(snapshot(args.original), snapshot(args.revision))
    except (OSError, KeyError, ET.ParseError, zipfile.BadZipFile, ValueError, RuntimeError) as exc:
        print('未完成核对，请检查两份可信 PPTX 及其内部引用。', type(exc).__name__, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result['needs_review'])


if __name__ == '__main__':
    sys.exit(main())
