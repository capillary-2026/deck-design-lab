"""Pure checks for complete category charts and optional count-based review gates."""
from fractions import Fraction
import math


def cache_values(seq, size, field):
    """Read an ordinary single-level cache in index order, never by XML position."""
    caches = [item for item in seq.iter()
              if item.tag.rsplit('}', 1)[-1] in ('strCache', 'numCache')]
    if len(caches) != 1:
        raise ValueError(f'{field} 需要单层分类或数值缓存，请人工核对')
    cache = caches[0]
    counts = cache.findall('{*}ptCount')
    if len(counts) != 1 or int(counts[0].get('val', '-1')) != size:
        raise ValueError(f'{field} 缓存声明的点数与计划不符')
    points = cache.findall('{*}pt')
    ordered = sorted((int(pt.get('idx', '-1')), i) for i, pt in enumerate(points))
    if [idx for idx, _ in ordered] != list(range(size)):
        raise ValueError(f'{field} 缓存索引缺失、重复或越界')
    values = [points[i].findtext('{*}v') for _, i in ordered]
    if any(v is None or not v.strip() for v in values):
        raise ValueError(f'{field} 含空数据点，请人工核对')
    return values


def ratio(pair):
    if (not isinstance(pair, list) or len(pair) != 2
            or any(type(v) is not int for v in pair)
            or not 0 <= pair[0] <= pair[1] or pair[1] == 0):
        raise ValueError('请使用有效的整数 [分子, 分母]，分母须大于零')
    return Fraction(*pair)


def check_gate(chart, title):
    """Optional all-groups-at-one-time rule. Never infer approval or causality."""
    gate = chart['rate_gate']
    if not isinstance(gate, dict):
        raise ValueError('rate_gate 应为对象')
    cats, series = chart['categories'], chart['series']
    if not isinstance(cats, list) or cats.count(gate.get('category')) != 1:
        raise ValueError('评审时点须唯一匹配一个分类')
    column = cats.index(gate['category'])
    counts = gate.get('counts')
    if not isinstance(counts, list) or len(counts) != len(series) or not counts:
        raise ValueError('评审计数须逐组对应全部系列')
    cutoff = ratio(gate.get('minimum'))
    rates = [ratio(pair) for pair in counts]
    for i, (row, rate) in enumerate(zip(series, rates), 1):
        if not math.isclose(row[column], float(rate), rel_tol=0, abs_tol=1e-12):
            raise ValueError(f'系列 {i} 的比例与原始分子、分母不符，请按未舍入值作图')
    yes, no = gate.get('title_met'), gate.get('title_missed')
    if not all(isinstance(t, str) and t.strip() for t in (yes, no)) or yes.strip() == no.strip():
        raise ValueError('请分别指定达到和未达到评审条件时的不同标题')
    wanted = yes if all(rate >= cutoff for rate in rates) else no
    if title != wanted:
        raise ValueError(f'逐组按原始分数复算后，标题应为「{wanted}」')


def check_name(series, expected, read_cells):
    """Direct XML label, or a single cached label linked to a workbook cell."""
    tx = series.find('{*}tx')
    if tx is None:
        raise ValueError('图表缺少系列名')
    literal, ref = tx.find('{*}v'), tx.find('{*}strRef')
    if literal is not None and ref is None:
        values = [literal.text]
    elif ref is not None and literal is None:
        formula = ref.findtext('{*}f')
        if not formula:
            raise ValueError('图表系列名缺少单元格引用')
        linked = read_cells(formula)
        if len(linked) != 1:
            raise ValueError('图表系列名须对应单个单元格')
        values = cache_values(ref, 1, '系列名') + linked
    else:
        raise ValueError('图表系列名格式需人工核对')
    if any((v or '').strip() != expected.strip() for v in values):
        raise ValueError(f'图表系列名称与计划不符，应为「{expected}」')
