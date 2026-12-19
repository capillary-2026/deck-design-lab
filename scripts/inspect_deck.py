#!/usr/bin/env python3
"""Read-only OOXML inventory for trusted PPTX outputs. No external resources."""
import argparse, collections, json, posixpath, re, sys, zipfile
from xml.etree import ElementTree as ET
from urllib.parse import unquote

R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
def xml(z, name):
    if z.getinfo(name).file_size > 32 * 1024**2:
        raise ValueError('XML 过大，请另行检查')
    buf = z.read(name)
    if b'<!DOCTYPE' in buf or b'<!ENTITY' in buf:
        raise ValueError('包含特殊 XML 声明')
    return ET.fromstring(buf)

def rels(z, part):
    folder, name = posixpath.split(part)
    path = posixpath.join(folder, '_rels', name + '.rels')
    if path not in z.namelist():
        return {}
    return {x.get('Id'): (x.get('Type','').split('/')[-1],
            None if x.get('TargetMode') == 'External' else
            posixpath.normpath(posixpath.join('/',folder,unquote(x.attrib['Target']))).lstrip('/'))
            for x in xml(z,path)}

def value(obj):
    return ''.join(t.text or '' for t in obj.iterfind('.//{*}t')).strip()

def inspect(filename, charts=(), tables=()):
    issues, pages, review = [], [], []
    with zipfile.ZipFile(filename) as z:
        names=set(z.namelist())
        if len(names)!=len(z.infolist()) or len(names)>30000 or sum(f.file_size for f in z.infolist())>1024**3:
            raise ValueError('包大小或重复路径异常')
        part='ppt/presentation.xml'
        links=rels(z,part)
        order=xml(z,part).find('{*}sldIdLst')
        if order is None or not len(order):
            raise ValueError('没有可读的放映顺序')
        for i,node in enumerate(order,1):
            kind, path=links[node.attrib[R]]
            if kind!='slide' or not path:
                raise ValueError('放映顺序引用错误')
            slide=xml(z,path)
            targets=rels(z,path)
            flags=[]
            heading=''
            for shape in slide.findall('.//{*}sp'):
                ph=shape.find('./{*}nvSpPr/{*}nvPr/{*}ph')
                nv=shape.find('./{*}nvSpPr/{*}cNvPr')
                if ((ph is not None and ph.get('type') in ('title','ctrTitle')) or
                    (nv is not None and re.fullmatch(r'(Title|标题|主标题)(?:\s*\d+)?',nv.get('name',''),re.I))):
                    heading=' '.join(value(p) for p in shape.iterfind('.//{*}p')).strip() or value(shape)
                    if heading: break
            if not heading: flags.append('未识别标题对象，请核对')
            if slide.get('show','1') in ('0','false','off'): flags.append('隐藏页')
            if any(p is None for _,p in targets.values()): flags.append('外部链接')
            pics=slide.findall('.//{*}pic')
            nt=len(slide.findall('.//{*}tbl'))
            cc=slide.findall('.//{*}chart')
            embedded=0
            for obj in cc:
                rel, cp=targets.get(obj.get(R),('',None))
                if rel!='chart' or cp not in names:
                    issues.append(f'第{i}页图表引用无效')
                    continue
                link=xml(z,cp).find('.//{*}externalData')
                kind, target=rels(z,cp).get(link.get(R) if link is not None else None,('',None))
                if kind=='package' and target in names and target.lower().endswith(('.xlsx','.xlsm','.xlsb')) and z.getinfo(target).file_size:
                    embedded+=1
                else: flags.append('图表未识别到内嵌 Excel 数据，请核对数据源')
            if i in charts and (not cc or embedded!=len(cc)): issues.append(f'第{i}页缺少指定的原生图表或内嵌数据')
            if i in tables and not nt: issues.append(f'第{i}页缺少指定的原生表格')
            words=value(slide)
            if pics and not words and not nt and not cc: flags.append('仅图片或图形，确认是否需要可编辑内容')
            if re.search(r'(?i)\b(TBD|TBC|lorem ipsum|click to edit)\b|单击此处|待填写',words): flags.append('疑似占位词')
            if cc or nt:
                if not re.search(r'(?i)来源|资料|数据源|source|doi\.|PMID|https?://|参考文献',words): flags.append('未识别页内来源，请核对')
            pages.append(dict(page=i,title=heading,images=len(pics),tables=nt,charts=len(cc),embedded=embedded,review=flags))
        for n in sorted(set(charts)|set(tables)):
            if n>len(pages): issues.append(f'指定的第{n}页不存在')
        for h,k in collections.Counter(p['title'] for p in pages if p['title']).items():
            if k>1: review.append(f'{k} 页同标题，检查是否为有意延续：{h}')
        if any('comments/' in p.lower() for p in names): review.append('包内含批注部件')
    return dict(slides=pages,review=review,errors=issues)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pptx')
    for opt in ['chart','table']: p.add_argument('--'+opt,type=int,action='append',default=[])
    p.add_argument('--json',action='store_true')
    a=p.parse_args()
    if any(i<=0 for i in a.chart+a.table): p.error('页码从 1 开始')
    try: r=inspect(a.pptx,a.chart,a.table)
    except (ET.ParseError,KeyError,ValueError,OSError,RuntimeError,zipfile.BadZipFile) as error:
        r={'slides':[],'review':[],'errors':[str(error)]}
    if a.json: print(json.dumps(r,ensure_ascii=False,indent=2))
    else:
        for t in r['slides']:
            print('{page:02}  {title}  | 图片 {images}  表 {tables}  图表 {charts}  内嵌数据 {embedded}'.format(**t))
            for f in t['review']: print('    复核  '+f)
        for k in ('review','errors'):
            for item in r[k]: print(k+'  '+item)
    return int(bool(r['errors']))
if __name__=='__main__': sys.exit(main())
