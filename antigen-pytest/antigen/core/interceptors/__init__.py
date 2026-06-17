"""HTTP client interceptors (capture during baseline, serve mutated bodies during replay)."""

from .http_interceptor import RequestsInterceptor

__all__ = ["RequestsInterceptor"]
