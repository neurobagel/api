import pytest

from app.api import crud

BASE_ROUTE = "/pipelines"


def test_get_pipeline_versions_response_for_valid_pipeline(
    test_app, mock_vocab, mock_context, monkeypatch
):
    """
    Given a request to /pipelines/{pipeline_term}/versions with a valid pipeline name,
    returns a dict where the key is the pipeline resource and the value is a list of pipeline versions.
    """

    async def mock_post_query_to_graph(query, timeout=5.0):
        return [
            {"pipeline_version": "23.1.3"},
            {"pipeline_version": "20.2.7"},
        ]

    monkeypatch.setattr(crud, "post_query_to_graph", mock_post_query_to_graph)

    response = test_app.get(f"{BASE_ROUTE}/np:fmriprep/versions")
    assert response.status_code == 200
    assert response.json() == {"np:fmriprep": ["23.1.3", "20.2.7"]}


@pytest.mark.parametrize(
    "invalid_pipeline_term",
    ["otherprefix:pipeline", "invalidpipeline", "fmriprep"],
)
def test_get_pipeline_versions_response_for_invalid_pipeline(
    test_app, mock_vocab, mock_context, monkeypatch, invalid_pipeline_term
):
    """
    Given a request to /pipelines/{pipeline_term}/versions with an invalid pipeline term,
    returns a 422 (bad input) error.
    """

    async def mock_post_query_to_graph(query, timeout=5.0):
        return None

    monkeypatch.setattr(crud, "post_query_to_graph", mock_post_query_to_graph)

    response = test_app.get(f"{BASE_ROUTE}/{invalid_pipeline_term}/versions")
    assert response.status_code == 422


def test_get_versions_response_for_unrecognized_pipeline(
    test_app, mock_vocab, mock_context, monkeypatch, caplog
):
    """
    Given a request to /pipelines/{pipeline_term}/versions with a pipeline term ID that is not recognized,
    returns an empty list of versions for that pipeline.
    """
    pipeline_term = "np:unknownpipeline"

    async def mock_post_query_to_graph(query, timeout=5.0):
        return None

    monkeypatch.setattr(crud, "post_query_to_graph", mock_post_query_to_graph)

    response = test_app.get(f"{BASE_ROUTE}/{pipeline_term}/versions")

    assert response.status_code == 200
    assert response.json() == {pipeline_term: []}
    assert f"Pipeline term not recognized: {pipeline_term}" in caplog.text
