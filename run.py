"""Audit an ordered set of aligned units against the independent source inventory."""
import json, re, sys
from collections import Counter
from pathlib import Path

def audit(data):
    source = data['source']
    rows = data['rows']
    keys = [r['id'] for r in rows]
    flags = []
    if not keys or list(source) != keys or len(set(keys)) != len(keys):
        flags.append(['coverage/order', list(source), keys])
    changes, clean = [], []
    for row in rows:
        k, new = row['id'], row['text']
        old = source.get(k, '')
        if clean:
            clean.append(row.get('separator', '\n\n'))
        clean.append(new)
        locks = r'\\(?:cite\w*|ref|eqref|label)\{[^{}]*\}|\$[^$\n]+\$|(?<![A-Za-z])(?:[μµmunpkM]?g|[μµmkn]?mol|[μµmkn]?L|[μµcmkn]?m|[μµmunp]?M|Pa|Hz|℃|°C|K|h|min|s)(?:[·/][a-zA-Zμµ]+)?(?![a-zA-Z])'
        if re.findall(r'[<>≤≥=±%‰]',old) != re.findall(r'[<>≤≥=±%‰]',new):
            flags.append([k,'comparison or percentage'])
        if Counter(re.findall(locks,old)) != Counter(re.findall(locks,new)):
            flags.append([k,'units, formula or TeX key'])
        if not old.strip() or not new.strip():
            flags.append([k, 'empty'])
        def tokens(t):
            return Counter(re.findall(r'\[[0-9, –\-]+\]|[<>≤≥±+−-]?\d+(?:[.,]\d+)*(?:[eE][+−-]?\d+)?%?|[α-ωΑ-Ωμ°‰]', t))
        a, b = tokens(old), tokens(new)
        if a != b:
            flags.append([k, 'removed/added', dict(a-b), dict(b-a)])
        elif re.findall(r'\d+(?:[.,]\d+)*',old) != re.findall(r'\d+(?:[.,]\d+)*',new):
            flags.append([k, 'check order and referents'])
        for literal in row.get('protect', []):
            if not old.count(literal) or old.count(literal) != new.count(literal):
                flags.append([k, 'literal', literal])
        for term, target in data.get('terms', {}).items():
            if re.search(r'(?<![a-zA-Z])'+re.escape(term)+r'(?![a-zA-Z])', old) and not re.search(
                    r'(?<![a-zA-Z])'+re.escape(target)+r'(?![a-zA-Z])' if target.isascii() else re.escape(target),new):
                flags.append([k, 'term', term, target])
        if re.search('[\u4e00-\u9fff]',new) and not re.search('[\u4e00-\u9fff]',old):
            for en,zh in [(r'\b(may|might|could|possibly|potentially)\b','可能|或许|也许|有望|可'),
                          (r'\b(no|not|never|neither|without|cannot)\b','不|未|无|没|非|无法'),
                          (r'\b(only|solely)\b','仅|只|唯一')]:
                if re.search(en,old,re.I) and not re.search(zh,new):
                    flags.append([k,'check qualifier',en])
        if old != new:
            changes.append(dict(id=k, before=old, after=new, kind=row.get('kind'), reason=row.get('why')))
            if not row.get('why') or not row.get('kind'):
                flags.append([k, 'missing rationale'])
        elif re.search('[a-zA-Z]{3}', old) and not row.get('verbatim'):
            flags.append([k, 'untranslated'])
    return dict(flags=flags, changes=changes, text=''.join(clean))

if __name__ == '__main__':
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))), ensure_ascii=False, indent=2))
