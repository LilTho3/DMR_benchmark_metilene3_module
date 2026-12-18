# Metilene 3 analysis module
Runs the metilene3 tool on WGBS data to predict DMRs. Used in an omnibenchmark workflow.

## Omnibenchmark
Entrypoint in `run_metilene3.py`.

Debugging script:
```bash
python3 run_metilene3.py --output_dir output --name home --output methods.called_DMRs=data/output_dmrs.bed --data data/cyberDMR_sim.tar.gz
```