

#

The Python fault simulation library is working with existing tests without any code changes required.

#

##
- Used existing `config.yml` (no changes needed)
- Used existing `tests/` folder (no changes needed)
- **NO CODE CHANGES REQUIRED** in test files

##
```
[Metatest] Captured original request: GET http://localhost:8089/api/v1/payments/pay_...
[Metatest] Captured original response: 200
[Metatest] Captured HTTP traffic for: /api/v1/payments/pay_...
```

##
- **Found 31 fields** for fault injection in the API response
- **115 total fault simulations** executed
- **5 fault types** tested: null_field, missing_field, empty_string, empty_list, invalid_value

##
From the generated report:
- **15 faults caught** by tests (good assertions!) 
- **100 faults missed** (weak assertions that need improvement)
- **13% detection rate** - shows which tests need stronger assertions

##
Generated detailed JSON report at `./reports/simulator-report.json` with:
- Metadata with statistics
- Per-endpoint, per-field, per-fault results
- Exact error messages for caught faults

#

##
```json
{
  "id": {
    "null_field": [{
      "test": "test_get_payment",
      "caught": true,
      "error": "check payment id field\nassert None == 'pay_1Nz3Q82eZvKYlo2C9EbE7PKr'"
    }],
    "missing_field": [{
      "test": "test_get_payment", 
      "caught": true,
      "error": "'id'"
    }]
  }
}
```

##
```json
{
  "object": {
    "null_field": [{
      "test": "test_get_payment",
      "caught": false,
      "error": null
    }]
  }
}
```

#

##
```bash
pip install metatest-python
```

##
```bash

metatest init


metatest pytest tests/
metatest pytest tests/test_payment.py
metatest python -m unittest tests/


cat reports/simulator-report.json
```

##
```python
import metatest


metatest.enable('config.yml')





metatest.disable()
```

#
```yaml
faults:
  null_field: { enabled: true }
  missing_field: { enabled: true }
  empty_string: { enabled: true }
  empty_list: { enabled: true }
  invalid_value: { enabled: true }

endpoints:
  exclude: ['*/demo*']
tests:
  exclude: ['*demo*']

report:
  format: json
  output_path: "./reports/simulator-report.json"
```

#

 **Framework Agnostic**: Works with pytest, unittest  
 **HTTP Client Support**: Supports requests library (extensible to others)  
 **Thread-Safe**: Proper context management  
 **Configurable**: YAML-based fault configuration  
 **Detailed Reporting**: Comprehensive JSON reports  
 **Real-Time Logging**: Shows fault injection in real-time  
 **No Code Changes**: Completely plug-and-play  

#

The 13% detection rate reveals that most of your API tests have **weak assertions**:
- Tests only check `status_code == 200` 
- Missing field existence checks
- No type validation
- No value validation for non-critical fields

**Recommendation**: Strengthen assertions in tests that missed faults to improve API contract validation.

#

1. **Enhance HTTP Client Support**: Add httpx, aiohttp adapters
2. **Add More Fault Types**: Status code changes, delays, etc.
3. **Performance Optimization**: Parallel execution, response caching
4. **CLI Polish**: Better argument parsing, progress indicators

---

** RESULT: Metatest Python successfully implemented and working!**