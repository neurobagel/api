import json
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from app.api import env_settings
from app.main import app, settings


@pytest.fixture(scope="module")
def test_app():
    client = TestClient(app)
    yield client


@pytest.fixture()
def set_temp_datasets_metadata_file(tmp_path, monkeypatch):
    """
    Create a mock datasets metadata JSON file to suppress file-not-found errors in tests involving app startup events.
    """
    tmp_file_path = tmp_path / "datasets_metadata.json"
    mock_datasets_metadata = {
        "nb:12345": {"dataset_name": "Test dataset"},
        "nb:67890": {"dataset_name": "Other test dataset"},
    }
    with open(tmp_file_path, "w", encoding="utf-8") as f:
        json.dump(mock_datasets_metadata, f)

    monkeypatch.setattr(settings, "datasets_metadata_path", tmp_file_path)


@pytest.fixture
def enable_auth(monkeypatch):
    """Enable the authentication requirement for the API."""
    monkeypatch.setattr(settings, "auth_enabled", True)


@pytest.fixture
def disable_auth(monkeypatch):
    """
    Disable the authentication requirement for the API to skip startup checks
    (for when the tested route does not require authentication).
    """
    monkeypatch.setattr(settings, "auth_enabled", False)


@pytest.fixture()
def mock_verify_token():
    """Mock a successful token verification that does not raise any exceptions."""

    def _verify_token(token):
        return None

    return _verify_token


@pytest.fixture()
def set_mock_verify_token(monkeypatch, mock_verify_token):
    """Set the verify_token function to a mock that does not raise any exceptions."""
    monkeypatch.setattr(
        "app.api.routers.subjects.verify_token", mock_verify_token
    )


@pytest.fixture()
def mock_auth_header() -> dict:
    """Create an authorization header with a mock token that is well-formed for testing purposes."""
    return {"Authorization": "Bearer foo"}


@pytest.fixture()
def set_graph_url_vars_for_integration_tests(monkeypatch):
    """
    Set the graph URL to the default value for integration tests.

    NOTE: Some variables correspond to the default configuration values, but are set explicitly here for clarity and
    to override any environment defined in pytest.ini.
    """
    monkeypatch.setattr(settings, "graph_address", "localhost")
    monkeypatch.setattr(settings, "graph_port", 7200)
    monkeypatch.setattr(settings, "graph_db", "repositories/my_db")
    # Integration tests rely on a local copy of the datasets metadata file created by init_data on the host
    # (See .github/workflows/test.yaml)
    monkeypatch.setattr(
        settings,
        "datasets_metadata_path",
        Path("./test_graph_data/datasets_metadata.json"),
    )


@pytest.fixture()
def mock_context(monkeypatch):
    """Create a mock context for testing to avoid unnecessary requests to GitHub for supported namespaces."""
    monkeypatch.setattr(
        env_settings,
        "CONTEXT",
        {
            "nb": "http://neurobagel.org/vocab/",
            "ncit": "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#",
            "nidm": "http://purl.org/nidash/nidm#",
            "snomed": "http://purl.bioontology.org/ontology/SNOMEDCT/",
            "np": "https://github.com/nipoppy/pipeline-catalog/tree/main/processing/",
        },
    )


@pytest.fixture()
def test_data():
    """Create valid aggregate response data for two toy datasets for testing."""
    return [
        {
            "dataset_uuid": "http://neurobagel.org/vocab/12345",
            "dataset_name": "QPN",
            "dataset_portal_uri": "https://rpq-qpn.ca/en/researchers-section/databases/",
            "dataset_total_subjects": 200,
            "num_matching_subjects": 5,
            "records_protected": True,
            "subject_data": "protected",
            "image_modals": [
                "http://purl.org/nidash/nidm#T1Weighted",
                "http://purl.org/nidash/nidm#T2Weighted",
            ],
            "available_pipelines": {
                "https://github.com/nipoppy/pipeline-catalog/tree/main/processing/freesurfer": [
                    "7.3.2",
                    "2.8.2",
                    "8.7.0-rc",
                ]
            },
        },
        {
            "dataset_uuid": "http://neurobagel.org/vocab/67890",
            "dataset_name": "PPMI",
            "dataset_portal_uri": "https://www.ppmi-info.org/access-data-specimens/download-data",
            "dataset_total_subjects": 3000,
            "num_matching_subjects": 3,
            "records_protected": True,
            "subject_data": "protected",
            "image_modals": [
                "http://purl.org/nidash/nidm#FlowWeighted",
                "http://purl.org/nidash/nidm#T1Weighted",
            ],
            "available_pipelines": {
                "https://github.com/nipoppy/pipeline-catalog/tree/main/processing/freesurfer": [
                    "7.3.2",
                    "2.1.2",
                ],
                "https://github.com/nipoppy/pipeline-catalog/tree/main/processing/fmriprep": [
                    "23.1.3",
                    "22.1.4",
                    "v2.0.1",
                ],
            },
        },
    ]


@pytest.fixture
def mock_post_agg_query_to_graph():
    """
    Mock post_query_to_graph function that returns toy AGGREGATED matching data containing:
    - a subject with phenotypic data only
    - a subject with phenotypic, raw imaging, and pipeline data
    """

    async def mockreturn(query, timeout=5.0):
        return [
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_portal_uri": "https://rpq-qpn.ca/en/researchers-section/databases/",
                "sub_id": "sub-ON95534",
                "dataset_name": "QPN",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_portal_uri": "https://rpq-qpn.ca/en/researchers-section/databases/",
                "sub_id": "sub-ON95535",
                "dataset_name": "QPN",
                "image_modal": "http://purl.org/nidash/nidm#T1Weighted",
                "pipeline_version": "7.3.2",
                "pipeline_name": "https://github.com/nipoppy/pipeline-catalog/tree/main/processing/freesurfer",
            },
        ]

    return mockreturn


@pytest.fixture
def mock_post_nonagg_query_to_graph():
    """
    Mock post_query_to_graph function that returns toy NON-AGGREGATED matching data containing:
    - a dataset with 2 matching subjects, where each subject has 2 sessions
    - each session has both phenotypic data (note: several phenotypic variables are missing) and raw imaging data (T1Weighted, FlowWeighted)
    """

    async def mockreturn(query, timeout=5.0):
        return [
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-03",
                "age": "2.21E1",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-01",
                "session_type": "http://neurobagel.org/vocab/PhenotypicSession",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-03",
                "age": "2.32E1",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-02",
                "session_type": "http://neurobagel.org/vocab/PhenotypicSession",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-03",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-01",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#T1Weighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-03/ses-01",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-03",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-01",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#FlowWeighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-03/ses-01",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-03",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-02",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#T1Weighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-03/ses-02",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-03",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-02",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#FlowWeighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-03/ses-02",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-04",
                "age": "2.11E1",
                "sex": "http://purl.bioontology.org/ontology/SNOMEDCT/248152002",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-01",
                "session_type": "http://neurobagel.org/vocab/PhenotypicSession",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-04",
                "age": "2.23E1",
                "sex": "http://purl.bioontology.org/ontology/SNOMEDCT/248152002",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-02",
                "session_type": "http://neurobagel.org/vocab/PhenotypicSession",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-04",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-01",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#T1Weighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-04/ses-01",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-04",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-01",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#FlowWeighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-04/ses-01",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-04",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-02",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#T1Weighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-04/ses-02",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "dataset_name": "BIDS synthetic",
                "sub_id": "sub-04",
                "num_matching_phenotypic_sessions": "2",
                "num_matching_imaging_sessions": "2",
                "session_id": "ses-02",
                "session_type": "http://neurobagel.org/vocab/ImagingSession",
                "image_modal": "http://purl.org/nidash/nidm#FlowWeighted",
                "session_file_path": "/data/neurobagel/bagel-cli/bids-examples/synthetic/sub-04/ses-02",
            },
        ]

    return mockreturn


@pytest.fixture
def mock_query_matching_dataset_sizes():
    """
    Mock query_matching_dataset_sizes function that returns the total number of subjects for a toy dataset 12345.
    Can be used together with mock_post_*_query_to_graph fixtures to mock both the POST step of a cohort query and
    the corresponding query for dataset size, in order to test how the response from the graph is processed by the API (crud.query_records).
    """

    async def _mock_query_matching_dataset_sizes(**kwargs):
        return {"http://neurobagel.org/vocab/12345": 200}

    return _mock_query_matching_dataset_sizes


@pytest.fixture
def mock_post_with_exception(request):
    """
    Mock POST CRUD function that raises a specified exception.

    A parameter passed to this fixture via indirect parametrization is received by the internal factory function before it is passed to a test.

    Example usage in test function:
        @pytest.mark.parametrize("mock_post_with_exception", [HTTPException(500)], indirect=True)
        (this tells mock_post_with_exception to raise an HTTPException)
    """

    async def _mock_post_with_exception(query):
        raise request.param

    return _mock_post_with_exception


@pytest.fixture
def mock_post_subjects(request):
    """
    Mock POST function that returns an arbitrary response or value (can be None). Can be used to testing error handling of bad requests.

    A parameter passed to this fixture via indirect parametrization is received by the internal factory function before it is passed to a test.

    Example usage in test function:
        @pytest.mark.parametrize("mock_post_subjects", [None], indirect=True)
        (this tells mock_post_subjects to return None)
    """

    async def _mock_post_subjects(query):
        return request.param

    return _mock_post_subjects


@pytest.fixture
def mock_successful_post_subjects(test_data):
    """Mock CRUD function that returns non-empty, valid aggregate query result data for /subjects endpoint."""

    async def _mock_successful_post_subjects(query):
        return [
            {
                "dataset_uuid": "http://neurobagel.org/vocab/12345",
                "subject_data": "protected",
            },
            {
                "dataset_uuid": "http://neurobagel.org/vocab/67890",
                "subject_data": "protected",
            },
        ]

    return _mock_successful_post_subjects


@pytest.fixture()
def mock_vocab(monkeypatch):
    """Mock the vocabularies typically fetched on startup."""
    mock_all_vocabs = {
        "nb:Assessment": [
            {
                "namespace_prefix": "snomed",
                "namespace_url": "http://purl.bioontology.org/ontology/SNOMEDCT/",
                "vocabulary_name": "Neurobagel vocabulary of Assessment terms",
                "version": "1.0.0",
                "terms": [
                    {"id": "1284852002", "name": "Numeric Pain Rating Scale"},
                    {
                        "id": "342061000000106",
                        "name": "Unified Parkinsons disease rating scale score",
                    },
                    {
                        "id": "859351000000102",
                        "name": "Montreal cognitive assessment",
                    },
                ],
            }
        ],
        "nb:Diagnosis": [
            {
                "namespace_prefix": "ncit",
                "namespace_url": "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#",
                "vocabulary_name": "Test vocabulary for healthy control",
                "version": "1.0.0",
                "terms": [{"name": "Healthy Control", "id": "C94342"}],
            },
            {
                "namespace_prefix": "snomed",
                "namespace_url": "http://purl.bioontology.org/ontology/SNOMEDCT/",
                "vocabulary_name": "Test vocabulary of disorder terms",
                "version": "1.0.0",
                "terms": [
                    {"id": "26929004", "name": "Alzheimer's disease"},
                    {"id": "35489007", "name": "Depressive disorder"},
                    {"id": "49049000", "name": "Parkinson's disease"},
                ],
            },
        ],
        "nb:Image": [
            {
                "namespace_prefix": "nidm",
                "namespace_url": "http://purl.org/nidash/nidm#",
                "vocabulary_name": "Neurobagel vocabulary of imaging modality terms",
                "version": "1.0.0",
                "terms": [
                    {
                        "name": "T1-weighted image",
                        "id": "T1Weighted",
                        "abbreviation": "T1w",
                        "data_type": "anat",
                    },
                    {
                        "name": "T2-weighted image",
                        "id": "T2Weighted",
                        "abbreviation": "T2w",
                        "data_type": "anat",
                    },
                    {
                        "name": "Diffusion-weighted image",
                        "id": "DiffusionWeighted",
                        "abbreviation": "dwi",
                        "data_type": "anat",
                    },
                    {
                        "name": "Blood-Oxygen-Level Dependent image",
                        "id": "FlowWeighted",
                        "abbreviation": "bold",
                        "data_type": "func",
                    },
                    {
                        "name": "Arterial Spin Labeling",
                        "id": "ArterialSpinLabeling",
                        "abbreviation": "asl",
                        "data_type": "perf",
                    },
                    {
                        "name": "Electroencephalography",
                        "id": "Electroencephalography",
                        "abbreviation": "eeg",
                        "data_type": "eeg",
                    },
                    {
                        "name": "Magnetoencephalography",
                        "id": "Magnetoencephalography",
                        "abbreviation": "meg",
                        "data_type": "meg",
                    },
                    {
                        "name": "Positron Emission Tomography",
                        "id": "PositronEmissionTomography",
                        "abbreviation": "pet",
                        "data_type": "pet",
                    },
                ],
            }
        ],
        "nb:Sex": [
            {
                "namespace_prefix": "snomed",
                "namespace_url": "http://purl.bioontology.org/ontology/SNOMEDCT/",
                "vocabulary_name": "Neurobagel vocabulary of Sex terms",
                "version": "1.0.0",
                "terms": [
                    {"name": "Male", "id": "248153007"},
                    {"name": "Female", "id": "248152002"},
                    {"name": "Other", "id": "32570681000036106"},
                ],
            }
        ],
        "nb:Pipeline": [
            {
                "name": "fmriprep",
                "versions": [
                    "20.2.0",
                    "20.2.3",
                    "20.2.7",
                    "21.0.1",
                    "21.0.2",
                    "22.0.0",
                    "22.0.1",
                    "22.0.2",
                    "23.0.1",
                    "23.0.2",
                    "23.1.3",
                    "23.2.0",
                    "23.2.1",
                    "23.2.3",
                    "24.0.1",
                    "24.1.0",
                    "24.1.1",
                    "25.1.3",
                    "25.1.4",
                    "25.2.3",
                ],
            },
            {"name": "freesurfer", "versions": ["6.0.1", "7.3.2"]},
        ],
    }
    monkeypatch.setattr(env_settings, "ALL_VOCABS", mock_all_vocabs)
