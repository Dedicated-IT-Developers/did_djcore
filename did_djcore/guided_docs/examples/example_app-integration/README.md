# example_app integration example

Copy `.env.example` to the project’s untracked `.env` and set deployment secrets there. The generic package owns shared Django settings; example_app-specific storage, apps, URL configuration, and private media handling remain in the example_app settings module.

The sample intentionally omits `example_app_PRIVATE_MEDIA_ROOT` from package variables because it is specific to the application. Keep private uploaded files outside the public `MEDIA_ROOT`, as enforced by the example_app project settings.

The package rejects global `unsafe-eval` and `data:` in `connect-src`. For WebAssembly, use Django’s `wasm-unsafe-eval` support; for a single page, apply a route-specific policy with Django’s `csp_override` while retaining the package baseline elsewhere.

For a WebAssembly page, keep its exception on that view. Django’s `csp_override` replaces the global policy for that response, so explicitly carry forward the required baseline directives:

```python
from django.utils.csp import CSP
from django.views.decorators.csp import csp_override

@csp_override({
    "default-src": [CSP.SELF],
    "base-uri": [CSP.SELF],
    "object-src": [CSP.NONE],
    "frame-ancestors": [CSP.NONE],
    "form-action": [CSP.SELF],
    "img-src": [CSP.SELF, "data:", "blob:"],
    "font-src": [CSP.SELF],
    "connect-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE, "https://docs.example.com", CSP.WASM_UNSAFE_EVAL],
    "style-src": [CSP.SELF, CSP.NONCE],
})
def background_remover(request):
    ...
```

Add only the exact model/API origins the page actually contacts. `wasm-unsafe-eval` allows WebAssembly compilation without enabling JavaScript `eval()`.
