#!/usr/bin/env python3
"""Render a trusted local file into a new directory for offline visual inspection."""
from pathlib import Path
import argparse, html, json, os, shutil, subprocess, tempfile
from inspect_deck import inspect

def binary(name, fallback=None):
    path = shutil.which(name) or (shutil.which(fallback) if fallback else None)
    if not path and name == 'soffice' and os.access('/Applications/LibreOffice.app/Contents/MacOS/soffice',os.X_OK):
        path = '/Applications/LibreOffice.app/Contents/MacOS/soffice'
    if not path:
        raise SystemExit('无法找到 '+name+'。请确认本机可执行文件和 PATH。')
    return path

def run(deck, out, width):
    deck=deck.resolve(strict=True)
    if deck.suffix.lower()!='.pptx': raise SystemExit('输入应为本地可信 PPTX。')
    result=inspect(deck)
    if result['errors']: raise SystemExit(result['errors'])
    if any('隐藏页' in s['review'] for s in result['slides']):
        raise SystemExit('含有隐藏页，请先核对披露范围并另存放映版。')
    office=binary('soffice','libreoffice')
    render=binary('pdftoppm')
    out=out.resolve()
    out.mkdir(exist_ok=False, parents=True)
    with tempfile.TemporaryDirectory(prefix='deck-review-') as profile:
        subprocess.run([office,'-env:UserInstallation='+Path(profile).resolve().as_uri(),
                        '--headless','--convert-to','pdf','--outdir',str(out),str(deck)],
                        check=True,timeout=360)
    pdf=out/(deck.stem+'.pdf')
    if not pdf.is_file():raise SystemExit('未生成预期 PDF。')
    subprocess.run([render,'-scale-to',str(width),'-png',str(pdf),str(out/'slide')],check=True,timeout=360)
    files=sorted(out.glob('slide-*.png'), key=lambda p:int(p.stem.split('-')[-1]))
    if len(files)!=len(result['slides']) or any(not f.stat().st_size for f in files):
        raise SystemExit('放映顺序与渲染图片数不符，请检查导出。')
    page=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
          '<title>'+html.escape(deck.stem)+'</title>',
          '<style>body{max-width:1640px;margin:4vw auto;background:#f3f6f6;padding:0 3vw;font:16px system-ui;color:#092f43}h1{font-size:23px}main{display:grid;gap:28px 20px;grid-template-columns:repeat(auto-fit,minmax(min(390px,100%),1fr))}a{color:inherit;text-decoration:none}img{width:100%;display:block;margin-bottom:9px}a:hover{text-decoration:underline}b{color:#00766f;margin-right:8px}</style>',
          '<h1>'+html.escape(deck.stem)+'</h1><p>按放映顺序检查整体节奏。点击幻灯片可查看原尺寸图片。缩略图无法判断数据或披露是否合规。</p><main>']
    for i,(f,s) in enumerate(zip(files,result['slides']),1):
        name=html.escape(f.name,quote=True)
        label=html.escape(s['title'] or '请核对页面标题')
        flags=html.escape('，'.join(s['review']))
        page.append(f'<a href="{name}"><img src="{name}" alt="第 {i} 页"><b>{i:02d}</b>{label}<small> {flags}</small></a>')
    (out/'index.html').write_text('\n'.join(page+['</main></html>']),encoding='utf-8')
    (out/'objects.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(len(files),'页待目视检查',out/'index.html')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('deck',type=Path)
    p.add_argument('new_directory',type=Path)
    p.add_argument('--width',type=int,default=1600,choices=range(640,4097),metavar='640..4096')
    a=p.parse_args()
    run(a.deck,a.new_directory,a.width)
