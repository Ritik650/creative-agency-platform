import os
import sys
import json
import inspect
import pytest
import ast
import traceback
from pathlib import Path
from fastapi.testclient import TestClient
from typing import Dict, Any, List

# Target folder for reports
REPORTS_DIR = Path("test_reports")
REPORTS_DIR.mkdir(exist_ok=True)

class TestCapturePlugin:
    def __init__(self):
        self.results = {}
        self.current_test = None
        self.captured_requests = []

    def pytest_runtest_setup(self, item):
        self.current_test = item.nodeid
        self.captured_requests = []

    def pytest_runtest_makereport(self, item, call):
        if call.when == "call":
            outcome = "Success" if not call.excinfo else "Failure"

            # Extract docstring/summary
            doc = item.obj.__doc__ or "No summary provided."
            summary = doc.split("\n")[0].strip()

            # Extract source code
            source = inspect.getsource(item.obj)

            # Get captured request/response
            req_res = self.captured_requests[-1] if self.captured_requests else {}

            # Extract expected output from AST if possible
            expected = self._parse_expected_from_source(source)

            # If test succeeded, use actual response as expected output
            # This ensures expected shows the full response structure that the API should return
            if outcome == "Success" and req_res.get("response"):
                actual_response = req_res["response"]
                expected["status"] = str(actual_response.get("status", "200"))
                if actual_response.get("json"):
                    expected["json"] = actual_response["json"]

            self.results[item.nodeid] = {
                "name": item.name,
                "summary": summary,
                "nodeid": item.nodeid,
                "file": str(item.fspath),
                "outcome": outcome,
                "source": source,
                "request": req_res.get("request", {}),
                "response": req_res.get("response", {}),
                "expected": expected,
                "error": str(call.excinfo.value) if call.excinfo else None
            }





    def _parse_expected_from_source(self, source: str) -> Dict[str, Any]:
        """Tries to find assertions in the code to guess the expected output."""
        expected = {"status": "200", "json": {}}
        try:
            # Clean source
            lines = source.splitlines()
            if lines:
                indent = len(lines[0]) - len(lines[0].lstrip())
                source = "\n".join(l[indent:] for l in lines)

            tree = ast.parse(source)
            # tracked_vars maps variable name to its "path" from response root.
            # e.g., {'data': [], 'brief': ['brief']} means data is the root, brief is root['brief']
            tracked_vars = {"data": [], "json": [], "resp": [], "response": [], "results": [], "output": []}

            # Initial manual expansion for common domain objects in this repo
            tracked_vars.update({"brief": ["brief"], "ver": ["version"], "version": ["version"], "client": [], "user": ["user"]})

            # First pass: Track variables
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            vname = target.id
                            val = node.value
                            if self._is_json_call(val):
                                tracked_vars[vname] = []
                            elif isinstance(val, ast.Subscript):
                                base_name = self._get_base_name(val)
                                if base_name in tracked_vars:
                                    key = self._get_value_from_node(val.slice)
                                    if key != "Unknown":
                                        tracked_vars[vname] = tracked_vars[base_name] + [str(key)]
                            elif isinstance(val, ast.Call):
                                # Heuristic: if it returns something named like get/create/update, it might be a response
                                fname = self._get_base_name(val)
                                if any(x in str(fname).lower() for x in ["get", "post", "create", "update", "brief", "details"]):
                                    tracked_vars[vname] = []

                if isinstance(node, ast.Assert):
                    test = node.test

                    # Handle comparisons: ==, is, in, etc.
                    if isinstance(test, ast.Compare):
                        left = test.left
                        ops = test.ops
                        right = test.comparators[0]
                        if len(ops) == 1:
                            op = ops[0]
                            # Equality
                            if isinstance(op, ast.Eq):
                                if self._is_status_code_check(test):
                                    expected["status"] = str(self._get_value_from_node(right))
                                else:
                                    path = self._get_key_path(left, tracked_vars)
                                    if path is not None:
                                        self._set_nested(expected["json"], path, self._get_value_from_node(right))
                            # Identity
                            elif isinstance(op, (ast.Is, ast.IsNot)):
                                path = self._get_key_path(left, tracked_vars)
                                if path is not None:
                                    val = self._get_value_from_node(right)
                                    marker = f"IS_{val}" if isinstance(op, ast.Is) else f"IS_NOT_{val}"
                                    self._set_nested(expected["json"], path, marker)
                            # Membership
                            elif isinstance(op, (ast.In, ast.NotIn)):
                                path = self._get_key_path(right, tracked_vars)
                                if path is not None:
                                    key = self._get_value_from_node(left)
                                    if isinstance(key, str):
                                        marker = "PRESENT" if isinstance(op, ast.In) else "ABSENT"
                                        self._set_nested(expected["json"], path + [key], marker)

                    # Simple truthiness
                    elif isinstance(test, (ast.Subscript, ast.Name, ast.Attribute)):
                        path = self._get_key_path(test, tracked_vars)
                        if path is not None:
                            self._set_nested(expected["json"], path, "TRUE")

                    # Method calls like len() or items()
                    elif isinstance(test, ast.Call):
                        if isinstance(test.func, ast.Name) and test.func.id == 'len' and test.args:
                            path = self._get_key_path(test.args[0], tracked_vars)
                            if path is not None:
                                self._set_nested(expected["json"], path, "NON-EMPTY")

        except Exception:
            pass
        return expected

    def _get_base_name(self, node):
        if isinstance(node, ast.Name): return node.id
        if isinstance(node, ast.Subscript): return self._get_base_name(node.value)
        if isinstance(node, ast.Attribute): return self._get_base_name(node.value)
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute): return self._get_base_name(node.func.value)
            if isinstance(node.func, ast.Name): return node.func.id
        return None

    def _get_key_path(self, node, tracked_vars: Dict[str, List[str]]) -> List[str]:
        if isinstance(node, ast.Name):
            return tracked_vars.get(node.id)
        if isinstance(node, ast.Subscript):
            base_path = self._get_key_path(node.value, tracked_vars)
            if base_path is None: return None
            key = self._get_value_from_node(node.slice)
            if key == "Unknown": return None
            return base_path + [str(key)]
        if isinstance(node, ast.Attribute):
            base_path = self._get_key_path(node.value, tracked_vars)
            if base_path is None: return None
            return base_path + [node.attr]
        if self._is_json_call(node):
            return self._get_key_path(node.func.value, tracked_vars)
        return None

    def _set_nested(self, d, path, value):
        if not path: return
        for key in path[:-1]:
            if not isinstance(d.get(key), dict):
                d[key] = {}
            d = d[key]
        d[path[-1]] = value

    def _is_json_call(self, node):
        return isinstance(node, ast.Call) and \
               isinstance(node.func, ast.Attribute) and \
               node.func.attr == 'json'

    def _is_status_code_check(self, node):
        if isinstance(node, ast.Compare) and isinstance(node.left, ast.Attribute):
            return node.left.attr == 'status_code'
        return False

    def _get_value_from_node(self, node):
        if hasattr(ast, 'Index') and isinstance(node, ast.Index):
            node = node.value
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, (ast.Str, ast.Num)):
            return getattr(node, 's', getattr(node, 'n', "Unknown"))
        if hasattr(ast, 'NameConstant') and isinstance(node, ast.NameConstant):
            return node.value
        if isinstance(node, ast.Dict):
            try:
                return {str(self._get_value_from_node(k)): self._get_value_from_node(v) 
                        for k, v in zip(node.keys, node.values)}
            except: return {}
        if isinstance(node, ast.List):
            return [self._get_value_from_node(x) for x in node.elts]
        return "Unknown"

# We need to monkeypatch TestClient before tests run
original_request = TestClient.request

BASE_URL = "http://127.0.0.1:8000"

def patched_request(self, method, url, **kwargs):
    # Standardize headers and params to avoid NoneType errors
    headers = kwargs.get("headers") or {}
    params = kwargs.get("params") or {}
    json_data = kwargs.get("json")

    # Prepare capture
    full_url = f"{BASE_URL}{url}" if url.startswith("/") else url
    request_info = {
        "method": method,
        "url": full_url,
        "json": json_data,
        "params": params,
        "headers": {k: v for k, v in headers.items() if str(k).lower() != "cookie"}
    }
    
    response = original_request(self, method, url, **kwargs)
    
    response_info = {
        "status": response.status_code,
        "json": None
    }
    try:
        response_info["json"] = response.json()
    except:
        response_info["text"] = response.text

    # Store in plugin
    if hasattr(pytest, "_capture_plugin"):
        plugin = getattr(pytest, "_capture_plugin")
        plugin.captured_requests.append({
            "request": request_info,
            "response": response_info
        })
    
    return response

TestClient.request = patched_request








def create_premium_snippet(source_code, output_path):
    import PIL.Image as Image
    from pygments import highlight
    from pygments.lexers import PythonLexer
    from pygments.formatters import ImageFormatter
    from pygments.styles import get_style_by_name

    # Using 'native' as requested by user
    try:
        style = get_style_by_name('native')
    except:
        style = get_style_by_name('monokai')
        
    formatter = ImageFormatter(
        style=style,
        line_numbers=False,
        font_name='Consolas',
        font_size=30,
        line_pad=14,
        image_pad=40
    )
    
    with open(output_path, 'wb') as f:
        highlight(source_code, PythonLexer(), formatter, f)

def generate_markdown(result, output_path):
    req = result.get('request') or {}
    res = result.get('response') or {}
    expected = result.get('expected') or {}
    
    # Headers handle
    headers = req.get('headers', {})
    params = req.get('params', {})
    json_in = req.get('json', {})

    # Format inputs
    inputs_list = [f"- Request Method: {req.get('method', 'N/A')}"]
    if json_in:
        inputs_list.append(f"- JSON: {json.dumps(json_in)}")
    if params:
        inputs_list.append(f"- URL Params: {json.dumps(params)}")
    if headers:
        for k, v in headers.items():
            inputs_list.append(f"- Header: {k}: {v}")
    
    inputs_str = "\n".join(inputs_list)

    # Format Output
    expected_status = expected.get('status', '200')
    expected_json = json.dumps(expected.get('json'), indent=2) if expected.get('json') else "{}"
    
    actual_status = res.get('status', 'N/A')
    actual_json = json.dumps(res.get('json'), indent=2) if res.get('json') else (res.get('text', '{}'))

    title = result['summary']
    source_code = result['source']
    
    # Generate premium image
    image_tag = ""
    try:
        images_dir = output_path.parent / "images"
        images_dir.mkdir(exist_ok=True)
        
        image_filename = f"{output_path.stem}.png"
        image_path = images_dir / image_filename
        
        create_premium_snippet(source_code, image_path)
        
        # Link image relatively (it's in the same folder's images/ subfolder)
        image_tag = f"![Test Code Snippet](images/{image_filename})\n\n"
    except Exception as e:
        print(f"Warning: Could not generate code image for {output_path.stem}: {e}")

    md = f"""#### {title}

**Page being tested:** {req.get('url', 'N/A')}

**Inputs:**
{inputs_str}

**Expected Output:**
- HTTP Status Code: {expected_status}
- JSON: {expected_json}

**Actual Output:**
- HTTP Status Code: {actual_status}
- JSON: {actual_json}

**Result:** {result['outcome']}

{image_tag}```python
{source_code}
```
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Generate test reports from pytests.")
    parser.add_argument("folder", nargs="?", default="tests", help="Folder containing tests.")
    args = parser.parse_args()

    test_folder = args.folder

    import pytest
    plugin = TestCapturePlugin()
    pytest._capture_plugin = plugin
    
    print(f"Running tests in {test_folder} and generating reports...")
    # Run pytest on the specified folder
    pytest.main([test_folder, "-p", "no:warnings", "--tb=no"], plugins=[plugin])
    
    count = 0
    for nodeid, result in plugin.results.items():
        # nodeid is like 'tests/users/test_userdetails.py::test_name'
        parts = nodeid.split("::")
        file_path_str = parts[0]
        test_func_name = parts[-1]
        
        # Determine relative path from 'tests' folder to mirror structure
        try:
            rel_path = Path(file_path_str).relative_to("tests")
            # Create a folder for each test file to group its test functions
            # Structure: test_reports/users/test_userdetails/test_func_name.md
            report_folder = REPORTS_DIR / rel_path.parent / rel_path.stem
        except ValueError:
            # Fallback if not under 'tests' folder
            report_folder = REPORTS_DIR / "other"
            
        report_folder.mkdir(parents=True, exist_ok=True)
        report_path = report_folder / f"{test_func_name}.md"
        
        generate_markdown(result, report_path)
        count += 1
    
    print(f"Finished! Generated {count} reports in mirroring structure under {REPORTS_DIR}")


if __name__ == "__main__":
    main()
