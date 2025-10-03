# Metatest Python

Fault simulation library for API tests - Python mutation testing for REST APIs.

## Installation

### From GitHub Release
```bash
pip install https://github.com/YOUR_USERNAME/metatest-python/releases/download/v0.1.1/metatest_python-0.1.1-py3-none-any.whl
```

### From GitHub Repository
```bash
pip install git+https://github.com/YOUR_USERNAME/metatest-python.git
```

### With Personal Access Token (Private Repository)
```bash
pip install git+https://USERNAME:TOKEN@github.com/YOUR_USERNAME/metatest-python.git
```

## Usage

1. Create a `config.yml` file in your project:

```yaml
faults:
  null_field: { enabled: true }
  missing_field: { enabled: true }
  empty_string: { enabled: true }
  empty_list: { enabled: true }
  invalid_value: { enabled: true }

report:
  format: json
  output_path: "./reports/simulator-report.json"
```

2. Run with pytest:
```bash
python -m pytest --metatest tests/
```

## Features

- **Framework Integration**: Works as a pytest plugin  
- **Zero Code Changes**: Uses existing tests and config  
- **Real-time Feedback**: Shows fault injection in real-time  
- **Configurable**: YAML-based fault configuration  
- **Detailed Reports**: Comprehensive JSON reports  
- **HTTP Client Support**: Supports requests library  

## Requirements

- Python 3.8+
- pytest
- Requires `config.yml` file to run

## How It Works

1. **Intercept Test Execution**: Metatest intercepts your test execution without requiring code changes
2. **Capture HTTP Traffic**: During the original test run, HTTP requests/responses are captured
3. **Inject Faults**: For each enabled fault type, responses are mutated and tests are re-run
4. **Detect Failures**: If a test passes with a faulty response, the fault was not detected
5. **Generate Report**: Comprehensive report showing which faults were caught vs missed

## Fault Types

| Fault Type | Description | Example |
|------------|-------------|---------|
| `null_field` | Sets field values to null | `"name": "John"` → `"name": null` |
| `missing_field` | Removes fields entirely | `{"id": 1, "name": "John"}` → `{"id": 1}` |
| `empty_string` | Sets string fields to empty | `"email": "test@example.com"` → `"email": ""` |
| `empty_list` | Sets arrays to empty lists | `"items": [1, 2, 3]` → `"items": []` |
| `invalid_value` | Changes values to invalid alternatives | `"status": "active"` → `"status": "invalid_status"` |

## Configuration

### Fault Configuration

```yaml
faults:
  null_field:
    enabled: true
  missing_field:
    enabled: true
  invalid_data_type:
    enabled: false    # Disabled
  delay_injection:
    enabled: false
    delay_ms: 500     # Fault-specific settings
```

### Exclusions

```yaml
endpoints:
  exclude:
    - '*/health*'     # Exclude health check endpoints
    - '*/demo*'       # Exclude demo endpoints
    
tests:
  exclude:
    - '*integration*' # Exclude integration tests
    - 'test_demo_*'   # Exclude demo tests
```

## Example Test

Your existing tests work unchanged:

```python
import requests

def test_get_user():
    response = requests.get("http://api.example.com/users/1")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == 1
    assert data["name"] is not None  # This will catch null_field faults
    assert "email" in data           # This will catch missing_field faults
    assert data["status"] == "active"  # This will catch invalid_value faults
```

When run with Metatest:

1. Original test runs and passes 
2. Fault simulation runs:
   - `null_field` on `name`: Test fails (fault detected)
   - `missing_field` on `email`: Test fails (fault detected)  
   - `invalid_value` on `status`: Test passes ❌ (fault NOT detected)

## Report Example

```json
{
  "metadata": {
    "generated_at": "2024-01-20T10:30:00",
    "total_endpoints": 2,
    "total_fields": 8,
    "total_tests": 24,
    "caught_faults": 18,
    "missed_faults": 6,
    "detection_rate": 75.0
  },
  "results": {
    "/api/v1/users/1": {
      "name": {
        "null_field": [
          {
            "test": "test_get_user",
            "caught": true,
            "error": "AssertionError: assert None is not None"
          }
        ],
        "missing_field": [
          {
            "test": "test_get_user", 
            "caught": false,
            "error": null
          }
        ]
      }
    }
  }
}
```

## Advanced Usage

### Programmatic API

```python
import metatest

# Enable fault simulation
metatest.enable("config.yml")

# Your test code here...

# Disable and generate report
metatest.disable()
```

### Custom Fault Strategies

```python
from metatest.core.faults import FaultStrategy, fault_factory
from metatest.config import FaultType

class CustomFaultStrategy(FaultStrategy):
    def get_fault_type(self):
        return FaultType.CUSTOM_FAULT
    
    def apply(self, response_data, field_path):
        # Your custom fault logic
        pass

# Register custom strategy
fault_factory.register_strategy(CustomFaultStrategy())
```

### HTTP Client Adapters

Currently supports:
- `requests` library
- 🚧 `httpx` (planned)
- 🚧 `aiohttp` (planned)

## CLI Commands

```bash
# Initialize configuration
metatest init

# Validate configuration  
metatest validate

# Run tests with fault simulation
metatest pytest tests/
metatest python -m unittest tests/
```

## Requirements

- Python 3.8+
- requests >= 2.25.0
- pyyaml >= 5.4.0
- click >= 8.0.0

## Contributing

Contributions welcome! Please see CONTRIBUTING.md for guidelines.

## License

MIT License - see LICENSE file for details.