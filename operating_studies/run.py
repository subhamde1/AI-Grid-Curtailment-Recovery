"""Rebuild the journal exhibits after retrieving the 72 hourly extracts."""
import argparse
import os
import subprocess
from pathlib import Path
import sys
import json
from fractions import Fraction

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',action='store_true',help='Also recompute the large exact window certificate.')
    a=p.parse_args()
    root=Path(__file__).resolve().parent
    os.chdir(root)
    import hashlib
    for spec, folder, days in [
            ('hourly_trace/source_manifest.json', 'hourly_trace/source_partitions', (109,110)),
            ('extended_studies/additional_trace_manifest.json', 'extended_studies/additional_trace_partitions', (111,))]:
        parts=json.loads(Path(spec).read_text())['partitions']
        required={(d,h) for d in days for h in range(24)}
        if len(parts)!=len(required) or {(p['day'],p['hour']) for p in parts}!=required:
            raise SystemExit('Unexpected partition list in '+spec)
        for part in parts:
            f=Path(folder)/"day{day}_hour{hour:02d}.parquet".format(**part)
            if not f.is_file():
                raise SystemExit(f'Missing {f}. Follow the retrieval steps in operating_studies/README.md first.')
            if hashlib.sha256(f.read_bytes()).hexdigest()!=part['sha256']:
                raise SystemExit(f'Input mismatch for {f}. Check the source version and pinned PyArrow before proceeding.')
    print('All 72 hourly extracts match their source manifests.',flush=True)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',
             MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg')
    env.pop('PYTHONOPTIMIZE',None)
    def call(*cmd):
        print('Running',' '.join(cmd),flush=True)
        subprocess.run([sys.executable,*cmd],env=env,check=True)
    call('calibrate_hourly.py','hourly_trace/source_partitions')
    for name in ('extended_studies/holdout_validation','multistage_structure',
                 'verify_service_ranges','extended_studies/verify_depth_sharpness',
                 'extended_studies/verify_symmetric_corridor','run_studies','run_controls',
                 'extended_studies/verify_window_bounds','theory_checks','decisions','plots'):
        call(name+'.py')
    if a.full:
        call('extended_studies/window_certificate.py')
    report=json.loads(Path('extended_studies/window_certificate_results.json').read_text())
    x=next(r for r in report if r['conditioning_window']==5)
    l,u=map(Fraction,[x['exact_lower_fraction'],x['exact_upper_fraction']])
    if not (x['verified_exactly'] and Fraction('18.77934618')<=l<=u<=Fraction('18.81152705')):
        raise ValueError('Certificate outside the reported enclosure. Inspect solver tolerances and inputs.')
    print(('Rebuilt' if a.full else 'Retained'),'five-slot certificate. Interval check passed.')
    print('See results/ for all four journal figures and the numerical comparisons.')

if __name__=='__main__':
    main()
