# CLAUDE.md

## What this is
`dvrk_dynamics_identification` (WPI AIM Lab) - Python 2.7 package + Jupyter notebooks for dynamic
model identification of the da Vinci Research Kit (PSM and MTM), from the RA-L 2019 paper
"A Convex Optimization-Based Dynamic Model Identification Package for the da Vinci Research Kit"
(Wang, Gondokaryono, Munawar, Fischer). It handles closed-chain parallelograms, springs, tendon
coupling, cable torques and counterweights, and identifies physically consistent parameters via
an SDP (LMI) problem.

## Pipeline (one notebook per robot/variant, `main_*.ipynb`)
1. Robot definition (`robot_def.py`, modified DH tuples incl. parallelogram/coupling links, friction,
   motor inertia, springs) -> `kinematics/geometry.py` (symbolic forward kinematics, slow: ~12 min PSM,
   ~50 min MTM) -> `dynamics/dynamics.py` (Lagrangian, regressor, base parameters via QR) ->
   `data/robot_model_data.py::RobotModel` cloudpickled to `data/<model>/model/<model>.pkl`.
2. Excitation trajectory optimisation (`trajectory_optimization/`, Fourier series, pyOpt SLSQP,
   minimises regressor condition number) -> `data/<model>/optimal_trajectory/*.pkl`.
3. Data collection on the real robot (`run_robot*.py`, needs dVRK + ROS; not reproducible).
   Measured data are bundled: `data/<model>/measured_trajectory/{one,two,...}_results.csv`
   (q, dq, tau for 7 joints, 200 Hz).
4. Identification (`identification/`): differentiation + zero-phase filtering, OLS, WLS, and
   convex SDP (`sdp_opt.py`, cvxpy + SCS, physical consistency `D4 >> 0`, bounds on mass/COM/friction),
   validation on test trajectory `two`, parameters written to `data/<model>/dynamic_params/params.json`.

Variants: `main_psm.ipynb`, `main_psm_105gram_parall.ipynb` / `main_psm_205gram_parall.ipynb`
(training on trajectories with 105/205 g payload), `main_psm_fontanelli.ipynb`,
`main_mtm.ipynb`, `main_mtm_fontanelli_mdh.ipynb` (Fontanelli et al. model for comparison).

## Build / run (Docker; replication files are untracked additions)
```
docker build --progress=plain -t osrr/wpi-aim__dvrk_dynamics_identification:demo .
docker run --rm --cpus=3 --name osrr_dvrkdyn -v $PWD/out:/out osrr/wpi-aim__dvrk_dynamics_identification:demo
docker run --rm --cpus=3 --name osrr_dvrkdyn -v $PWD/out:/out \
  -e NOTEBOOKS="main_psm main_psm_105gram_parall main_psm_205gram_parall main_psm_fontanelli main_mtm" \
  osrr/wpi-aim__dvrk_dynamics_identification:demo
```
- `Dockerfile`: python:2.7.18-buster, numpy 1.16.6, scipy 1.2.3, sympy 1.3, cvxpy 1.0.25 + SCS 1.2.7,
  cloudpickle 0.8.1, Jupyter (python2 kernel), pyOpt (madebr fork, README's pySLSQP fix applied).
- `docker/run_demo.sh`: copies the repo to /tmp/work, prepares notebook copies with
  `docker/prep_nb.py` (headless backend; optionally drop modelling / trajectory-optimisation
  cells; SCS iterations), executes them with `jupyter nbconvert --execute`, then
  `docker/compare.py` compares per-joint relative torque errors and identified masses with the
  outputs stored in the authors' notebooks (`docker/nb_results.py` parses them). Prints
  `[demo] RESULT: PASS|FAIL`.
- Env: `NOTEBOOKS`, `REBUILD_MODEL` (auto: only main_psm re-derives the symbolic model; the
  others use the model .pkl present), `TRAJOPT=1` (run pyOpt section), `SDP_ITERS` (20000).

## Notes
- Python 2 only (integer `/`, `open(..., 'w+')` for pickles, `print` usage in places).
- Notebooks write into `data/` (model pkl, params.json); the demo works on a copy.
