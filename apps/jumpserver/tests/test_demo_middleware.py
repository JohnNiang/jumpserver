from unittest.mock import patch

from django.core.exceptions import MiddlewareNotUsed
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from jumpserver.middleware import DemoMiddleware


class DemoMiddlewareTests(SimpleTestCase):
    def setUp(self) -> None:
        self.get_response = lambda request: HttpResponse('downstream')

    def request(self, method, path):
        return getattr(RequestFactory(), method)(path)

    def test_enabled_middleware_blocks_unsafe_request(self) -> None:
        with patch.object(DemoMiddleware, 'DEMO_MODE_ENABLED', True):
            middleware = DemoMiddleware(self.get_response)

            response = middleware(self.request('post', '/api/v1/users/users/'))
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.content.decode(), 'Demo mode, only safe request accepted')

            response = middleware(self.request('get', '/api/v1/users/users/'))
            self.assertEqual(response.status_code, 200)

            response = middleware(self.request('options', '/api/v1/users/users/'))
            self.assertEqual(response.status_code, 200)

    def test_enabled_middleware_allows_login_auth_and_connection_writes(self) -> None:
        with patch.object(DemoMiddleware, 'DEMO_MODE_ENABLED', True):
            middleware = DemoMiddleware(self.get_response)

            for path in (
                '/core/auth/login/',
                '/core/auth/login/mfa/',
                '/api/v1/authentication/tokens/',
                '/api/v1/authentication/connection-token/',
                '/api/v1/users/connection-token/',
                '/api/v1/users/profile/',
                '/api/v1/terminal/sessions/',
            ):
                with self.subTest(path=path):
                    response = middleware(self.request('post', path))
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.content.decode(), 'downstream')

    def test_disabled_middleware_is_unloaded(self) -> None:
        with patch.object(DemoMiddleware, 'DEMO_MODE_ENABLED', False):
            with self.assertRaises(MiddlewareNotUsed):
                DemoMiddleware(self.get_response)
