#!/usr/bin/env python3
"""
CFD Convergence Log Analyzer
Analyzes wall-clock timing data from Converge_dU file

Usage:
    python analyze_timing.py [filename]
    
If no filename is provided, it will look for 'Converge_dU' in the current directory.
"""

import re
import sys
from pathlib import Path

def parse_convergence_log(filename):
    """Parse convergence log file and extract timing data"""
    data = {
        'time_steps': [],
        'ibmsera0': [], 'ibmsera1': [], 'ibmsera2': [], 'ibmsera3': [], 'ibmsera4': [],
        'momentum_time': [], 'momentum_residual': [],
        'poisson_time': [], 'maxdiv': []
    }
    
    try:
        with open(filename, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                    
                # Parse IBM routines: e.g., "0(IBMSERA0) 5.20e-01(s)"
                ibm_match = re.match(r'(\d+)\(IBMSERA(\d+)\)\s+([\d.e+-]+)\(s\)', line)
                if ibm_match:
                    timestep = int(ibm_match.group(1))
                    routine_num = int(ibm_match.group(2))
                    time_val = float(ibm_match.group(3))
                    
                    if timestep not in data['time_steps']:
                        data['time_steps'].append(timestep)
                    
                    ibm_key = f'ibmsera{routine_num}'
                    while len(data[ibm_key]) <= timestep:
                        data[ibm_key].append(0.0)
                    data[ibm_key][timestep] = time_val
                
                # Parse momentum: e.g., "0(momentum) 3.47e+01(s) 4.644707e-07"
                momentum_match = re.match(r'(\d+)\(momentum\)\s+([\d.e+-]+)\(s\)\s+([\d.e+-]+)', line)
                if momentum_match:
                    timestep = int(momentum_match.group(1))
                    time_val = float(momentum_match.group(2))
                    residual = float(momentum_match.group(3))
                    
                    while len(data['momentum_time']) <= timestep:
                        data['momentum_time'].append(0.0)
                        data['momentum_residual'].append(0.0)
                    
                    data['momentum_time'][timestep] = time_val
                    data['momentum_residual'][timestep] = residual
                
                # Parse Poisson: e.g., "0(poisson) 3.14e+01(s) Maxdiv=2.18e-03"
                poisson_match = re.match(r'(\d+)\(poisson\)\s+([\d.e+-]+)\(s\)\s+Maxdiv=([\d.e+-]+)', line)
                if poisson_match:
                    timestep = int(poisson_match.group(1))
                    time_val = float(poisson_match.group(2))
                    maxdiv = float(poisson_match.group(3))
                    
                    while len(data['poisson_time']) <= timestep:
                        data['poisson_time'].append(0.0)
                        data['maxdiv'].append(0.0)
                    
                    data['poisson_time'][timestep] = time_val
                    data['maxdiv'][timestep] = maxdiv
        
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found!")
        return None
    except Exception as e:
        print(f"Error reading file: {e}")
        return None
    
    return data

def calculate_timing_statistics(data):
    """Calculate timing statistics and cumulative wall-clock time"""
    
    if not data or not data['time_steps']:
        return None, None, None
    
    num_steps = len(data['time_steps'])
    
    # Initialize arrays
    momentum_time = [0.0] * num_steps
    poisson_time = [0.0] * num_steps
    total_ibm_time = [0.0] * num_steps
    
    # Fill timing arrays
    for i in range(num_steps):
        if i < len(data['momentum_time']):
            momentum_time[i] = data['momentum_time'][i]
        if i < len(data['poisson_time']):
            poisson_time[i] = data['poisson_time'][i]
    
    # Sum all IBM routines
    for ibm_idx in range(5):
        key = f'ibmsera{ibm_idx}'
        if key in data:
            for i in range(num_steps):
                if i < len(data[key]):
                    total_ibm_time[i] += data[key][i]
    
    # Total time per step
    total_time_per_step = [m + p + ibm for m, p, ibm in zip(momentum_time, poisson_time, total_ibm_time)]
    
    # Cumulative wall-clock time
    cumulative_time = []
    running_total = 0.0
    for time_step in total_time_per_step:
        running_total += time_step
        cumulative_time.append(running_total)
    
    # Statistics
    if total_time_per_step:
        avg_total = sum(total_time_per_step) / len(total_time_per_step)
        avg_momentum = sum(momentum_time) / len(momentum_time)
        avg_poisson = sum(poisson_time) / len(poisson_time)
        avg_ibm = sum(total_ibm_time) / len(total_ibm_time)
        
        stats = {
            'total_time_steps': num_steps,
            'total_wall_clock_time': cumulative_time[-1] if cumulative_time else 0,
            'avg_time_per_step': avg_total,
            'min_time_per_step': min(total_time_per_step),
            'max_time_per_step': max(total_time_per_step),
            'avg_momentum_time': avg_momentum,
            'avg_poisson_time': avg_poisson,
            'avg_ibm_time': avg_ibm,
            'momentum_fraction': (avg_momentum / avg_total * 100) if avg_total > 0 else 0,
            'poisson_fraction': (avg_poisson / avg_total * 100) if avg_total > 0 else 0,
            'ibm_fraction': (avg_ibm / avg_total * 100) if avg_total > 0 else 0,
        }
    else:
        stats = {}
    
    return stats, cumulative_time, total_time_per_step

def print_timing_report(stats):
    """Print comprehensive timing report"""
    
    print("=" * 60)
    print("CFD SIMULATION TIMING ANALYSIS")
    print("=" * 60)
    print(f"Total Time Steps Analyzed: {stats['total_time_steps']}")
    print(f"Total Wall-Clock Time: {stats['total_wall_clock_time']:.2f} seconds")
    print(f"                      = {stats['total_wall_clock_time']/60:.2f} minutes")
    print(f"                      = {stats['total_wall_clock_time']/3600:.2f} hours")
    print()
    
    print("TIME PER STEP STATISTICS:")
    print(f"  Average: {stats['avg_time_per_step']:.2f} s")
    print(f"  Minimum: {stats['min_time_per_step']:.2f} s")
    print(f"  Maximum: {stats['max_time_per_step']:.2f} s")
    print()
    
    print("COMPONENT BREAKDOWN (Average):")
    print(f"  Momentum Solver: {stats['avg_momentum_time']:.2f} s ({stats['momentum_fraction']:.1f}%)")
    print(f"  Poisson Solver:  {stats['avg_poisson_time']:.2f} s ({stats['poisson_fraction']:.1f}%)")
    print(f"  IBM Routines:    {stats['avg_ibm_time']:.2f} s ({stats['ibm_fraction']:.1f}%)")
    print()
    
    # Performance projections
    time_per_step = stats['avg_time_per_step']
    print("PERFORMANCE PROJECTIONS:")
    print(f"  100 time steps:   {time_per_step * 100 / 60:.1f} minutes")
    print(f"  1000 time steps:  {time_per_step * 1000 / 3600:.1f} hours")
    print(f"  10000 time steps: {time_per_step * 10000 / 3600:.1f} hours")

def save_speedup_csv(data, cumulative_time, total_time_per_step, filename="speedup_analysis.csv"):
    """Save essential timing data for speedup and parallel efficiency analysis"""
    
    try:
        with open(filename, 'w') as f:
            # Minimal header for speedup analysis
            header = ['TimeStep', 'TotalTime_s', 'MomentumTime_s', 'PoissonTime_s', 'IBMTime_s']
            f.write(','.join(header) + '\n')
            
            # Data rows with only essential timing components
            time_steps = data['time_steps']
            for i, ts in enumerate(time_steps):
                # Calculate total IBM time for this timestep
                ibm_total = 0.0
                for j in range(5):
                    key = f'ibmsera{j}'
                    if key in data and i < len(data[key]):
                        ibm_total += data[key][i]
                
                row = [
                    str(ts),
                    f"{total_time_per_step[i]:.3f}" if i < len(total_time_per_step) else "0",
                    f"{data['momentum_time'][i]:.3f}" if i < len(data['momentum_time']) else "0",
                    f"{data['poisson_time'][i]:.3f}" if i < len(data['poisson_time']) else "0",
                    f"{ibm_total:.3f}"
                ]
                
                f.write(','.join(row) + '\n')
        
        print(f"Speedup analysis data saved as '{filename}'")
        
    except Exception as e:
        print(f"Error saving CSV file: {e}")

def print_speedup_summary(stats):
    """Print summary focused on parallel performance metrics"""
    
    print("=" * 60)
    print("PARALLEL PERFORMANCE ANALYSIS")
    print("=" * 60)
    print(f"Total Time Steps: {stats['total_time_steps']}")
    print(f"Average Time per Step: {stats['avg_time_per_step']:.3f} seconds")
    print()
    
    print("COMPONENT TIMING (for speedup calculation):")
    print(f"  Momentum Solver: {stats['avg_momentum_time']:.3f} s/step")
    print(f"  Poisson Solver:  {stats['avg_poisson_time']:.3f} s/step") 
    print(f"  IBM Routines:    {stats['avg_ibm_time']:.3f} s/step")
    print(f"  Total:          {stats['avg_time_per_step']:.3f} s/step")
    print()
    
    print("NOTES FOR SPEEDUP ANALYSIS:")
    print("- Compare these times with serial/different processor counts")
    print("- Speedup = T_serial / T_parallel") 
    print("- Parallel Efficiency = Speedup / Number_of_Processors")
    print("- Focus on Momentum and Poisson components (typically parallelized)")
    print("- IBM routines may have different scaling characteristics")

def main():
    """Main analysis function"""
    
    # Get filename from command line or use default
    if len(sys.argv) > 1:
        log_file = sys.argv[1]
    else:
        log_file = "Converge_dU"
    
    print(f"Analyzing timing data from: {log_file}")
    
    # Parse the log file
    data = parse_convergence_log(log_file)
    
    if not data or not data['time_steps']:
        print("No valid data found in the file!")
        return
    
    print(f"Found data for {len(data['time_steps'])} time steps")
    
    # Calculate statistics
    stats, cumulative_time, total_time_per_step = calculate_timing_statistics(data)
    
    if not stats:
        print("Error calculating statistics!")
        return
    
    # Print report
    print_speedup_summary(stats)
    
    # Save speedup analysis data
    print("\nSaving speedup analysis data...")
    save_speedup_csv(data, cumulative_time, total_time_per_step)
    
    print("\nAnalysis complete!")

if __name__ == "__main__":
    main()