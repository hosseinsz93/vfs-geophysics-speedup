#!/usr/bin/env python3
"""
Speedup and Parallel Efficiency Calculator
Analyzes performance scaling across different processor counts

Usage:
    python calculate_speedup.py
    
The script will interactively ask you to enter:
- Path to speedup_analysis.csv files 
- Number of processors used for each run

You need at least 2 different runs to calculate speedup.
"""

import sys
import csv
from pathlib import Path

def read_timing_data(csv_file):
    """Read timing data from speedup analysis CSV file"""
    
    data = {
        'timesteps': [],
        'total_times': [],
        'momentum_times': [],
        'poisson_times': [],
        'ibm_times': []
    }
    
    try:
        with open(csv_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data['timesteps'].append(int(row['TimeStep']))
                data['total_times'].append(float(row['TotalTime_s']))
                data['momentum_times'].append(float(row['MomentumTime_s']))
                data['poisson_times'].append(float(row['PoissonTime_s']))
                data['ibm_times'].append(float(row['IBMTime_s']))
        
        # Calculate averages (excluding first few timesteps for warmup)
        start_idx = min(2, len(data['total_times']) // 4)  # Skip first 2 steps or 25% for warmup
        
        avg_data = {
            'avg_total': sum(data['total_times'][start_idx:]) / len(data['total_times'][start_idx:]),
            'avg_momentum': sum(data['momentum_times'][start_idx:]) / len(data['momentum_times'][start_idx:]),
            'avg_poisson': sum(data['poisson_times'][start_idx:]) / len(data['poisson_times'][start_idx:]),
            'avg_ibm': sum(data['ibm_times'][start_idx:]) / len(data['ibm_times'][start_idx:]),
            'num_timesteps': len(data['total_times'])
        }
        
        return avg_data
        
    except FileNotFoundError:
        print(f"Error: File '{csv_file}' not found!")
        return None
    except Exception as e:
        print(f"Error reading '{csv_file}': {e}")
        return None

def read_config_file(config_file):
    """Read configuration file with core counts and CSV files"""
    
    runs = []
    
    try:
        with open(config_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                cores = int(row['cores'])
                csv_file = row['csv_file'].strip()
                
                # Read timing data
                timing_data = read_timing_data(csv_file)
                if timing_data:
                    runs.append({
                        'cores': cores,
                        'csv_file': csv_file,
                        'timing': timing_data
                    })
                else:
                    print(f"Warning: Skipping {csv_file} (failed to read)")
        
        # Sort by core count
        runs.sort(key=lambda x: x['cores'])
        
        return runs
        
    except FileNotFoundError:
        print(f"Error: Configuration file '{config_file}' not found!")
        return None
    except Exception as e:
        print(f"Error reading configuration: {e}")
        return None

def calculate_speedup_efficiency(runs):
    """Calculate speedup and parallel efficiency"""
    
    if not runs:
        return None
    
    # Use the run with minimum cores as baseline (serial)
    baseline = runs[0]
    baseline_cores = baseline['cores']
    baseline_timing = baseline['timing']
    
    results = []
    
    for run in runs:
        cores = run['cores']
        timing = run['timing']
        
        # Calculate speedup for each component
        speedup_total = baseline_timing['avg_total'] / timing['avg_total']
        speedup_momentum = baseline_timing['avg_momentum'] / timing['avg_momentum']
        speedup_poisson = baseline_timing['avg_poisson'] / timing['avg_poisson']
        speedup_ibm = baseline_timing['avg_ibm'] / timing['avg_ibm'] if timing['avg_ibm'] > 0 else 0
        
        # Calculate parallel efficiency (speedup / cores, normalized by baseline cores)
        core_ratio = cores / baseline_cores
        efficiency_total = speedup_total / core_ratio * 100
        efficiency_momentum = speedup_momentum / core_ratio * 100
        efficiency_poisson = speedup_poisson / core_ratio * 100
        efficiency_ibm = speedup_ibm / core_ratio * 100 if speedup_ibm > 0 else 0
        
        results.append({
            'cores': cores,
            'csv_file': run['csv_file'],
            'avg_total_time': timing['avg_total'],
            'avg_momentum_time': timing['avg_momentum'],
            'avg_poisson_time': timing['avg_poisson'],
            'avg_ibm_time': timing['avg_ibm'],
            'speedup_total': speedup_total,
            'speedup_momentum': speedup_momentum,
            'speedup_poisson': speedup_poisson,
            'speedup_ibm': speedup_ibm,
            'efficiency_total': efficiency_total,
            'efficiency_momentum': efficiency_momentum,
            'efficiency_poisson': efficiency_poisson,
            'efficiency_ibm': efficiency_ibm
        })
    
    return results, baseline

def print_speedup_analysis(results, baseline):
    """Print comprehensive speedup and efficiency analysis"""
    
    print("=" * 80)
    print("SPEEDUP AND PARALLEL EFFICIENCY ANALYSIS")
    print("=" * 80)
    print(f"Baseline: {baseline['cores']} cores ({baseline['csv_file']})")
    print(f"Baseline Total Time: {baseline['timing']['avg_total']:.3f} s/step")
    print()
    
    # Print results table
    print("PERFORMANCE SCALING RESULTS:")
    print("-" * 80)
    header = f"{'Cores':>5} {'Total':>8} {'Momentum':>10} {'Poisson':>9} {'IBM':>7} {'File':<25}"
    print(header)
    print("-" * 80)
    
    for result in results:
        print(f"{result['cores']:>5} "
              f"{result['avg_total_time']:>8.2f} "
              f"{result['avg_momentum_time']:>10.2f} "
              f"{result['avg_poisson_time']:>9.2f} "
              f"{result['avg_ibm_time']:>7.2f} "
              f"{Path(result['csv_file']).name:<25}")
    
    print()
    print("SPEEDUP ANALYSIS:")
    print("-" * 80)
    header = f"{'Cores':>5} {'Total':>8} {'Momentum':>10} {'Poisson':>9} {'IBM':>7} {'Ideal':>8}"
    print(header)
    print("-" * 80)
    
    for result in results:
        ideal_speedup = result['cores'] / baseline['cores']
        print(f"{result['cores']:>5} "
              f"{result['speedup_total']:>8.2f} "
              f"{result['speedup_momentum']:>10.2f} "
              f"{result['speedup_poisson']:>9.2f} "
              f"{result['speedup_ibm']:>7.2f} "
              f"{ideal_speedup:>8.2f}")
    
    print()
    print("PARALLEL EFFICIENCY (%):")
    print("-" * 80)
    header = f"{'Cores':>5} {'Total':>8} {'Momentum':>10} {'Poisson':>9} {'IBM':>7} {'Overall':>9}"
    print(header)
    print("-" * 80)
    
    for result in results:
        # Overall efficiency based on total time
        overall_eff = result['efficiency_total']
        print(f"{result['cores']:>5} "
              f"{result['efficiency_total']:>8.1f} "
              f"{result['efficiency_momentum']:>10.1f} "
              f"{result['efficiency_poisson']:>9.1f} "
              f"{result['efficiency_ibm']:>7.1f} "
              f"{overall_eff:>9.1f}")
    
    print()
    print("PERFORMANCE NOTES:")
    print("- Speedup = T_baseline / T_current")
    print("- Efficiency = Speedup / (Cores/Baseline_Cores) × 100%")
    print("- 100% efficiency = perfect linear scaling")
    print("- >100% efficiency can occur due to cache effects or measurement variations")
    print("- Focus on Momentum and Poisson components (main computational work)")

def save_speedup_results(results, baseline, filename="speedup_results.csv"):
    """Save speedup analysis results to CSV"""
    
    try:
        with open(filename, 'w', newline='') as f:
            fieldnames = [
                'cores', 'csv_file', 
                'avg_total_time', 'avg_momentum_time', 'avg_poisson_time', 'avg_ibm_time',
                'speedup_total', 'speedup_momentum', 'speedup_poisson', 'speedup_ibm',
                'efficiency_total', 'efficiency_momentum', 'efficiency_poisson', 'efficiency_ibm'
            ]
            
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for result in results:
                writer.writerow(result)
        
        print(f"\nDetailed results saved to '{filename}'")
        
    except Exception as e:
        print(f"Error saving results: {e}")

def create_sample_config():
    """Create a sample configuration file"""
    
    sample_config = """cores,csv_file
1,serial_speedup_analysis.csv
4,parallel_4_speedup_analysis.csv
8,parallel_8_speedup_analysis.csv
16,parallel_16_speedup_analysis.csv"""
    
    with open("sample_config.txt", "w") as f:
        f.write(sample_config)
    
    print("Sample configuration file created: sample_config.txt")
    print("Edit this file with your actual CSV filenames and core counts.")

def get_user_input():
    """Get CSV file paths and processor counts interactively from user"""
    runs = []
    
    print("=== SPEEDUP ANALYSIS SETUP ===")
    print("Enter your timing CSV files and processor counts.")
    print("Press Enter with empty filename to finish.\n")
    
    while True:
        # Get CSV file path
        csv_file = input("Enter path to speedup_analysis.csv file (or press Enter to finish): ").strip()
        
        if not csv_file:
            if len(runs) == 0:
                print("Error: You must enter at least one CSV file.")
                continue
            break
            
        # Check if file exists
        if not Path(csv_file).exists():
            print(f"Error: File '{csv_file}' not found. Please try again.")
            continue
            
        # Get number of processors
        try:
            cores = int(input("Enter number of processors used for this run: "))
            if cores <= 0:
                print("Error: Number of processors must be positive. Please try again.")
                continue
        except ValueError:
            print("Error: Invalid number. Please enter a positive integer.")
            continue
            
        # Check if this core count already exists
        if any(run['cores'] == cores for run in runs):
            print(f"Error: Core count {cores} already entered. Please use a different number.")
            continue
            
        # Read timing data to validate file
        timing_data = read_timing_data(csv_file)
        if timing_data:
            runs.append({
                'cores': cores,
                'csv_file': csv_file,
                'timing': timing_data
            })
            print(f"✓ Added: {cores} cores -> {csv_file}\n")
        else:
            print(f"Error: Could not read timing data from '{csv_file}'. Please check the file format.\n")
    
    # Sort by number of cores
    runs.sort(key=lambda x: x['cores'])
    
    print(f"\nSummary: Found {len(runs)} valid runs")
    for run in runs:
        print(f"  {run['cores']} cores: {run['csv_file']}")
    
    return runs

def main():
    """Main speedup analysis function"""
    
    print("SPEEDUP AND PARALLEL EFFICIENCY CALCULATOR")
    print("=" * 50)
    
    # Get user input interactively
    runs = get_user_input()
    
    if not runs:
        print("No valid timing data found!")
        return
    
    if len(runs) < 2:
        print("Need at least 2 different core counts for speedup analysis!")
        return
    
    print(f"\nProcessing {len(runs)} runs...")
    
    # Calculate speedup and efficiency
    results, baseline = calculate_speedup_efficiency(runs)
    
    # Print analysis
    print_speedup_analysis(results, baseline)
    
    # Save results
    save_speedup_results(results, baseline)
    
    print("\nSpeedup analysis complete!")

if __name__ == "__main__":
    main()
