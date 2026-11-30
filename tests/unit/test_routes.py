from app.api.routes import router


def test_router_has_sixteen_routes() -> None:
    assert len(router.routes) == 16


def test_profile_has_get_and_put() -> None:
    methods = {m for r in router.routes if r.path == "/profile" for m in r.methods}
    assert methods == {"GET", "PUT"}