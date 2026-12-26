#!/usr/bin/env python3
"""Review effective text in a trusted slide PDF, including rendered charts and footers."""
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys
from xml.etree import ElementTree as ET

TOKENS = Path(__file__).resolve().parents[1] / 'references' / 'brand.tokens.json'


def family(name):
    """Normalize common PDF subset names and faces. Keep distinct named families."""
    name = re.sub(r'^[A-Z]{6}\+', '', name)
    name = re.sub(r'-(?:Regular|Light|Medium|Normal|Semibold|DemiBold|Bold|Italic|'
                  r'Oblique|BoldItalic|BoldOblique)(?:MT)?(?:-\d+)?$', '', name, flags=re.I)
    return {'ArialMT': 'Arial', 'TimesNewRomanPSMT': 'TimesNewRomanPS'}.get(name, name)


def analyze(root, settings, unified=False, *, warm=False):
    policy = settings['typography']
    profile = settings['profiles']['r2-warm' if warm else 'unified']
    faces, report, all_families = {}, [], set()
    for page in root.findall('page'):
        faces.update({font.get('id'): font.attrib for font in page.findall('fontspec')})
        used = {item.get('font') for item in page.findall('text') if ''.join(item.itertext()).strip()}
        fonts, colors, sizes, review = set(), set(), set(), []
        if not used:
            review.append('无可提取文字，请查扫描、转曲或空白页')
        for key in used:
            face = faces.get(key, {})
            if not all(face.get(k) for k in ('family', 'color', 'size')):
                review.append('存在无法判定的样式')
                continue
            fonts.add(family(face['family']))
            colors.add(face['color'].upper())
            sizes.add(float(face['size']) / 2)
        if len(fonts) > policy['familiesPerSlide']:
            review.append('同页多字体')
        if len(colors) > policy['textColorsPerSlide']:
            review.append('同页多文字色')
        if unified or warm:
            if colors - {profile['palette'][k] for k in ('text', 'onDark')}:
                review.append('文字色超出项目约定')
            if sizes - set(profile['pt'].values()):
                review.append('存在字号表外文字')
        report.append(dict(page=int(page.attrib['number']), families=sorted(fonts),
                           textColors=sorted(colors), approxPt=sorted(sizes), review=review))
        all_families.update(fonts)
    if not report:
        raise ValueError('未能读取任何页面')
    flags = ['全稿超过三种字体'] if len(all_families) > policy['maxFamiliesPerDeck'] else []
    return dict(families=sorted(all_families), pages=report, review=flags,
                needsReview=bool(flags or any(p['review'] for p in report)))


def inspect(path, unified=False, *, warm=False):
    path = Path(path).resolve(strict=True)
    if path.suffix.lower() != '.pdf':
        raise ValueError('请提供由演示文稿导出的 PDF')
    output = subprocess.run(['pdftohtml', '-xml', '-i', '-fontfullname', '-zoom',
                             '2', '-stdout', str(path)], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=120, check=True)
    return analyze(ET.fromstring(output.stdout), json.loads(TOKENS.read_text(encoding='utf-8')), unified, warm=warm)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf')
    style = parser.add_mutually_exclusive_group()
    style.add_argument('--r2-warm', action='store_true', help='对照暖米色版字号及文字色')
    style.add_argument('--unified', action='store_true', help='对照项目字号表及文字色')
    args = parser.parse_args()
    try:
        result = inspect(args.pdf, args.unified, warm=args.r2_warm)
    except (OSError, ValueError, KeyError, ET.ParseError, subprocess.SubprocessError) as exc:
        print('未完成排版检查。请检查输入、Poppler 和字体信息。', exc, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(int(result['needsReview']))
