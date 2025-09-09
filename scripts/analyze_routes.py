#!/usr/bin/env python3
"""
Analyze all routes in the application
"""

import re
import os
from pathlib import Path

def extract_routes(file_path):
    """Extract routes from a Python file"""
    routes = []
    with open(file_path, 'r') as f:
        content = f.read()
        
    # Find all route decorators
    pattern = r'@\w+\.route\([\'"]([^\'"]+)[\'"](?:,\s*methods=\[([^\]]+)\])?\)'
    matches = re.findall(pattern, content)
    
    for match in matches:
        path = match[0]
        methods = match[1] if match[1] else 'GET'
        # Clean up methods
        if methods:
            methods = methods.replace("'", "").replace('"', "").replace(" ", "")
        routes.append((path, methods))
    
    return routes

def main():
    # Files to analyze
    files = [
        'app.py',
        'modules/admin/routes.py',
        'modules/teachers/routes.py',
        'modules/banking/routes.py',
        'modules/salary/routes.py'
    ]
    
    all_routes = {}
    
    for file_path in files:
        if os.path.exists(file_path):
            routes = extract_routes(file_path)
            all_routes[file_path] = routes
    
    # Print organized route map
    print("=" * 80)
    print("COMPLETE ROUTE MAP - BMSIT BANKING SYSTEM")
    print("=" * 80)
    
    # Group by module
    modules = {
        'app.py': 'MAIN APP ROUTES',
        'modules/admin/routes.py': 'ADMIN API ROUTES (/api/admin)',
        'modules/teachers/routes.py': 'TEACHER API ROUTES (/api/teachers)',
        'modules/banking/routes.py': 'BANKING API ROUTES (/api/banking)',
        'modules/salary/routes.py': 'SALARY API ROUTES (/api/salary)'
    }
    
    for file_path, title in modules.items():
        if file_path in all_routes:
            print(f"\n{title}")
            print("-" * len(title))
            routes = all_routes[file_path]
            for route, methods in sorted(routes):
                print(f"  {methods:15} {route}")
    
    # Count totals
    total = sum(len(routes) for routes in all_routes.values())
    print(f"\n{'=' * 80}")
    print(f"TOTAL ROUTES: {total}")
    print(f"{'=' * 80}")
    
    # Check for API endpoints referenced in frontend
    print("\nCHECKING FRONTEND API CALLS...")
    print("-" * 40)
    
    # Search for fetch calls in templates
    template_dir = Path('templates')
    if template_dir.exists():
        for html_file in template_dir.rglob('*.html'):
            with open(html_file, 'r') as f:
                content = f.read()
                # Find fetch calls
                fetch_pattern = r'fetch\([\'"`]([^\'"`]+)[\'"`]'
                fetches = re.findall(fetch_pattern, content)
                if fetches:
                    print(f"\n{html_file.relative_to('.')}:")
                    for fetch_url in fetches:
                        # Check if this route exists
                        route_exists = False
                        for file_routes in all_routes.values():
                            for route, _ in file_routes:
                                if fetch_url.replace('/api', '') in route or route in fetch_url:
                                    route_exists = True
                                    break
                        
                        status = "✅" if route_exists else "❌"
                        print(f"  {status} {fetch_url}")

if __name__ == '__main__':
    main()