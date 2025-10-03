"""
HTTP client interception for fault simulation.
Adapter pattern for different HTTP libraries.
"""

import json
from typing import Any, Dict, Optional
from abc import ABC, abstractmethod

from ..runner.context import TestContextManager, HTTPRequest, HTTPResponse


class HTTPClientAdapter(ABC):
    """Abstract base class for HTTP client adapters"""
    
    @abstractmethod
    def patch(self) -> None:
        """Patch the HTTP client to enable interception"""
        pass
    
    @abstractmethod
    def unpatch(self) -> None:
        """Restore original HTTP client behavior"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the HTTP client library is available"""
        pass


class RequestsAdapter(HTTPClientAdapter):
    """Adapter for the requests library"""
    
    def __init__(self):
        self._original_request = None
        self._patched = False
    
    def is_available(self) -> bool:
        """Check if requests library is available"""
        try:
            import requests
            return True
        except ImportError:
            return False
    
    def patch(self) -> None:
        """Patch requests library to intercept HTTP calls"""
        if self._patched or not self.is_available():
            return
            
        try:
            import requests
            from requests.adapters import HTTPAdapter
            from requests.sessions import Session
            
            # Store original method
            self._original_request = Session.request
            
            # Create patched method
            def patched_request(session_self, method, url, **kwargs):
                context = TestContextManager.get_context()
                
                # If no context, proceed normally
                if context is None:
                    return self._original_request(session_self, method, url, **kwargs)
                
                # Capture request details
                request_body = self._extract_request_body(kwargs)
                request_headers = kwargs.get('headers', {})
                
                http_request = HTTPRequest(
                    method=method.upper(),
                    url=url,
                    headers=dict(request_headers) if request_headers else {},
                    body=request_body
                )
                
                # On first run, capture original request
                if context.is_original_run():
                    context.set_original_request(http_request)
                    print(f"[Metatest] Captured original request: {method.upper()} {url}")
                
                # Execute the actual HTTP request
                response = self._original_request(session_self, method, url, **kwargs)
                
                # Handle response interception
                if context.is_original_run():
                    # Capture original response
                    http_response = self._extract_response(response)
                    context.set_original_response(http_response)
                    print(f"[Metatest] Captured original response: {response.status_code}")
                    
                elif context.is_simulation_run and context.simulated_response:
                    # Inject simulated response
                    simulated_response = context.simulated_response
                    response = self._create_mock_response(response, simulated_response)
                    print(f"[Metatest] Injected simulated fault response for field: {context.current_field}")
                
                return response
            
            # Apply patch
            Session.request = patched_request
            self._patched = True
            print("[Metatest] Successfully patched requests library")
            
        except Exception as e:
            print(f"[Metatest] Failed to patch requests library: {e}")
    
    def unpatch(self) -> None:
        """Restore original requests behavior"""
        if not self._patched or not self._original_request:
            return
            
        try:
            import requests
            from requests.sessions import Session
            
            Session.request = self._original_request
            self._patched = False
            print("[Metatest] Unpatched requests library")
            
        except Exception as e:
            print(f"[Metatest] Failed to unpatch requests library: {e}")
    
    def _extract_request_body(self, kwargs: Dict[str, Any]) -> Optional[str]:
        """Extract request body from kwargs"""
        # Handle JSON data
        json_data = kwargs.get('json')
        if json_data is not None:
            return json.dumps(json_data)
        
        # Handle raw data
        data = kwargs.get('data')
        if data is not None:
            if isinstance(data, (str, bytes)):
                return str(data)
            elif isinstance(data, dict):
                # Form data
                return '&'.join(f"{k}={v}" for k, v in data.items())
        
        return None
    
    def _extract_response(self, response) -> HTTPResponse:
        """Extract HTTPResponse from requests.Response"""
        try:
            # Try to get response text
            body = response.text
        except Exception:
            body = ""
        
        return HTTPResponse(
            status_code=response.status_code,
            headers=dict(response.headers),
            body=body
        )
    
    def _create_mock_response(self, original_response, simulated_response: HTTPResponse):
        """Create a mock response object with simulated data"""
        try:
            import requests
            from unittest.mock import Mock
            
            # Create a mock response that behaves like requests.Response
            mock_response = Mock(spec=requests.Response)
            mock_response.status_code = simulated_response.status_code
            mock_response.headers = simulated_response.headers
            mock_response.text = simulated_response.body
            mock_response.content = simulated_response.body.encode('utf-8')
            
            # Mock JSON method
            def mock_json():
                try:
                    return json.loads(simulated_response.body)
                except json.JSONDecodeError:
                    return {}
            
            mock_response.json = mock_json
            mock_response.ok = 200 <= simulated_response.status_code < 300
            mock_response.reason = original_response.reason
            mock_response.url = original_response.url
            mock_response.request = original_response.request
            
            return mock_response
            
        except Exception as e:
            print(f"[Metatest] Failed to create mock response: {e}")
            return original_response


class HTTPInterceptor:
    """Main HTTP interceptor that manages different client adapters"""
    
    def __init__(self):
        self.adapters = [
            RequestsAdapter(),
            # Future: HttpxAdapter(), AiohttpAdapter(), etc.
        ]
        self.active_adapters = []
    
    def start(self) -> None:
        """Start HTTP interception for all available clients"""
        for adapter in self.adapters:
            if adapter.is_available():
                try:
                    adapter.patch()
                    self.active_adapters.append(adapter)
                except Exception as e:
                    print(f"[Metatest] Failed to start adapter {type(adapter).__name__}: {e}")
    
    def stop(self) -> None:
        """Stop HTTP interception for all active clients"""
        for adapter in self.active_adapters:
            try:
                adapter.unpatch()
            except Exception as e:
                print(f"[Metatest] Failed to stop adapter {type(adapter).__name__}: {e}")
        
        self.active_adapters.clear()
    
    def is_active(self) -> bool:
        """Check if any HTTP interception is active"""
        return len(self.active_adapters) > 0