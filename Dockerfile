#### CPU-only, headless replication image for dvrk_dynamics_identification (RA-L 2019,
#### "A Convex Optimization-Based Dynamic Model Identification Package for the dVRK").
####
#### Python 2.7 (the code is Python 2: integer division, pickle in 'w+' mode, ipython2 kernel),
#### NumPy 1.16 / SciPy 1.2 / SymPy 1.3 / pandas 0.24 / matplotlib 2.2 / cloudpickle 0.8,
#### CVXPY 1.0 + SCS 1.2 (the convex SDP identification uses cvxpy with solver=SCS, as upstream),
#### pyOpt (madebr/pyOpt at 57e5c14, Jan 2018, last Python-2 era commit; README's pySLSQP fix applied) for excitation-trajectory optimisation,
#### Jupyter (python2 kernel) to execute the notebooks headless with nbconvert.
####
#### Build (from the repository root):
####   docker build --progress=plain -t osrr/wpi-aim__dvrk_dynamics_identification:demo .
####
#### Run the default demo (PSM: symbolic modelling + OLS/WLS/convex SDP identification on the
#### bundled measured trajectory 'one', validation on 'two'; ~45 min on 3 cores):
####   docker run --rm --cpus=3 --name osrr_dvrkdyn -v $PWD/out:/out \
####     osrr/wpi-aim__dvrk_dynamics_identification:demo
#### Prints per-joint relative torque errors next to the authors' stored notebook outputs and
#### "[demo] RESULT: PASS|FAIL". Executed notebooks + summaries are written to /out.
#### Options (env vars, see docker/run_demo.sh):
####   -e NOTEBOOKS="main_psm main_psm_105gram_parall main_psm_205gram_parall main_psm_fontanelli main_mtm"
####   -e REBUILD_MODEL=1   re-run the symbolic modelling (default 1 for the first notebook of each
####                        model; later notebooks reuse the freshly saved model .pkl)
####   -e TRAJOPT=1         also run the excitation-trajectory optimisation section (pyOpt SLSQP)
####   -e SDP_ITERS=20000   SCS iterations (upstream value 20000)
FROM python:2.7.18-buster

ENV DEBIAN_FRONTEND=noninteractive \
    OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 \
    MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1

# buster is archived: point apt at archive.debian.org
RUN sed -i -e 's|deb.debian.org|archive.debian.org|g' -e '/buster-updates/d' -e 's|security.debian.org/debian-security|archive.debian.org/debian-security|g' /etc/apt/sources.list \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends gfortran libopenblas-dev liblapack-dev swig \
 && rm -rf /var/lib/apt/lists/*

RUN pip install "pip<21" "setuptools<45" wheel \
 && pip install numpy==1.16.6 \
 && pip install scipy==1.2.3 sympy==1.3 mpmath==1.1.0 pandas==0.24.2 matplotlib==2.2.5 \
        cloudpickle==0.8.1 tabulate==0.8.7 \
 && pip install scs==1.2.7 ecos==2.0.7.post1 osqp==0.6.1 multiprocess==0.70.9 "toolz<0.11" six \
 && pip install cvxpy==1.0.25

RUN pip install ipython==5.10.0 ipykernel==4.10.1 jupyter_client==5.3.5 nbformat==4.4.0 \
        nbconvert==5.6.1 tornado==5.1.1 pyzmq==19.0.2 "jupyter_core<4.7" "traitlets<5" \
        "prompt_toolkit<2" "mistune<2" "bleach<4" "jinja2<3" "markupsafe<2" "pygments<2.6" \
        "entrypoints<0.4" "testpath<0.5" "pandocfilters<1.5" "defusedxml<0.8" \
 && python -m ipykernel install --name python2

# pyOpt (original pyopt.org tarball is gone; madebr/pyOpt is the maintained mirror)
RUN git clone https://github.com/madebr/pyOpt.git /tmp/pyOpt \
 && cd /tmp/pyOpt && git checkout -q 57e5c14 && git log -1 --format='pyOpt %h %ad' \
 && python setup.py install > /tmp/pyopt_build.log 2>&1 || tail -40 /tmp/pyopt_build.log ; \
    PYOPT_DIR=$(python -c "import os,pyOpt;print(os.path.dirname(pyOpt.__file__))" 2>/dev/null) ; \
    if [ -n "$PYOPT_DIR" ] && [ -f "$PYOPT_DIR/pySLSQP/pySLSQP.py" ]; then \
      sed -i -e 's/numpy.zeros(\[la\], numpy.float)/numpy.zeros(la, numpy.float)/' \
             -e 's/numpy.zeros(\[la,n+1\], numpy.float)/numpy.zeros([la[0], n + 1], numpy.float)/' \
             -e 's/numpy.zeros(\[lw\], numpy.float)/numpy.zeros(lw, numpy.float)/' \
             -e 's/numpy.zeros(\[ljw\], numpy.intc)/numpy.zeros(ljw, numpy.intc)/' \
             "$PYOPT_DIR/pySLSQP/pySLSQP.py" ; fi ; \
    rm -rf /tmp/pyOpt ; cd / && python -c "import pyOpt; from pyOpt import pySLSQP, pyNSGA2, pyNLPQL, pySOLVOPT; print('pyOpt OK')" || echo "pyOpt NOT available"

COPY . /opt/dvrk_dynamics_identification
WORKDIR /opt/dvrk_dynamics_identification
RUN python -c "import numpy, scipy, sympy, cvxpy, scs, cloudpickle, pandas, matplotlib; \
print('numpy', numpy.__version__, 'scipy', scipy.__version__, 'sympy', sympy.__version__, 'cvxpy', cvxpy.__version__, 'scs', getattr(scs,'__version__','?'), 'cloudpickle', cloudpickle.__version__); \
print(cvxpy.installed_solvers())"

CMD ["bash", "docker/run_demo.sh"]
