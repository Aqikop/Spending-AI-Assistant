from fastapi.routing import APIRoute

from app.api.routes import router


def test_router_has_eighteen_routes() -> None:
    assert len(router.routes) == 18
    paths = {r.path for r in router.routes if isinstance(r, APIRoute)}
    assert {"/merchants", "/mcc"} <= paths


def test_profile_has_get_and_put() -> None:
    methods = {
        m for r in router.routes if isinstance(r, APIRoute) and r.path == "/profile" for m in r.methods or ()
    }
    assert methods == {"GET", "PUT"}
