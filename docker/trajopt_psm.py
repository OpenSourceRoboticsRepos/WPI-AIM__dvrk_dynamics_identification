"""Excitation-trajectory optimisation (section 3 of main_psm.ipynb, psm_simplified model,
Fourier order 6, base freq 0.18 Hz, pyOpt SLSQP), run as a plain script. Writes the result to
/tmp (does not touch data/). Run from the repository root:  python docker/trajopt_psm.py"""
from __future__ import print_function
import os, sys, time, numpy as np, matplotlib
sys.path.insert(0, os.getcwd())
matplotlib.use('Agg')
from utils import new_sym, load_data
from trajectory_optimization import TrajOptimizer

q0, q1, q2, q3, q4, q5, q6, q7, q8, q9, q10 = new_sym('q:11')
model_name = 'psm_simplified'
robot_model = load_data('data/' + model_name + '/model/', model_name)
base_freq, fourier_order = 0.18, 6
q_dvrk7 = 1.2177 * q7 - 1.2177 * q6
q_dvrk5 = 1.0186 * q5
q_mod6 = -0.8306 * q5 + 1.2178 * q6
q_mod7 = -0.8306 * q5 + 1.2178 * q7
joint_constraints = [(q1, -1.45, 1.45, -1.7, 1.7), (q2, -0.75, 0.8, -1.7, 1.7),
                     (q3, 0.07, 0.235, -0.35, 0.35), (q4, -1.5, 1.5, -2, 2),
                     (q_dvrk5, -1.4, 1.4, -2, 2), (q_dvrk7, 0.15, 3, -3, 3),
                     (q_mod7, -1.5, 1.5, -2, 2), (q_mod6, -1.5, 1.5, -2, 2)]
t0 = time.time()
opt = TrajOptimizer(robot_model, fourier_order, base_freq, joint_constraints=joint_constraints)
opt.optimize()
print('[trajopt] finished in %.1f s' % (time.time() - t0))
print('[trajopt] optimal condition number: %s' % (opt.f_result,))
np.save('/tmp/trajopt_x.npy', opt.x_result)
