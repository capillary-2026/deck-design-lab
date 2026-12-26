"""只读核对可信 PPTX、逐页计划和原生图表数据。Python 3.9+ 标准库。"""
from pathlib import Path
from zipfile import ZipFile
import re, sys, json, io, math, argparse
from inspect_deck import inspect, xml, rels, R
from review_rules import cache_values, check_gate, check_name

def squash(v):
    return re.sub(r'\s+', '', str(v)).casefold()

def check_plan(spec):
    errors=[]
    base=Path(__file__).resolve().parent.parent / 'references'
    layouts=set(re.findall(r'^\|([a-z]+)\|', (base/'layouts.md').read_text(encoding='utf-8'), re.M))
    modes=json.loads((base/'brand.tokens.json').read_text(encoding='utf-8'))['modes']
    def nonempty(v):
        return isinstance(v,str) and bool(v.strip())
    def finite(v):
        try: return type(v) in (float,int) and math.isfinite(v)
        except OverflowError: return False
    if not isinstance(spec,dict): return ['计划应为 JSON 对象']
    for k in ('audience','decision','cutoff','disclosure','mode'):
        if not nonempty(spec.get(k)): errors.append('缺少 '+k)
    if not nonempty(spec.get('mode')) or spec['mode'] not in modes: errors.append('场景无效')
    if not isinstance(spec.get('slides'),list) or not spec['slides']:
        return errors+['slides 应为非空数组']
    for i,s in enumerate(spec['slides'],1):
        if not isinstance(s,dict):
            errors.append(f'{i} 页面应为 JSON 对象')
            continue
        for k in ('title','layout','evidence','limit','source'):
            if not nonempty(s.get(k)): errors.append(f'{i} 缺少 {k}')
        if not nonempty(s.get('layout')) or s['layout'] not in layouts: errors.append(f'{i} 未收录的页型')
        checks=s.get('check')
        if not isinstance(checks,list) or not checks or not all(map(nonempty,checks)):
            errors.append(f'{i} check 应为非空文字数组')
        table=s.get('table',False)
        if not isinstance(table,bool):
            if (not isinstance(table,list) or not table or
                not all(isinstance(row,list) and row and all(isinstance(x,str) for x in row) for row in table)
                or len({len(row) for row in table})!=1):
                errors.append(f'{i} table 应为布尔值或等宽二维字符串数组')
        if 'chart' not in s: continue
        c=s['chart']
        if not isinstance(c,dict):
            errors.append(f'{i} chart 应为 JSON 对象')
            continue
        cats,series=c.get('categories'),c.get('series')
        if (not all(nonempty(c.get(k)) for k in ('unit','population','period','basis'))
            or not isinstance(cats,list) or not cats or not all(map(nonempty,cats))
            or not isinstance(series,list) or not series):
            errors.append(f'{i} 数据缺口')
            continue
        if any(not isinstance(row,list) or len(row)!=len(cats)
               or not all(map(finite,row)) for row in series):
            errors.append(f'{i} 数据点与分类不匹配')
            continue
        if 'series_names' in c:
            names=c['series_names']
            if (not isinstance(names,list) or len(names)!=len(series)
                    or not all(map(nonempty,names))
                    or len({t.strip() for t in names})!=len(names)):
                errors.append(f'{i} 请逐组给出不同的系列名')
        if 'rate_gate' in c:
            try:
                check_gate(c,s.get('title'))
            except ValueError as e:
                errors.append(f'{i} {e}')
    return errors

def worksheet(book,formula):
    sheet,region=formula.replace('$','').rsplit('!',1)
    sheet=sheet.strip("'").replace("''","'")
    main='xl/workbook.xml'
    sh=next(x for x in xml(book,main).findall('.//{*}sheet') if x.get('name')==sheet)
    tab=rels(book,main)[sh.get(R)][1]
    strings=[]
    if 'xl/sharedStrings.xml' in book.namelist():
        strings=[''.join(n.itertext()) for n in xml(book,'xl/sharedStrings.xml')]
    values={}
    for cell in xml(book,tab).findall('.//{*}c'):
        val=cell.findtext('{*}v')
        if cell.get('t')=='s': val=strings[int(val)]
        if cell.get('t')=='inlineStr': val=''.join(n.text or '' for n in cell.findall('.//{*}t'))
        values[cell.get('r')]=val
    if re.fullmatch(r'[A-Z]+[1-9][0-9]*',region):
        region=region+':'+region
    m=re.fullmatch(r'([A-Z]+)(\d+):([A-Z]+)(\d+)',region)
    if not m: raise ValueError('需人工核查图表公式 '+region)
    a,r,b,s=m.groups()
    if a==b: cells=[a+str(j) for j in range(int(r),int(s)+1)]
    elif r==s and len(a)==len(b)==1: cells=[chr(j)+r for j in range(ord(a),ord(b)+1)]
    else: raise ValueError('跨列或非常规数据区域需单独核查')
    if not any('source:' in squash(v) or '来源' in str(v) for v in values.values()):
        raise ValueError('嵌入数据没有来源说明')
    return [values[k] for k in cells]

def columns(z,part,obj,c):
    path=rels(z,part)[obj.get(R)][1]
    tree=xml(z,path)
    bookpart=rels(z,path)[tree.find('.//{*}externalData').get(R)][1]
    series=tree.findall('.//{*}ser')
    if len(series)!=len(c['series']): raise ValueError('系列数量不同')
    with ZipFile(io.BytesIO(z.read(bookpart))) as book:
        for j,ser in enumerate(series):
            if 'series_names' in c:
                check_name(ser,c['series_names'][j],lambda f: worksheet(book,f))
            for field,want in [('cat',c['categories']),('val',c['series'][j])]:
                seq=ser.find('{*}'+field)
                seen=cache_values(seq,len(want),field)
                formula=seq.findtext('.//{*}f')
                for actual in (seen,worksheet(book,formula)):
                    if field=='cat': ok=list(map(squash,actual))==list(map(squash,want))
                    else: ok=len(actual)==len(want) and all(math.isclose(float(a),float(b),abs_tol=1e-9) for a,b in zip(actual,want))
                    if not ok: raise ValueError('底稿、缓存或 Excel 不一致 '+field)

def check_output(spec,path):
    pages=spec['slides']
    out=inspect(path,[i for i,s in enumerate(pages,1) if s.get('chart')],[i for i,s in enumerate(pages,1) if s.get('table')])
    errors=out['errors']
    if len(out['slides'])!=len(pages): errors.append('页数不符')
    with ZipFile(path) as z:
        root='ppt/presentation.xml'
        order=xml(z,root).find('{*}sldIdLst')
        links=rels(z,root)
        for i,(s,node,info) in enumerate(zip(pages,order,out['slides']),1):
            part=links[node.get(R)][1]
            tree=xml(z,part)
            words=squash(' '.join(t.text or '' for t in tree.findall('.//{*}t')))
            if squash(s['title'])!=squash(info['title']): errors.append(f'{i} 标题发生变化')
            if '隐藏页' in info['review']: errors.append(f'{i} 检查隐藏内容')
            for v in s['check']:
                if squash(v) not in words: errors.append(f'{i} 页面缺少 {v}')
            if s.get('table') and isinstance(s['table'],list):
                grid=[[squash(''.join(t.text or '' for t in cell.findall('.//{*}t'))) for cell in row.findall('{*}tc')] for row in tree.findall('.//{*}tr')]
                if grid!=[list(map(squash,row)) for row in s['table']]: errors.append(f'{i} 表格单元格不符')
            if s.get('chart'):
                try:
                    charts=tree.findall('.//{*}chart')
                    if len(charts)!=1: raise ValueError('逐项核对模式要求每页一张图')
                    columns(z,part,charts[0],s['chart'])
                except Exception as e: errors.append(f'{i} 图表需复核 {e}')
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('spec',type=Path)
    p.add_argument('deck',type=Path,nargs='?')
    a=p.parse_args()
    spec=json.loads(a.spec.read_text(encoding='utf-8-sig'))
    result={'errors':check_plan(spec)}
    if not result['errors'] and a.deck:
        result=check_output(spec,a.deck)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    sys.exit(int(bool(result['errors'])))
