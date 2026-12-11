METHODS = {"get", "post", "put", "patch", "delete"}


def _schema(client):
    return client.get("/openapi.json").json()


def _operations(schema):
    for path, item in schema["paths"].items():
        for method, operation in item.items():
            if method in METHODS:
                yield path, method, operation


def test_the_api_is_described(client):
    assert "Workbase" in _schema(client)["info"]["description"]


def test_every_endpoint_has_a_tag(client):
    for path, method, operation in _operations(_schema(client)):
        assert operation.get("tags"), f"{method.upper()} {path} has no tag"


def test_every_tag_in_use_is_documented(client):
    schema = _schema(client)
    documented = {tag["name"] for tag in schema["tags"]}
    used = {tag for _, _, operation in _operations(schema) for tag in operation["tags"]}
    assert used <= documented


def test_the_422_docs_match_the_real_error_format(client):
    error = _schema(client)["components"]["schemas"]["HTTPValidationError"]
    assert list(error["properties"]) == ["error"]


def test_registration_has_an_example(client):
    user_create = _schema(client)["components"]["schemas"]["UserCreate"]
    assert user_create["examples"][0]["email"] == "ana@example.com"
