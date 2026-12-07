"""Compare executed-notebook results with the outputs stored in the authors' notebooks."""
from __future__ import print_function
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nb_results import extract

ap = argparse.ArgumentParser()
ap.add_argument('--orig-dir'); ap.add_argument('--out-dir'); ap.add_argument('notebooks', nargs='+')
a = ap.parse_args()
TOL = 0.05   # absolute tolerance on per-joint relative torque error (SDP, test trajectory)
ok = True
fmt = lambda v: ' '.join('%6.3f' % x for x in v)
masses = {}
for nb in a.notebooks:
    sfile = os.path.join(a.out_dir, nb + '_summary.json')
    if not os.path.exists(sfile):
        print('[compare] %s: no summary (notebook failed)' % nb); ok = False; continue
    new = json.load(open(sfile))
    orig = extract(os.path.join(a.orig_dir, nb + '.ipynb'))
    print('\n[compare] ===== %s (model %s, training trajectory %s, %d base / %d barycentric params)'
          % (nb, new['model_name'], new['training_trajectory'], new['base_num'], new['n_bary']))
    print('[compare] SCS status: %s (authors: %s), objective %.3f' % (new['scs_status'], orig.get('scs_status'), new['scs_objective']))
    print('[compare] per-joint relative torque error ||tau_meas - tau_pred|| / ||tau_meas|| over one period:')
    for k in ['ols_test', 'wls_train', 'wls_test', 'sdp_train', 'sdp_test']:
        if k in new:
            print('  %-10s ours    %s   (mean %.3f)' % (k, fmt(new[k]), sum(new[k]) / len(new[k])))
        if k in orig:
            print('  %-10s authors %s   (mean %.3f)' % (k, fmt(orig[k]), sum(orig[k]) / len(orig[k])))
    if 'sdp_test_full_rms_Nm' in new:
        print('  sdp_test RMS error over full test trajectory [Nm or N]: %s' % fmt(new['sdp_test_full_rms_Nm']))
    key = 'sdp_train' if 'gram' in nb else 'sdp_test'   # payload notebooks: authors' test output is stale
    if key in new and key in orig:
        d = max(abs(x - y) for x, y in zip(new[key], orig[key]))
        good = d <= TOL
        print('[compare] %s max |ours - authors| = %.4f -> %s (tol %.2f)' % (key, d, 'OK' if good else 'MISMATCH', TOL))
        ok &= good
    if new['scs_status'] not in ('optimal', 'optimal_inaccurate'):
        ok = False
    masses[nb] = (new['link_mass'], orig.get('link_mass'))
    print('[compare] identified link masses (kg): ' + ', '.join('%s=%.3f' % (k, v) for k, v in sorted(masses[nb][0].items(), key=lambda kv: int(kv[0][1:]))))
    if orig.get('link_mass'):
        print('[compare] authors\' link masses (table rows): ' + ', '.join('%.3f' % m for m in orig['link_mass'] if m))

if 'main_psm' in masses:
    base = masses['main_psm'][0]
    for nb, g in [('main_psm_105gram_parall', 0.105), ('main_psm_205gram_parall', 0.205)]:
        if nb in masses:
            m = masses[nb][0]
            tot = sum(m.values()) - sum(base.values())
            print('\n[compare] payload %s (%.0f g): mass change per link vs no-load: %s; total %+.3f kg'
                  % (nb, g * 1000, ', '.join('%s %+.3f' % (k, m[k] - base[k]) for k in sorted(m, key=lambda s: int(s[1:])) if abs(m[k] - base[k]) > 0.005), tot))
sys.exit(0 if ok else 1)
