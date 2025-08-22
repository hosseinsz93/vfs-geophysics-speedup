# VFS-Geophysics Timing & Speedup Analysis

Python scripts to parse VFS-Geophysics solver logs and calculate parallel speedup/efficiency.

## Files

- `analyze_timing.py` - Parses VFS-Geophysics `Converge_dU` log file, extracts timing data, saves CSV
- `calculate_speedup.py` - Compares timing CSVs from different core counts, calculates speedup
- `Converge_dU` - Example VFS-Geophysics log file

## Usage

1. **Extract timings:**
   ```bash
   python analyze_timing.py
   ```
   Creates `speedup_analysis.csv` with per-timestep component times.

2. **Calculate speedup:**
   ```bash
   python calculate_speedup.py
   ```
   Interactive: enter CSV files and core counts for each run. Outputs speedup tables and `speedup_results.csv`.

## Log Format Expected

```
12(IBMSERA0) 2.29e+00(s)
12(momentum) 1.20e+01(s) 1.751382e-05
12(poisson)  3.68e+01(s) Maxdiv=5.10e-04
```

## Output

- Timing breakdown by component (Momentum, Poisson, IBM routines)
- Speedup = baseline_time / parallel_time
- Efficiency = speedup / (cores/baseline_cores) × 100%
