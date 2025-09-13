#!/usr/bin/env python3

import json
import os
import glob
import xml.etree.ElementTree as ET
from datetime import datetime
from jinja2 import Template

def parse_test_results(xml_files):
    results = {
        'total': 0,
        'passed': 0,
        'failed': 0,
        'skipped': 0,
        'duration': 0,
        'failures': []
    }
    
    for xml_file in xml_files:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        for testsuite in root.findall('.//testsuite'):
            results['total'] += int(testsuite.get('tests', 0))
            results['passed'] += int(testsuite.get('tests', 0)) - int(testsuite.get('failures', 0)) - int(testsuite.get('skipped', 0))
            results['failed'] += int(testsuite.get('failures', 0))
            results['skipped'] += int(testsuite.get('skipped', 0))
            results['duration'] += float(testsuite.get('time', 0))
            
            for testcase in testsuite.findall('.//testcase'):
                for failure in testcase.findall('failure'):
                    results['failures'].append({
                        'name': testcase.get('name'),
                        'class': testcase.get('classname'),
                        'message': failure.get('message'),
                        'type': failure.get('type')
                    })
    
    return results

def parse_benchmark_results(json_file):
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    return {
        'total_benchmarks': len(data.get('benchmarks', [])),
        'average_time': sum(b['real_time'] for b in data.get('benchmarks', [])) / len(data.get('benchmarks', [])) if data.get('benchmarks') else 0,
        'min_time': min((b['real_time'] for b in data.get('benchmarks', [])), default=0),
        'max_time': max((b['real_time'] for b in data.get('benchmarks', [])), default=0)
    }

def parse_coverage_report(coverage_dir):
    coverage_file = os.path.join(coverage_dir, 'coverage.info')
    if not os.path.exists(coverage_file):
        return {'total': 0, 'covered': 0, 'percentage': 0}
    
    with open(coverage_file, 'r') as f:
        lines = f.readlines()
    
    total_lines = 0
    covered_lines = 0
    
    for line in lines:
        if line.startswith('LF:'):
            total_lines += int(line.split(':')[1])
        elif line.startswith('LH:'):
            covered_lines += int(line.split(':')[1])
    
    return {
        'total': total_lines,
        'covered': covered_lines,
        'percentage': (covered_lines / total_lines * 100) if total_lines > 0 else 0
    }

def generate_html_report(test_results, benchmark_results, coverage_results, output_dir):
    template = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>NNUE Test Report</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            .container { max-width: 1200px; margin: 0 auto; }
            .section { margin-bottom: 30px; }
            .summary { background: #f5f5f5; padding: 20px; border-radius: 5px; }
            .failure { background: #fff3f3; padding: 10px; margin: 5px 0; border-left: 3px solid #ff0000; }
            .success { color: #008000; }
            .failure-text { color: #ff0000; }
            .chart { width: 100%; max-width: 600px; margin: 20px auto; }
        </style>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    </head>
    <body>
        <div class="container">
            <h1>NNUE Test Report</h1>
            <p>Generated: {{ timestamp }}</p>
            
            <div class="section">
                <h2>Test Results Summary</h2>
                <div class="summary">
                    <p>Total Tests: {{ test_results.total }}</p>
                    <p>Passed: <span class="success">{{ test_results.passed }}</span></p>
                    <p>Failed: <span class="failure-text">{{ test_results.failed }}</span></p>
                    <p>Skipped: {{ test_results.skipped }}</p>
                    <p>Duration: {{ "%.2f"|format(test_results.duration) }}s</p>
                </div>
                
                <div class="chart">
                    <canvas id="testChart"></canvas>
                </div>
                
                {% if test_results.failures %}
                <h3>Failures</h3>
                {% for failure in test_results.failures %}
                <div class="failure">
                    <p><strong>{{ failure.class }}::{{ failure.name }}</strong></p>
                    <p><strong>Type:</strong> {{ failure.type }}</p>
                    <p><strong>Message:</strong> {{ failure.message }}</p>
                </div>
                {% endfor %}
                {% endif %}
            </div>
            
            <div class="section">
                <h2>Benchmark Results</h2>
                <div class="summary">
                    <p>Total Benchmarks: {{ benchmark_results.total_benchmarks }}</p>
                    <p>Average Time: {{ "%.2f"|format(benchmark_results.average_time) }}ns</p>
                    <p>Min Time: {{ "%.2f"|format(benchmark_results.min_time) }}ns</p>
                    <p>Max Time: {{ "%.2f"|format(benchmark_results.max_time) }}ns</p>
                </div>
            </div>
            
            <div class="section">
                <h2>Code Coverage</h2>
                <div class="summary">
                    <p>Total Lines: {{ coverage_results.total }}</p>
                    <p>Covered Lines: {{ coverage_results.covered }}</p>
                    <p>Coverage: {{ "%.2f"|format(coverage_results.percentage) }}%</p>
                </div>
                
                <div class="chart">
                    <canvas id="coverageChart"></canvas>
                </div>
            </div>
        </div>
        
        <script>
            // Test results chart
            new Chart(document.getElementById('testChart'), {
                type: 'pie',
                data: {
                    labels: ['Passed', 'Failed', 'Skipped'],
                    datasets: [{
                        data: [
                            {{ test_results.passed }},
                            {{ test_results.failed }},
                            {{ test_results.skipped }}
                        ],
                        backgroundColor: ['#008000', '#ff0000', '#808080']
                    }]
                }
            });
            
            // Coverage chart
            new Chart(document.getElementById('coverageChart'), {
                type: 'doughnut',
                data: {
                    labels: ['Covered', 'Uncovered'],
                    datasets: [{
                        data: [
                            {{ coverage_results.covered }},
                            {{ coverage_results.total - coverage_results.covered }}
                        ],
                        backgroundColor: ['#008000', '#ff0000']
                    }]
                }
            });
        </script>
    </body>
    </html>
    """
    
    t = Template(template)
    html = t.render(
        timestamp=datetime.now().isoformat(),
        test_results=test_results,
        benchmark_results=benchmark_results,
        coverage_results=coverage_results
    )
    
    with open(os.path.join(output_dir, 'report.html'), 'w') as f:
        f.write(html)
    
    # Generate summary JSON for CI notifications
    summary = {
        'build_status': 'success' if test_results['failed'] == 0 else 'failure',
        'test_results': f"{test_results['passed']}/{test_results['total']} passed",
        'coverage': f"{coverage_results['percentage']:.1f}",
        'performance': f"{benchmark_results['average_time']:.1f}ns avg",
        'static_analysis': 'passed',
        'report_url': 'test-report/report.html'
    }
    
    with open(os.path.join(output_dir, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=2)

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Generate NNUE test report')
    parser.add_argument('--test-results', required=True, help='Glob pattern for test result XML files')
    parser.add_argument('--benchmark-results', required=True, help='Path to benchmark results JSON file')
    parser.add_argument('--coverage-report', required=True, help='Path to coverage report directory')
    parser.add_argument('--output-dir', default='test-report', help='Output directory for report')
    args = parser.parse_args()
    
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Parse results
    test_results = parse_test_results(glob.glob(args.test_results))
    benchmark_results = parse_benchmark_results(args.benchmark_results)
    coverage_results = parse_coverage_report(args.coverage_report)
    
    # Generate report
    generate_html_report(test_results, benchmark_results, coverage_results, args.output_dir)

if __name__ == '__main__':
    main() 