---
venue: RAL
year: 2019
repo: WPI-AIM__dvrk_dynamics_identification
url: https://github.com/WPI-AIM/dvrk_dynamics_identification
commit: 7697d3a
paper: A Convex Optimization-Based Dynamic Model Identification Package for the da Vinci Research Kit
languages: Python 2.7 (Jupyter notebooks), some MATLAB helper scripts
ros: none (run_robot*.py need dVRK ROS stack, not used)
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, docker/run_demo.sh, docker/prep_nb.py, docker/nb_results.py, docker/compare.py, docker/trajopt_psm.py
base_image: python:2.7.18-buster
gpu_required: "no"
data: bundled (real dVRK PSM/MTM measured trajectories, models, optimal trajectories in data/)
demo: executes the upstream notebooks headless (symbolic PSM model, OLS/WLS/convex SDP identification with cvxpy+SCS on measured trajectory one, validation on two) and compares per-joint torque errors and identified masses with the authors' stored notebook outputs
run_command: docker build --progress=plain -t osrr/wpi-aim__dvrk_dynamics_identification:demo . && docker run --rm --cpus=3 --name osrr_dvrkdyn -v $PWD/out:/out osrr/wpi-aim__dvrk_dynamics_identification:demo
result: partial
result_detail: "6 notebooks run headless (PSM, PSM 105 g/205 g payload, PSM Fontanelli, MTM, MTM Fontanelli), RESULT: PASS; PSM SDP test errors 0.093/0.178/0.191/0.134/0.239/0.213/0.264 identical to authors' stored outputs (max diff <1e-4), MTM and both Fontanelli variants identical, payload/Fontanelli train errors within 0.003; pyOpt trajectory optimisation runs (50 SLSQP iters); paper tables not checked (paper text not accessible)"
fixes: Python 2.7 stack pinned (numpy 1.16.6, scipy 1.2.3, sympy 1.3, cvxpy 1.0.25, scs 1.2.7, cloudpickle 0.8.1, Jupyter py2); buster apt -> archive.debian.org; nest_asyncio pin removed (py3 only); pyOpt from madebr/pyOpt pinned to 57e5c14 (master is py3-only) + README pySLSQP patch; notebooks copied and patched (inline backend, model/trajopt cells optional, summary cell) instead of editing upstream files
image_size: 1.55 GB
build_minutes: 4
work_minutes: 125
date: "2026-12-07"
---

## Summary

The package (Python 2.7 + Jupyter) builds a symbolic dynamic model of the dVRK PSM/MTM (modified DH plus parallelograms, springs, tendon coupling), then identifies parameters with OLS, WLS and a convex SDP that enforces physical consistency (cvxpy + SCS). It validates the result on a second measured trajectory. All the real-robot data is bundled. I containerised it with a 2019-era Python 2.7 stack and ran the notebooks headless with `jupyter nbconvert --execute` on modified copies. The runs reproduce the per-joint torque prediction errors stored in the authors' notebooks almost exactly. For PSM, the stored values were matched to 4-5 significant digits, including re-deriving the symbolic model, which took 10.6 min. MTM uses the bundled model and was also matched. The excitation trajectory optimisation (pyOpt SLSQP) also runs. The result is `partial` for two reasons. The paper's own tables and figures could not be checked, because the paper text was not reachable (paywalled IEEE, no arXiv copy found). And the payload "estimation" is only visible as changes in the identified link masses, with no explicit estimate to compare.

## Repository

- `robot_def.py`, `kinematics/`, `dynamics/`: symbolic modelling (SymPy). Regressor, base parameters via QR, models cloudpickled to `data/<model>/model/*.pkl`.
- `trajectory_optimization/`: Fourier-series excitation trajectories, pyOpt SLSQP that minimises the condition number.
- `identification/`: filtering/differentiation, regressor generation, `sdp_opt.py` (cvxpy, `D4 >> 0` LMI per link plus bounds, solved with SCS, 20000 iterations).
- `main_psm.ipynb`, `main_psm_105gram_parall.ipynb`, `main_psm_205gram_parall.ipynb`, `main_psm_fontanelli.ipynb`, `main_mtm.ipynb`, `main_mtm_fontanelli_mdh.ipynb`: the pipelines, with the authors' outputs stored.
- `run_robot*.py`: data collection on the dVRK (ROS + hardware). Not reproducible.

## Steps

1. Read the README and the notebooks. The README says Python 2.7 and lists PyOpt. The code actually uses **cvxpy + SCS** for the SDP; CvxOpt is only a commented-out alternative. The notebooks have Python 2 kernelspecs and stored outputs: SCS v1.2.6, wall times (PSM geometry 12 min, MTM geometry 53 min) and the per-joint error arrays.
2. Dockerfile on `python:2.7.18-buster`, with apt pointed to archive.debian.org. First build failed with `No matching distribution found for nest_asyncio<1.5` (py3 only). Removed the pin.
3. pyOpt: `madebr/pyOpt` master failed with `SyntaxError` under py2 (`get_requires_for_build_wheel`). Pinned commit `57e5c14` (Jan 2018) and installed it with `python setup.py install` (numpy.distutils + gfortran). Applied the README's pySLSQP fix with sed; only the `lw` line still needed it in this version. `pyOpt OK`; the IPOPT warning is harmless.
4. All bundled model pickles (psm, mtm, psm_fontanelli, mtm_fontanelli, psm_simplified) load with sympy 1.3 + cloudpickle 0.8.1.
5. `docker/prep_nb.py` makes modified copies of the notebooks. It switches `%matplotlib qt` to inline, can drop the modelling cells (REBUILD_MODEL) and the trajectory-optimisation section (TRAJOPT), and appends a summary cell that writes JSON. `docker/run_demo.sh` runs them with nbconvert on a copy of the repo. `docker/compare.py` + `docker/nb_results.py` parse the authors' stored outputs (error arrays, LaTeX parameter tables) and compare them with ours (tolerance 0.05 on per-joint relative error).
6. Full run of all 6 notebooks with `--cpus=3` (host load average 9-13). main_psm with symbolic re-derivation: 1349 s (Geometry 10 min 36 s, Dynamics 19.8 s, SCS 659 s). 105 g: 738 s. 205 g: 742 s. PSM Fontanelli: 334 s. MTM: 1945 s. MTM Fontanelli: see Result.
7. Separately ran `docker/trajopt_psm.py`, the excitation optimisation of `main_psm.ipynb` section 3 (psm_simplified model, order 6, 0.18 Hz, 8 joint constraints). SLSQP ran 50 iterations (MAXITER) in 344 s. Final condition number 461.7, from a random initial point. The authors' stored log shows similar magnitudes (146 down to 63 in the first evaluations), but their final value is random-start dependent and not comparable.

## Result

Per-joint relative torque error ||tau_meas - tau_pred|| / ||tau_meas|| over one period (joints 1-7):

| run | ours | authors (stored notebook output) |
|---|---|---|
| PSM SDP, test traj `two` | 0.0929 0.1783 0.1907 0.1345 0.2394 0.2125 0.2642 | 0.0929 0.1783 0.1907 0.1345 0.2394 0.2125 0.2642 |
| PSM OLS, test | 0.1027 0.1839 0.1983 0.1344 0.2402 0.2119 0.2638 | identical |
| PSM WLS, test | 0.1028 0.1828 0.1976 0.1344 0.2399 0.2111 0.2662 | identical |
| PSM 105 g SDP, train | 0.0636 0.1596 0.1481 0.1467 0.2740 0.3113 0.3239 | 0.0629 0.1602 0.1481 0.1467 0.2748 0.3117 0.3224 |
| PSM 205 g SDP, train | 0.0595 0.1512 0.1612 0.1408 0.2884 0.3097 0.3087 | 0.0594 0.1513 0.1612 0.1408 0.2894 0.3102 0.3064 |
| PSM Fontanelli SDP, test | 0.1059 0.1876 0.1890 0.8867 0.8779 0.7221 0.3648 | 0.106 0.1876 0.189 0.8867 0.8779 0.7221 0.3648 |
| MTM SDP, test | 0.0769 0.1485 0.1695 0.2232 0.2800 0.2342 0.3395 | identical |
| MTM Fontanelli SDP, test | 0.115 0.186 0.400 0.362 0.693 0.311 0.370 | identical |

SCS status `optimal_inaccurate` (hit max_iters = 20000) in every run, the same as the authors' `Solved/Inaccurate`. PSM full-test-trajectory RMS error (SDP): 0.066, 0.117 Nm; 0.189 N; 0.0008, 0.0066, 0.0054, 0.0058 Nm.

Identified link masses (kg). PSM: m1 6.081, m2 10.000, m4 2.957, m5 0.479, m6 0.100, m7 0.500, m8 0.363, m9 0.350. These are identical to the authors' table. MTM: 7.921, 10.984, 0.812, 10.0, 0.996, 0.208, 0.066, 0.05, 0.02, also identical. MTM Fontanelli: 7.880, 11.011, 0.711, 8.438, 2.000, 0.089, 0.237, 0.05, 0.02, which matches the authors to within 0.001.

Payload runs (trained on trajectories with 105 g / 205 g attached): the m5 link mass rises from 0.479 to 0.880 (105 g) and 1.07 (205 g); the authors' values are 0.844 and 0.963. m1 and m4 also shift (m1 6.08 to 6.72 / 6.75; m4 2.96 to 2.47 / 2.32), but other masses sit on their bounds (m2 = 10, m6 = 0.1, m7 = 0.5). So the payload does not show up as a clean mass difference. Our masses differ from the authors' by up to about 1.4 kg on m1 (205 g: 6.75 vs 5.35), because SCS stops inexactly and the parameters are not unique. The torque errors still agree.

The Fontanelli-model comparison is reproduced: joints 4-6 have much higher errors (0.72-0.89) than the authors' model (0.13-0.24), and joint 1 is slightly worse (0.106 vs 0.093).

The MTM Fontanelli comparison is also reproduced: joints 3 and 5 have higher errors (0.400 and 0.693) than the authors' MTM model (0.170 and 0.280).

End of the full run (MTM Fontanelli took 2143 s; host load average 5-13 during the run):
```
[compare] sdp_test max |ours - authors| = 0.0000 -> OK (tol 0.05)
[compare] payload main_psm_105gram_parall (105 g): mass change per link vs no-load: m1 +0.635, m4 -0.491, m5 +0.401; total +0.550 kg
[compare] payload main_psm_205gram_parall (205 g): mass change per link vs no-load: m1 +0.669, m4 -0.637, m5 +0.591; total +0.621 kg
[demo] RESULT: PASS
```

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/WPI-AIM__dvrk_dynamics_identification.git
cd WPI-AIM__dvrk_dynamics_identification
docker build --progress=plain -t osrr/wpi-aim__dvrk_dynamics_identification:demo .
# default: main_psm only (symbolic modelling + identification, ~25 min on 3 cores)
docker run --rm --cpus=3 --name osrr_dvrkdyn -v $PWD/out:/out osrr/wpi-aim__dvrk_dynamics_identification:demo
# all variants (~2 h)
docker run --rm --cpus=3 --name osrr_dvrkdyn -v $PWD/out:/out \
  -e NOTEBOOKS="main_psm main_psm_105gram_parall main_psm_205gram_parall main_psm_fontanelli main_mtm main_mtm_fontanelli_mdh" \
  osrr/wpi-aim__dvrk_dynamics_identification:demo
# excitation-trajectory optimisation (pyOpt SLSQP, ~6 min)
docker run --rm --cpus=3 --name osrr_dvrkdyn_traj osrr/wpi-aim__dvrk_dynamics_identification:demo python docker/trajopt_psm.py
```
Outputs: `out/<notebook>_executed.ipynb` (with all plots), `out/<notebook>_summary.json`, `out/dynamic_params/params.json`.

## Limitations / notes

- I could not compare against the paper's tables and figures (no accessible full text). The reference values are the outputs the authors stored in their notebooks, which are the source of the paper's results.
- The SCS SDP solves take 5-12 min each and stop at max_iters (inaccurate), as in the original. The solution's parameters are not unique, so masses can drift while torque predictions agree.
- In the payload notebooks the authors' stored test-set outputs are stale (identical to main_psm's). Our test errors on the no-payload trajectory `two` are higher (PSM 205 g: 0.22-0.40), as expected for a model trained with the payload.
- MTM symbolic modelling (about 53 min plus 28 min upstream) was not re-run. The bundled `mtm.pkl` and `mtm_fontanelli.pkl` were used. PSM modelling was re-derived and reproduces the bundled model (49 base parameters).
- Real-robot data collection (`run_robot*.py`, dVRK + ROS) is not reproducible. The MATLAB scripts in `data/mtm/joint_test` (cable-torque plots) were not run.
- Timings were measured with host load average 9-13 (busy shared host), CPU only, `--cpus=3`.
