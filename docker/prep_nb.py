"""Prepare an upstream notebook for headless execution (writes a modified copy; the original
is untouched). Python 2/3.
  python prep_nb.py in.ipynb out.ipynb --rebuild-model 0|1 --trajopt 0|1 --sdp-iters N --summary out.json
- '%matplotlib qt' -> '%matplotlib inline' (headless)
- --rebuild-model 0: drop the symbolic-modelling cells (Geometry/Dynamics/save model) and use
  the model .pkl already in data/<model>/model/ (bundled or saved by an earlier notebook)
- --trajopt 0: drop the excitation-trajectory-optimisation section (pyOpt)
- --sdp-iters: SCS max iterations for SDPOpt.solve (upstream 20000)
- appends a cell that writes a JSON summary (per-joint errors, identified masses, SCS status)."""
from __future__ import print_function
import argparse, json, re

ap = argparse.ArgumentParser()
ap.add_argument('inp'); ap.add_argument('out')
ap.add_argument('--rebuild-model', type=int, default=1)
ap.add_argument('--trajopt', type=int, default=0)
ap.add_argument('--sdp-iters', type=int, default=20000)
ap.add_argument('--summary', default='/tmp/summary.json')
a = ap.parse_args()

nb = json.load(open(a.inp))
cells = nb['cells']
src = lambda c: ''.join(c['source'])
codes = [i for i, c in enumerate(cells) if c['cell_type'] == 'code']
i_save = [i for i in codes if 'save_data(model_folder, model_name, robot_model)' in src(cells[i])][0]
i_data = [i for i in codes if 'from identification import load_trajectory_data' in src(cells[i])][0]
MODEL_KEYS = ('Geometry(robot_def)', 'geom.', 'dyn.', 'Dynamics(robot_def', 'RobotModel(dyn)')

new = []
for i, c in enumerate(cells):
    if c['cell_type'] != 'code':
        new.append(c); continue
    s = src(c)
    if not a.rebuild_model and i <= i_save and any(k in s for k in MODEL_KEYS):
        print('drop (model) cell', i); continue
    if not a.trajopt and i_save < i < i_data:
        print('drop (trajopt) cell', i); continue
    s = re.sub(r'^%matplotlib qt.*$', '%matplotlib inline', s, flags=re.M)
    s = s.replace('.solve(20000)', '.solve(%d)' % a.sdp_iters)
    c['source'] = s
    c['outputs'] = []; c['execution_count'] = None
    new.append(c)

summary = r'''
import json as _json, numpy as _np
_S = {}
def _relerr(tf, tp, n):
    return (_np.linalg.norm(tf[:n] - tp[:n], axis=0) / _np.linalg.norm(tf[:n], axis=0)).tolist()
_n = int(1.0 / base_freq * trajectory_sampling_rate)
for _k, _tf, _tp in [('ols_test', 'tau_f_test', 'tau_p_test'),
                     ('wls_train', 'tau_f_train', 'tau_p_wls_train'),
                     ('wls_test', 'tau_f_test', 'tau_p_wls_test'),
                     ('sdp_train', 'tau_f_train', 'tau_p_sdp_train'),
                     ('sdp_test', 'tau_f_test', 'tau_p_sdp_test')]:
    if _tf in globals() and _tp in globals():
        _S[_k] = _relerr(globals()[_tf], globals()[_tp], _n)
        _S[_k + '_full_rms_Nm'] = _np.sqrt(_np.mean((globals()[_tf] - globals()[_tp])**2, axis=0)).tolist()
_x = _np.asarray(sdp_opt_std.x_result).ravel()
_S['bary_params'] = dict((str(_s), float(_v)) for _s, _v in zip(robot_model.bary_param, _x))
_S['link_mass'] = dict((str(_s), float(_v)) for _s, _v in zip(robot_model.bary_param, _x) if str(_s).startswith('m'))
_S['scs_status'] = str(sdp_opt_std._prob.status)
_S['scs_objective'] = float(sdp_opt_std._prob.value)
_S['model_name'] = model_name
_S['training_trajectory'] = training_trajectory_name
_S['base_num'] = int(robot_model.base_num)
_S['n_bary'] = len(robot_model.bary_param)
_json.dump(_S, open(%r, 'w'), indent=1)
print('summary written to %s')
''' % (a.summary, a.summary)
new.append({'cell_type': 'code', 'metadata': {}, 'outputs': [], 'execution_count': None, 'source': summary})
nb['cells'] = new
nb['metadata']['kernelspec'] = {'display_name': 'Python 2', 'language': 'python', 'name': 'python2'}
json.dump(nb, open(a.out, 'w'), indent=1)
print('prepared', a.out, 'cells:', len(new))
