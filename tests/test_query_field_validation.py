import pytest

from app.api import crud
from app.main import settings

ROUTE = "/subjects"


@pytest.mark.parametrize(
    "valid_min_age, valid_max_age",
    [(30.5, 60), (23, 23)],
)
def test_query_valid_age_range(
    test_app,
    mock_successful_post_subjects,
    valid_min_age,
    valid_max_age,
    monkeypatch,
    disable_auth,
):
    """Given a valid age range, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={"min_age": valid_min_age, "max_age": valid_max_age},
    )
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize(
    "age_keyval",
    [{"min_age": 20.75}, {"max_age": 50}],
)
def test_query_valid_age_single_bound(
    test_app,
    mock_successful_post_subjects,
    age_keyval,
    monkeypatch,
    disable_auth,
):
    """Given only a valid lower/upper age bound, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(url=ROUTE, json=age_keyval)
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "invalid_min_age, invalid_max_age",
    [
        ("forty", "fifty"),
        (33, 21),
        (-42.5, -40),
        (90, 1000000),
    ],
)
def test_query_invalid_age(
    test_app,
    mock_post_subjects,
    invalid_min_age,
    invalid_max_age,
    monkeypatch,
    disable_auth,
):
    """Given an invalid age range, returns a 422 status code."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={
            "min_age": invalid_min_age,
            "max_age": invalid_max_age,
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "valid_sex",
    ["snomed:248153007", "snomed:248152002", "snomed:32570681000036106"],
)
def test_query_valid_sex(
    test_app,
    mock_vocab,
    mock_context,
    mock_successful_post_subjects,
    valid_sex,
    monkeypatch,
    disable_auth,
):
    """Given a valid sex string, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(url=ROUTE, json={"sex": valid_sex})
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "invalid_sex",
    [
        "apple",
        "snomed:248153007;(^snomed:35489007)/",
    ],
)
def test_query_invalid_sex(
    test_app,
    mock_vocab,
    mock_context,
    mock_post_subjects,
    monkeypatch,
    disable_auth,
    invalid_sex,
):
    """Given an invalid sex string, returns a 422 status code."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(url=ROUTE, json={"sex": invalid_sex})
    assert response.status_code == 422


@pytest.mark.parametrize(
    "valid_diagnosis", ["snomed:35489007", "snomed:49049000", "ncit:C94342"]
)
def test_query_valid_diagnosis(
    test_app,
    mock_vocab,
    mock_context,
    mock_successful_post_subjects,
    valid_diagnosis,
    monkeypatch,
    disable_auth,
):
    """Given a valid diagnosis, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(url=ROUTE, json={"diagnosis": [valid_diagnosis]})
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "invalid_diagnosis",
    [
        "snomed:35489007;(^snomed:248153007)/",
        "snomed:35489007:",
        "apple",
        ":123456",
    ],
)
def test_query_invalid_diagnosis(
    test_app,
    mock_vocab,
    mock_context,
    mock_post_subjects,
    invalid_diagnosis,
    monkeypatch,
    disable_auth,
):
    """Given an invalid diagnosis, returns a 422 status code."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"diagnosis": [invalid_diagnosis]}
    )
    assert response.status_code == 422


# NOTE: Stacked parametrization is a feature of pytest: all combinations of the parameters are tested.
@pytest.mark.parametrize(
    "session_param",
    ["min_num_phenotypic_sessions", "min_num_imaging_sessions"],
)
@pytest.mark.parametrize("valid_min_num_sessions", [0, 1, 2, 4, 7])
def test_query_valid_min_num_sessions(
    test_app,
    mock_successful_post_subjects,
    session_param,
    valid_min_num_sessions,
    monkeypatch,
    disable_auth,
):
    """Given a valid minimum number of imaging sessions, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={session_param: valid_min_num_sessions},
    )
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "session_param",
    ["min_num_phenotypic_sessions", "min_num_imaging_sessions"],
)
@pytest.mark.parametrize("invalid_min_num_sessions", [-3, 2.5, "apple"])
def test_query_invalid_min_num_sessions(
    test_app,
    mock_post_subjects,
    session_param,
    invalid_min_num_sessions,
    monkeypatch,
    disable_auth,
):
    """Given an invalid minimum number of imaging sessions, returns a 422 status code."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={session_param: invalid_min_num_sessions},
    )
    assert response.status_code == 422


def test_query_valid_assessment(
    test_app,
    mock_vocab,
    mock_context,
    mock_successful_post_subjects,
    monkeypatch,
    disable_auth,
):
    """Given a valid assessment, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"assessment": ["snomed:1284852002"]}
    )
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "invalid_assessment",
    [
        "cogAtlas:1234?",
        "cogAtlas-1234",
        "snomed:123456;(^snomed:35489007)/",
    ],
)
def test_query_invalid_assessment(
    test_app,
    mock_vocab,
    mock_context,
    mock_post_subjects,
    invalid_assessment,
    monkeypatch,
    disable_auth,
):
    """Given an invalid assessment, returns a 422 status code."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"assessment": [invalid_assessment]}
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "valid_available_image_modal",
    [
        "nidm:DiffusionWeighted",
        "nidm:Electroencephalography",
        "nidm:FlowWeighted",
        "nidm:T1Weighted",
        "nidm:T2Weighted",
    ],
)
def test_query_valid_recognized_image_modal(
    test_app,
    mock_vocab,
    mock_context,
    mock_successful_post_subjects,
    valid_available_image_modal,
    monkeypatch,
    disable_auth,
):
    """Given a valid and available image modality, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"image_modal": [valid_available_image_modal]}
    )
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [[]], indirect=True)
@pytest.mark.parametrize(
    "valid_unrecognized_image_modal",
    ["nidm:Flair", "nidm:OtherModality"],
)
def test_query_valid_unrecognized_image_modal(
    test_app,
    mock_vocab,
    mock_context,
    valid_unrecognized_image_modal,
    mock_post_subjects,
    monkeypatch,
    disable_auth,
):
    """
    Given an image modality term with a valid prefix but an unrecognized term ID,
    returns a 200 status code and an empty list of results.
    """

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={"image_modal": [valid_unrecognized_image_modal]},
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "invalid_image_modal",
    [
        "apple",
        "some?thing:cool",
        "nidm:T1Weighted;(^snomed:35489007)/",
    ],
)
def test_query_invalid_image_modal(
    test_app,
    mock_vocab,
    mock_context,
    mock_post_subjects,
    invalid_image_modal,
    monkeypatch,
    disable_auth,
):
    """Given an invalid image modality, returns a 422 status code."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"image_modal": [invalid_image_modal]}
    )
    assert response.status_code == 422


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "undefined_prefix_image_modal",
    ["dbo:abstract", "sex:apple", "something:cool"],
)
def test_query_undefined_prefix_image_modal(
    test_app,
    mock_vocab,
    mock_context,
    undefined_prefix_image_modal,
    mock_post_subjects,
    monkeypatch,
    disable_auth,
):
    """Given a valid and undefined prefix image modality, returns an informative 422 error."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"image_modal": [undefined_prefix_image_modal]}
    )
    assert response.status_code == 422
    assert "not a recognized standardized term" in response.json()["detail"]


@pytest.mark.parametrize("valid_pipeline_version", ["7.3.2", "6.0.1"])
def test_query_valid_pipeline_version(
    test_app,
    mock_vocab,
    mock_context,
    mock_successful_post_subjects,
    monkeypatch,
    disable_auth,
    valid_pipeline_version,
):
    """Given a valid pipeline version, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={
            "pipeline": [
                {"name": "np:freesurfer", "version": valid_pipeline_version}
            ]
        },
    )
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize("invalid_pipeline_version", ["latest", "7.2", "23"])
def test_query_invalid_pipeline_version(
    test_app,
    mock_post_subjects,
    monkeypatch,
    disable_auth,
    invalid_pipeline_version,
):
    """
    Given a pipeline version that does not match the expected format X.X.X,
    returns a 422 status code.

    TODO: Revisit if the current regex is too strict. See VERSION_REGEX in app/api/models.py.
    """

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={
            "pipeline": [
                {"name": "np:freesurfer", "version": invalid_pipeline_version}
            ]
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "valid_pipeline_name", ["np:fmriprep", "np:freesurfer"]
)
def test_query_valid_pipeline_name(
    test_app,
    mock_vocab,
    mock_context,
    mock_successful_post_subjects,
    monkeypatch,
    disable_auth,
    valid_pipeline_name,
):
    """Given a valid pipeline name, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"pipeline": [{"name": valid_pipeline_name}]}
    )
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "invalid_pipeline_name",
    [
        "np:coolpipeline;(^snomed:248153007)/",
        "apple",
        "some?thing:cool",
    ],
)
def test_query_invalid_pipeline_name(
    test_app,
    mock_post_subjects,
    monkeypatch,
    disable_auth,
    invalid_pipeline_name,
):
    """Given an invalid pipeline name, returns a 422 status code."""

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={"pipeline": [{"name": invalid_pipeline_name}]},
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "valid_pipeline",
    [
        {"name": "np:fmriprep", "version": "23.1.3"},
        {"name": "np:freesurfer", "version": "7.3.2"},
    ],
)
def test_query_valid_pipeline_name_version(
    test_app,
    mock_vocab,
    mock_context,
    mock_successful_post_subjects,
    monkeypatch,
    disable_auth,
    valid_pipeline,
):
    """Given a valid pipeline name and version, returns a 200 status code and a non-empty list of results."""

    monkeypatch.setattr(crud, "post_subjects", mock_successful_post_subjects)
    response = test_app.post(
        url=ROUTE,
        json={"pipeline": [valid_pipeline]},
    )
    assert response.status_code == 200
    assert response.json() != []


@pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
@pytest.mark.parametrize(
    "unrecognized_pipeline",
    [
        {"name": "np:fmriprep", "version": "v2.0.1"},
        {"name": "np:freesurfer", "version": "8.7.0-rc"},
        {"name": "np:unknownpipeline", "version": "1.0.0"},
        {"name": "np:unknownpipeline"},
    ],
)
def test_query_unrecognized_pipeline(
    test_app,
    mock_vocab,
    mock_context,
    mock_post_subjects,
    unrecognized_pipeline,
    monkeypatch,
    disable_auth,
):
    """
    Given a pipeline not recognized by the pipeline catalog, returns a 200 status code and an empty list of results.
    """

    monkeypatch.setattr(crud, "post_subjects", mock_post_subjects)
    response = test_app.post(
        url=ROUTE, json={"pipeline": [unrecognized_pipeline]}
    )
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.integration
def test_query_with_both_recognized_and_unrecognized_terms_returns_no_results(
    test_app,
    monkeypatch,
    disable_auth,
    set_graph_url_vars_for_integration_tests,
    caplog,
):
    """
    Test that when a cohort query specifies both recognized and unrecognized terms as filters,
    no results are returned even if the recognized filter terms match at least one subject in the graph.
    """
    expected_log_msg = [
        "Query contains terms that are not defined",
        "snomed:unknownassessment",
        "np:unknownpipeline",
    ]
    # We don't expect valid and recognized filters to be flagged in the logs
    terms_not_expected_in_log = [
        "snomed:859351000000102",
        "np:fmriprep",
        "23.1.3",
    ]

    monkeypatch.setattr(settings, "return_agg", False)

    # The recognized values in this query match at least one subject-session in the
    # Neurobagel example dataset (sub-01, ses-01).
    # Since the query also contains unrecognized values, it should still return no results.
    with test_app:
        response = test_app.post(
            url=ROUTE,
            json={
                "assessment": [
                    "snomed:859351000000102",
                    "snomed:unknownassessment",
                ],
                "pipeline": [
                    {"name": "np:fmriprep", "version": "23.1.3"},
                    {"name": "np:unknownpipeline"},
                ],
            },
        )

    assert response.status_code == 200
    assert response.json() == []
    for expected_substr in expected_log_msg:
        assert expected_substr in caplog.text
    for not_expected_term in terms_not_expected_in_log:
        assert not_expected_term not in caplog.text
