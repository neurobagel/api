import pytest

from app.api import sparql_models
from app.api import utility as util
from app.api.models import DatasetsQueryModel


@pytest.mark.parametrize(
    "raw_value, expected_value",
    [
        ("np:fmriprep", "np:fmriprep"),
        ("23.0.2", '"23.0.2"'),
    ],
)
def test_format_value(raw_value, expected_value):
    """Test that query field values are correctly formatted for SPARQL query triples."""
    assert sparql_models.format_value(raw_value) == expected_value


def test_get_select_variables():
    """Test that a list of variable names is correctly converted to a SPARQL SELECT variable string."""
    variables = ["dataset", "subject"]
    expected_select_string = "?dataset ?subject"
    assert (
        sparql_models.get_select_variables(variables) == expected_select_string
    )


@pytest.mark.parametrize(
    "datasets_request_body, sparql_query_statements",
    [
        (
            {},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "}",
            ],
        ),
        (
            {"min_num_imaging_sessions": 2},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "}",
                "GROUP BY ?dataset ?subject",
                "HAVING (COUNT(DISTINCT ?imaging_session) >= 2)",
            ],
        ),
        (
            {"image_modal": ["nidm:T1Weighted"]},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "    ?imaging_session nb:hasAcquisition ?acquisition1.",
                "    ?acquisition1 nb:hasContrastType nidm:T1Weighted.",
                "}",
            ],
        ),
        (
            {
                "image_modal": ["nidm:T1Weighted"],
                "pipeline": [{"name": "np:fmriprep", "version": "23.2.0"}],
                "min_num_imaging_sessions": 2,
            },
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "    ?imaging_session nb:hasAcquisition ?acquisition1.",
                "    ?acquisition1 nb:hasContrastType nidm:T1Weighted.",
                "    ?imaging_session nb:hasCompletedPipeline ?pipeline1.",
                "    ?pipeline1 nb:hasPipelineName np:fmriprep.",
                '    ?pipeline1 nb:hasPipelineVersion "23.2.0".',
                "}",
                "GROUP BY ?dataset ?subject",
                "HAVING (COUNT(DISTINCT ?imaging_session) >= 2)",
            ],
        ),
    ],
)
def test_create_imaging_sparql_query_for_datasets(
    mock_context, datasets_request_body, sparql_query_statements
):
    """
    Test that a SPARQL query string is correctly created from a POST /datasets request body
    with imaging filters.
    """
    query = DatasetsQueryModel(**datasets_request_body)
    expected_sparql_query = "\n".join(sparql_query_statements)
    assert (
        util.create_imaging_sparql_query_for_datasets(query)
        == expected_sparql_query
    )


@pytest.mark.parametrize(
    "datasets_request_body, sparql_query_statements",
    [
        (
            {"min_age": 60},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "    ?phenotypic_session nb:hasAge ?age.",
                "    FILTER (?age >= 60.0).",
                "}",
            ],
        ),
        (
            {"min_age": 60, "max_age": 80},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "    ?phenotypic_session nb:hasAge ?age.",
                "    FILTER (?age >= 60.0 && ?age <= 80.0).",
                "}",
            ],
        ),
        (
            {"min_num_phenotypic_sessions": 2},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "}",
                "GROUP BY ?dataset ?subject",
                "HAVING (COUNT(DISTINCT ?phenotypic_session) >= 2)",
            ],
        ),
        (
            {
                "min_age": 60,
                "sex": "snomed:12345",
                "diagnosis": ["snomed:23456"],
                "assessment": ["snomed:34567"],
                "min_num_phenotypic_sessions": 2,
            },
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "    ?phenotypic_session nb:hasSex snomed:12345.",
                "    ?phenotypic_session nb:hasDiagnosis snomed:23456.",
                "    ?phenotypic_session nb:hasAssessment snomed:34567.",
                "    ?phenotypic_session nb:hasAge ?age.",
                "    FILTER (?age >= 60.0).",
                "}",
                "GROUP BY ?dataset ?subject",
                "HAVING (COUNT(DISTINCT ?phenotypic_session) >= 2)",
            ],
        ),
    ],
)
def test_create_phenotypic_sparql_query_for_datasets(
    mock_context, datasets_request_body, sparql_query_statements
):
    """
    Test that a SPARQL query string is correctly created from a POST /datasets request body
    with phenotypic filters.
    """
    query = DatasetsQueryModel(**datasets_request_body)
    expected_sparql_query = "\n".join(sparql_query_statements)
    assert (
        util.create_phenotypic_sparql_query_for_datasets(query)
        == expected_sparql_query
    )


@pytest.mark.parametrize(
    "datasets_request_body, expected_phenotypic_query_statements, expected_imaging_query_statements",
    [
        (
            {
                "diagnosis": ["snomed:12345"],
                "image_modal": ["nidm:T1Weighted"],
                "min_num_phenotypic_sessions": 2,
                "min_num_imaging_sessions": 2,
            },
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "    ?phenotypic_session nb:hasDiagnosis snomed:12345.",
                "}",
                "GROUP BY ?dataset ?subject",
                "HAVING (COUNT(DISTINCT ?phenotypic_session) >= 2)",
            ],
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "    ?imaging_session nb:hasAcquisition ?acquisition1.",
                "    ?acquisition1 nb:hasContrastType nidm:T1Weighted.",
                "}",
                "GROUP BY ?dataset ?subject",
                "HAVING (COUNT(DISTINCT ?imaging_session) >= 2)",
            ],
        ),
        (
            {"diagnosis": ["snomed:12345"]},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "    ?phenotypic_session nb:hasDiagnosis snomed:12345.",
                "}",
            ],
            [""],
        ),
        (
            {"image_modal": ["nidm:T1Weighted"]},
            [""],
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "    ?imaging_session nb:hasAcquisition ?acquisition1.",
                "    ?acquisition1 nb:hasContrastType nidm:T1Weighted.",
                "}",
            ],
        ),
        (
            {},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "}",
            ],
            [""],
        ),
    ],
)
def test_create_sparql_queries_for_datasets(
    mock_context,
    datasets_request_body,
    expected_phenotypic_query_statements,
    expected_imaging_query_statements,
):
    """
    Test that phenotypic and imaging query filters from a request are correctly extracted into
    separate SPARQL queries and that for an unfiltered query, only one SPARQL query is created.
    """
    query = DatasetsQueryModel(**datasets_request_body)
    expected_phenotypic_query = "\n".join(expected_phenotypic_query_statements)
    expected_imaging_query = "\n".join(expected_imaging_query_statements)
    phenotypic_query, imaging_query = util.create_sparql_queries_for_datasets(
        query
    )
    assert phenotypic_query == expected_phenotypic_query
    assert imaging_query == expected_imaging_query


@pytest.mark.parametrize(
    "datasets_request_body, sparql_query_statements",
    [
        (
            {"assessment": ["snomed:12345", "snomed:23456"]},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "    ?phenotypic_session nb:hasAssessment snomed:12345.",
                "    ?phenotypic_session nb:hasAssessment snomed:23456.",
                "}",
            ],
        ),
        (
            {
                "diagnosis": ["snomed:12345", "snomed:23456"],
                "assessment": ["snomed:22222", "snomed:33333"],
            },
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?phenotypic_session.",
                "    ?phenotypic_session a nb:PhenotypicSession.",
                "    ?phenotypic_session nb:hasDiagnosis snomed:12345.",
                "    ?phenotypic_session nb:hasDiagnosis snomed:23456.",
                "    ?phenotypic_session nb:hasAssessment snomed:22222.",
                "    ?phenotypic_session nb:hasAssessment snomed:33333.",
                "}",
            ],
        ),
        (
            {"assessment": [], "diagnosis": []},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "}",
            ],
        ),
    ],
)
def test_and_queries_sparql_for_phenotypic_variables(
    mock_context, datasets_request_body, sparql_query_statements
):
    """
    Test that a correct AND-style SPARQL query string is created from a POST /datasets request body
    with multiple filters for the same phenotypic field.
    """
    query = DatasetsQueryModel(**datasets_request_body)
    expected_sparql_query = "\n".join(sparql_query_statements)
    assert (
        util.create_phenotypic_sparql_query_for_datasets(query)
        == expected_sparql_query
    )


@pytest.mark.parametrize(
    "datasets_request_body, sparql_query_statements",
    [
        (
            {"image_modal": ["nidm:T1Weighted", "nidm:T2Weighted"]},
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "    ?imaging_session nb:hasAcquisition ?acquisition1.",
                "    ?acquisition1 nb:hasContrastType nidm:T1Weighted.",
                "    ?imaging_session nb:hasAcquisition ?acquisition2.",
                "    ?acquisition2 nb:hasContrastType nidm:T2Weighted.",
                "}",
            ],
        ),
        (
            {
                "pipeline": [
                    {"name": "np:fmriprep", "version": "24.0.0"},
                    {"name": "np:fmriprep", "version": "25.0.0"},
                    {"name": "np:freesurfer"},
                ]
            },
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "    ?imaging_session nb:hasCompletedPipeline ?pipeline1.",
                "    ?pipeline1 nb:hasPipelineName np:fmriprep.",
                '    ?pipeline1 nb:hasPipelineVersion "24.0.0".',
                "    ?imaging_session nb:hasCompletedPipeline ?pipeline2.",
                "    ?pipeline2 nb:hasPipelineName np:fmriprep.",
                '    ?pipeline2 nb:hasPipelineVersion "25.0.0".',
                "    ?imaging_session nb:hasCompletedPipeline ?pipeline3.",
                "    ?pipeline3 nb:hasPipelineName np:freesurfer.",
                "}",
            ],
        ),
        (
            {
                "image_modal": ["nidm:T1Weighted", "nidm:T2Weighted"],
                "pipeline": [
                    {"name": "np:fmriprep"},
                    {"name": "np:freesurfer"},
                ],
            },
            [
                "SELECT ?dataset ?subject",
                "WHERE {",
                "    ?dataset a nb:Dataset.",
                "    ?dataset nb:hasSamples ?subject.",
                "    ?subject a nb:Subject.",
                "    ?subject nb:hasSession ?imaging_session.",
                "    ?imaging_session a nb:ImagingSession.",
                "    ?imaging_session nb:hasAcquisition ?acquisition1.",
                "    ?acquisition1 nb:hasContrastType nidm:T1Weighted.",
                "    ?imaging_session nb:hasAcquisition ?acquisition2.",
                "    ?acquisition2 nb:hasContrastType nidm:T2Weighted.",
                "    ?imaging_session nb:hasCompletedPipeline ?pipeline1.",
                "    ?pipeline1 nb:hasPipelineName np:fmriprep.",
                "    ?imaging_session nb:hasCompletedPipeline ?pipeline2.",
                "    ?pipeline2 nb:hasPipelineName np:freesurfer.",
                "}",
            ],
        ),
    ],
)
def test_and_queries_sparql_for_imaging_variables(
    mock_context, datasets_request_body, sparql_query_statements
):
    """
    Test that a correct AND-style SPARQL query string is created from a POST /datasets request body
    with multiple filters for the same imaging field.
    """
    query = DatasetsQueryModel(**datasets_request_body)
    expected_sparql_query = "\n".join(sparql_query_statements)
    assert (
        util.create_imaging_sparql_query_for_datasets(query)
        == expected_sparql_query
    )


def test_empty_list_fields_ignored_in_query():
    request_body = {
        "diagnosis": [],
        "assessment": [],
        "image_modal": [],
        "pipeline": [{}],
    }
    expected_phenotypic_query = "\n".join(
        [
            "SELECT ?dataset ?subject",
            "WHERE {",
            "    ?dataset a nb:Dataset.",
            "    ?dataset nb:hasSamples ?subject.",
            "    ?subject a nb:Subject.",
            "}",
        ],
    )
    expected_imaging_query = ""

    query = DatasetsQueryModel(**request_body)
    phenotypic_query, imaging_query = util.create_sparql_queries_for_datasets(
        query
    )

    assert phenotypic_query == expected_phenotypic_query
    assert imaging_query == expected_imaging_query
