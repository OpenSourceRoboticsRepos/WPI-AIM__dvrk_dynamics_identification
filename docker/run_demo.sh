#!/bin/bash
# Headless replication demo: execute the upstream notebooks (modified copies) and compare the
# identification/validation results with the outputs stored in the authors' notebooks.
set -u
REPO=/opt/dvrk_dynamics_identification
OUT=${OUT:-/out}
NOTEBOOKS=${NOTEBOOKS:-"main_psm"}
REBUILD_MODEL=${REBUILD_MODEL:-auto}   # auto: rebuild only in main_psm (psm model); 0/1 force
TRAJOPT=${TRAJOPT:-0}
SDP_ITERS=${SDP_ITERS:-20000}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-3} OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-3} MKL_NUM_THREADS=${MKL_NUM_THREADS:-3}

mkdir -p "$OUT"
WORK=/tmp/work; rm -rf $WORK; cp -r $REPO $WORK; cd $WORK
echo "[demo] notebooks: $NOTEBOOKS  rebuild_model=$REBUILD_MODEL trajopt=$TRAJOPT sdp_iters=$SDP_ITERS"
python -c "import numpy,scipy,sympy,cvxpy,cloudpickle; print('[demo] numpy %s scipy %s sympy %s cvxpy %s cloudpickle %s' % (numpy.__version__, scipy.__version__, sympy.__version__, cvxpy.__version__, cloudpickle.__version__))"
FAILED=""
for nbn in $NOTEBOOKS; do
  rb=$REBUILD_MODEL
  if [ "$rb" = auto ]; then [ "$nbn" = main_psm ] && rb=1 || rb=0; fi
  python $WORK/docker/prep_nb.py $nbn.ipynb _run_$nbn.ipynb --rebuild-model $rb --trajopt $TRAJOPT \
      --sdp-iters $SDP_ITERS --summary $OUT/${nbn}_summary.json > $OUT/${nbn}_prep.log
  echo "[demo] === $nbn (rebuild_model=$rb) started $(date +%T)"
  t0=$(date +%s)
  jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 \
      --ExecutePreprocessor.kernel_name=python2 _run_$nbn.ipynb --output $OUT/${nbn}_executed.ipynb \
      > $OUT/${nbn}_nbconvert.log 2>&1
  rc=$?
  echo "[demo] === $nbn finished rc=$rc in $(( $(date +%s) - t0 )) s"
  if [ $rc -ne 0 ]; then tail -30 $OUT/${nbn}_nbconvert.log; FAILED="$FAILED $nbn"; fi
done
cp -r $WORK/data/*/dynamic_params $OUT/ 2>/dev/null
python $WORK/docker/compare.py --orig-dir $REPO --out-dir $OUT $NOTEBOOKS
rc=$?
if [ -n "$FAILED" ]; then echo "[demo] notebooks failed:$FAILED"; rc=1; fi
[ $rc -eq 0 ] && echo "[demo] RESULT: PASS" || echo "[demo] RESULT: FAIL"
exit $rc
