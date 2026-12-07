"""Extract key results (per-joint relative torque errors, identified link masses) from a
notebook's stored outputs. Works on the authors' original notebooks and on our executed ones.
Usage: python nb_results.py notebook.ipynb  -> prints JSON. Python 2/3 compatible."""
from __future__ import print_function
import json, re, sys

# source prefix of the cell -> result key
ERR_CELLS = [
    ('tau_p_test[', 'ols_test'),
    ('tau_p_wls_train[', 'wls_train'),
    ('tau_p_wls_test[', 'wls_test'),
    ('tau_p_sdp_train[', 'sdp_train'),
    ('tau_p_sdp_test[', 'sdp_test'),
    ('tau_p_wls_with_cable_train[', 'wls_train'),
    ('tau_p_wls_with_cable_test[', 'wls_test'),
    ('tau_p_sdp_with_cable_train[', 'sdp_train'),
]


def _text(o):
    if 'text' in o:
        return ''.join(o['text'])
    d = o.get('data', {})
    return ''.join(d.get('text/plain', ''))


def parse_array(txt):
    m = re.search(r'array\(\[(.*?)\]\)', txt, re.S)
    if not m:
        return None
    return [float(x) for x in re.split(r'[,\s]+', m.group(1).strip()) if x]


def parse_latex_table(tex):
    tex = tex.strip().strip('$')
    body = re.search(r'\\begin\{array\}\{c+\}(.*)\\end\{array\}', tex, re.S).group(1)
    rows = [r.split('&') for r in body.split('\\\\')]
    hdr = [h.strip() for h in rows[0]]
    out = []
    for r in rows[1:]:
        vals = []
        for v in r:
            v = v.strip()
            m = re.match(r'(-?[\d.]+)\s*\\cdot\s*10\^\{(-?\d+)\}', v)
            vals.append(float(m.group(1)) * 10 ** int(m.group(2)) if m else float(v))
        out.append(vals)
    return hdr, out


def extract(path):
    nb = json.load(open(path))
    res = {}
    for c in nb['cells']:
        if c['cell_type'] != 'code':
            continue
        src = ''.join(c['source']).strip()
        if src.startswith('np.linalg.norm('):
            for key_s, key in ERR_CELLS:
                if key_s in src.split('/')[0]:
                    for o in c.get('outputs', []):
                        a = parse_array(_text(o))
                        if a:
                            res[key] = a
        if 'bary_param_table = params_array2table' in src:
            for o in c.get('outputs', []):
                tex = o.get('data', {}).get('text/latex')
                if tex:
                    hdr, rows = parse_latex_table(''.join(tex))
                    im = [h.strip() for h in hdr].index('m')
                    res['link_mass'] = [r[im] for r in rows]
        for o in c.get('outputs', []):
            t = _text(o)
            m = re.search(r'Status: (.*)', t)
            if m and 'SCS' in t:
                res['scs_status'] = m.group(1).strip()
            m = re.search(r'Solve time: ([\d.e+-]+)s', t)
            if m:
                res['scs_solve_time_s'] = float(m.group(1))
    return res


if __name__ == '__main__':
    print(json.dumps(extract(sys.argv[1]), indent=1))
