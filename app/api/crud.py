"""CRUD functions called by path operations."""

import asyncio
from collections import defaultdict
from copy import deepcopy
from typing import Optional

import httpx
import pandas as pd
from fastapi import HTTPException, status

from . import env_settings, namespaces, sparql_models
from . import utility as util
from .env_settings import settings
from .logger import get_logger
from .models import (
    DatasetQueryResponse,
    DatasetsQueryModel,
    SessionResponse,
    StandardizedVariableURI,
    SubjectsQueryModel,
    SubjectsQueryResponse,
)

logger = get_logger(__name__)


ALL_SUBJECT_ATTRIBUTES = list(SessionResponse.model_fields.keys()) + [
    "dataset_uuid",
    "dataset_name",
    "dataset_portal_uri",
    "pipeline_version",
    "pipeline_name",
]


async def post_query_to_graph(
    query: str, timeout: Optional[float] = None
) -> list[dict]:
    """
    Makes a post request to the graph API to perform a query, using parameters from the environment.

    # TODO: Revisit default timeout value when query performance is improved

    Parameters
    ----------
    query : str
        The full SPARQL query string.
    timeout : float, optional
        The maximum duration for the request in seconds, by default None.

    Returns
    -------
    list[dict]
        The response from the graph API, unpacked into a list of dictionaries where
        - each dictionary corresponds to a unique query result
        - dictionary keys are the variables selected in the SPARQL query
        - dictionary values correspond to the variable values
    """
    query = util.add_sparql_context_to_query(query)
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url=settings.query_url,
                content=query,
                headers=util.QUERY_HEADER,
                auth=httpx.BasicAuth(
                    settings.graph_username,
                    settings.graph_password,
                ),
                timeout=timeout,
            )
    # Provide more informative error message for a timeout in the connection to the host.
    except httpx.ConnectTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Timed out while connecting to the server. You may not be on an authorized network to perform this request.",
        ) from exc

    if not response.is_success:
        raise HTTPException(
            status_code=response.status_code,
            detail=f"{response.reason_phrase}: {response.text}",
        )

    return util.unpack_graph_response_json_to_dicts(response.json())


async def query_matching_dataset_sizes(dataset_uuids: list[str]) -> dict:
    """
    Queries the graph for the number of subjects in each dataset in a list of dataset UUIDs.

    Parameters
    ----------
    dataset_uuids : list[str]
        A list of unique dataset UUIDs.

    Returns
    -------
    dict
        A dictionary with keys corresponding to the dataset UUIDs and values corresponding to the number of subjects in the dataset.
    """
    # Get the total number of subjects in each dataset that matched the query
    matching_dataset_size_results = await post_query_to_graph(
        util.create_multidataset_size_query(dataset_uuids)
    )
    return {
        ds["dataset_uuid"]: int(ds["total_subjects"])
        for ds in matching_dataset_size_results
    }


async def query_available_modalities_and_pipelines(
    dataset_uuids: list[str],
) -> dict:
    """
    Queries the graph for all imaging modalities and available pipelines for each dataset in a list of dataset UUIDs.
    Parameters
    ----------
    dataset_uuids : list[str]
        A list of unique dataset UUIDs.

    Returns
    -------
    dict
        A dictionary mapping each dataset UUID to a nested dictionaries with the following keys:
        - "image_modals": list of available imaging modalities for the dataset
        - "available_pipelines": dict of available pipelines and their versions for the dataset
    """

    db_results = await post_query_to_graph(
        util.create_imaging_modalities_and_pipelines_query(dataset_uuids)
    )
    formatted_results = pd.DataFrame(db_results).reindex(
        columns=[
            "dataset_uuid",
            "image_modal",
            "pipeline_name",
            "pipeline_version",
        ]
    )

    dataset_imaging_modals = (
        formatted_results.groupby("dataset_uuid")["image_modal"]
        .agg(lambda image_modals: list(image_modals.dropna().unique()))
        .to_dict()
    )

    # Per dataset-pipeline pair, collect list of unique pipeline versions
    pipeline_versions = (
        formatted_results.dropna(subset=["pipeline_name"])
        .groupby(["dataset_uuid", "pipeline_name"])["pipeline_version"]
        .agg(
            lambda pipeline_versions: list(pipeline_versions.dropna().unique())
        )
    )
    dataset_pipelines: dict[str, dict] = defaultdict(dict)
    for (dataset_uuid, pipeline_name), versions in pipeline_versions.items():
        dataset_pipelines[dataset_uuid][pipeline_name] = versions
    # Cast back to regular dict to avoid unpredictable defaultdict behavior downstream
    # (e.g., unwanted dict mutation, key creation)
    dataset_pipelines = dict(dataset_pipelines)

    dataset_imaging_modals_and_pipelines = {
        dataset_uuid: {
            "image_modals": dataset_imaging_modals.get(dataset_uuid, []),
            "available_pipelines": dataset_pipelines.get(dataset_uuid, {}),
        }
        for dataset_uuid in dataset_uuids
    }

    return dataset_imaging_modals_and_pipelines


async def post_subjects(query: SubjectsQueryModel):
    """
    When a POST request is sent to the /subjects path, return a list of dicts where each dict corresponds to
    data for subjects matching the query from a specific dataset.

    Parameters
    ----------
    query : SubjectsQueryModel
        Data model representing the query parameters sent in the POST request.

    Returns
    -------
    list[SubjectsQueryResponse]
        List of responses corresponding to data for subjects matching the query, grouped by dataset.
    """
    db_results = await post_query_to_graph(
        util.create_query(
            return_agg=settings.return_agg,
            age=(query.min_age, query.max_age),
            sex=query.sex,
            diagnosis=query.diagnosis,
            min_num_phenotypic_sessions=query.min_num_phenotypic_sessions,
            min_num_imaging_sessions=query.min_num_imaging_sessions,
            assessment=query.assessment,
            image_modal=query.image_modal,
            pipeline=query.pipeline,
            dataset_uuids=query.dataset_uuids,
        )
    )

    # Reindexing is needed here because when a certain attribute is missing from all matching sessions,
    # the attribute does not end up in the graph API response or the below resulting processed dataframe.
    # Conforming the columns to a list of expected attributes ensures every subject-session has the same response shape from the node API.
    formatted_results = pd.DataFrame(db_results).reindex(
        columns=ALL_SUBJECT_ATTRIBUTES
    )

    response = []
    if not formatted_results.empty:
        for (
            dataset_uuid,
            dataset_matching_records,
        ) in formatted_results.groupby(by="dataset_uuid"):
            num_matching_subjects = dataset_matching_records[
                "sub_id"
            ].nunique()
            # TODO: The current implementation is valid in that we do not return
            # results for datasets with fewer than min_cell_size subjects. But
            # ideally we would handle this directly inside SPARQL so we don't even
            # get the results in the first place. See #267 for a solution.
            if num_matching_subjects <= settings.min_cell_size:
                continue

            if settings.return_agg:
                subject_data: str | list = "protected"
            else:
                subject_data = util.construct_matching_sub_results_for_dataset(
                    dataset_matching_records
                )

            dataset_result = SubjectsQueryResponse(
                dataset_uuid=dataset_uuid,
                subject_data=subject_data,
            )
            response.append(dataset_result)

    return response


async def post_datasets(
    query: DatasetsQueryModel,
) -> list[DatasetQueryResponse]:
    """
    When a POST request is sent to the /datasets path, return list of dicts corresponding to metadata for datasets matching the query.

    Parameters
    ----------
    query : QueryModel
        Data model representing the query parameters sent in the POST request.

    Returns
    -------
    list[DatasetQueryResponse]
        List of responses corresponding to metadata for datasets matching the query.
    """

    phenotypic_query, imaging_query = util.create_sparql_queries_for_datasets(
        query
    )
    tasks = [
        post_query_to_graph(sparql_query)
        for sparql_query in (phenotypic_query, imaging_query)
        if sparql_query
    ]
    db_results_all_queries = await asyncio.gather(*tasks)

    all_formatted_results = []
    for db_results in db_results_all_queries:
        all_formatted_results.append(
            pd.DataFrame(db_results).reindex(
                columns=sparql_models.SPARQL_SELECTED_VARS
            )
        )
    combined_query_results = util.combine_sparql_query_results(
        all_formatted_results
    )

    matching_datasets = combined_query_results["dataset"].unique().tolist()
    # This only needs to be run once, on the intersection of datasets matching
    # both phenotypic and imaging queries.
    matching_dataset_sizes, matching_dataset_imaging_modals_and_pipelines = (
        await asyncio.gather(
            query_matching_dataset_sizes(dataset_uuids=matching_datasets),
            query_available_modalities_and_pipelines(
                dataset_uuids=matching_datasets
            ),
        )
    )

    response = []
    if not combined_query_results.empty:
        for (
            dataset_uuid,
            dataset_matching_records,
        ) in combined_query_results.groupby(by="dataset"):
            num_matching_subjects = dataset_matching_records[
                "subject"
            ].nunique()
            # TODO: The current implementation is valid in that we do not return
            # results for datasets with fewer than min_cell_count subjects. But
            # ideally we would handle this directly inside SPARQL so we don't even
            # get the results in the first place. See #267 for a solution.
            if num_matching_subjects <= settings.min_cell_size:
                continue

            # TODO: Do we need to explicitly account/error out for a scenario where there's somehow a dataset in the graph
            # that doesn't have a corresponding entry in the datasets metadata JSON?
            # NOTE: Dataset UUIDs in the graph have full namespace URIs, whereas the datasets metadata JSON uses
            # prefixed versions (e.g., nb:123456 instead of http://neurobagel.ca/vocab/123456).
            dataset_static_metadata = env_settings.DATASETS_METADATA.get(
                util.replace_namespace_uri_with_prefix(dataset_uuid), {}
            )
            dataset_dynamic_metadata = {
                "dataset_uuid": dataset_uuid,
                "dataset_total_subjects": matching_dataset_sizes[dataset_uuid],
                "num_matching_subjects": num_matching_subjects,
                "records_protected": settings.return_agg,
                "image_modals": matching_dataset_imaging_modals_and_pipelines[
                    dataset_uuid
                ]["image_modals"],
                "available_pipelines": matching_dataset_imaging_modals_and_pipelines[
                    dataset_uuid
                ][
                    "available_pipelines"
                ],
            }
            dataset_result = DatasetQueryResponse(
                **dataset_static_metadata,
                **dataset_dynamic_metadata,
            )

            response.append(dataset_result)

    return response


async def query_dataset_catalog_attributes(
    query: DatasetsQueryModel,
) -> list[DatasetQueryResponse]:
    """
    When a POST request is sent to /datasets and catalog mode is enabled for the node,
    return a list of dicts corresponding to the metadata for datasets matching the query,
    based on the datasets metadata JSON file rather than graph store queries.
    """
    # NOTE: We currently do not support any of these filters in catalog mode because
    # we don't have the dataset-level information to answer the query.
    # This may change in a future release.
    if util.contains_filters(
        query,
        [
            "image_modal",
            "pipeline",
            "min_num_imaging_sessions",
            "min_num_phenotypic_sessions",
        ],
    ):
        return []

    response = []
    for (
        dataset_uuid,
        catalog_dataset_metadata,
    ) in env_settings.DATASETS_METADATA.items():
        if util.catalog_dataset_metadata_matches_query(
            catalog_dataset_metadata, query
        ):
            dataset_annotated_metadata = deepcopy(catalog_dataset_metadata)
            # Rename field to comply with expected response structure
            dataset_annotated_metadata["dataset_total_subjects"] = (
                dataset_annotated_metadata.pop("participant_count")
            )
            dataset_result = DatasetQueryResponse(
                dataset_uuid=util.replace_namespace_prefix_with_uri(
                    dataset_uuid
                ),
                # NOTE: This will override any local setting for NB_RETURN_AGG
                records_protected=True,
                num_matching_subjects=None,
                **dataset_annotated_metadata,
            )
            response.append(dataset_result)

    return response


async def get_terms(
    std_var_uri: str, std_trm_vocab: list[dict]
) -> dict[str, list[dict]]:
    """
    Makes a POST request to the graph API for all used standardized terms that represent instances of the given standardized variable URI.
    The payload is a SPARQL query generated by the create_terms_query function.

    Parameters
    ----------
    std_var_uri : str
        Standardized variable for which all the available terms should be retrieved.
    std_trm_vocab : list[dict]
        List of dictionaries representing the vocabulary for the standardized variable URI, where each dictionary corresponds to a vocabulary namespace and
        contains the namespace metadata and a list of standardized terms. Corresponds to the contents of the terms file for a specific standardized variable.

    Returns
    -------
    dict[str, list[dict]]
        Dictionary where the key is the standardized variable URI and the value is a list of dictionaries
        corresponding to the available (i.e. used) instances of that variable in the graph. Each instance dictionary
        contains the 'TermURL' and the human-readable 'Label' for the term, and may include additional
        metadata fields (e.g., 'abbreviation', 'data_type' for imaging modalities) when available.
    """
    db_results = await post_query_to_graph(
        util.create_terms_query(std_var_uri)
    )

    term_metadata = []
    for result in db_results:
        term_url = result["termURL"]

        if not namespaces.is_term_namespace_in_context(
            term_url, has_prefix=False
        ):
            logger.warning(
                f"The standardized term {term_url} was found in a dataset but "
                "does not come from a vocabulary recognized by Neurobagel. "
                "This term will be ignored."
            )
            continue

        term_label: str | None
        if std_var_uri == StandardizedVariableURI.pipeline.value:
            # Since the pipeline catalog doesn't follow the same structure as other Neurobagel
            # standardized vocabularies (i.e. each pipeline is defined by just a single name/label,
            # which is reused for its standardized term URL in the graph data),
            # we handle pipeline terms differently by extracting the term name from the term URL directly
            _, pipeline_name = (
                namespaces.split_uri_into_recognized_namespace_and_term_id(
                    term_url, has_prefix=False
                )
            )
            term_label = pipeline_name
        else:
            matched_term = util.get_term_from_vocab(
                term_url, std_trm_vocab, has_prefix=False
            )
            term_label = matched_term.get("name", None)

        term_entry = {
            "TermURL": util.replace_namespace_uri_with_prefix(term_url),
            "Label": term_label,
        }
        if std_var_uri == StandardizedVariableURI.image_modal.value:
            term_entry["Abbreviation"] = matched_term.get("abbreviation", None)
            term_entry["DataType"] = matched_term.get("data_type", None)
        term_metadata.append(term_entry)

    return {std_var_uri: term_metadata}


async def fetch_available_terms_from_catalog_datasets(
    std_var_uri: str, std_trm_vocab: list[dict]
) -> dict[str, list[dict]]:
    """
    Fetch term instances corresponding to a given standardized variable from all catalog datasets.

    Parameters
    ----------
    std_var_uri : str
        Prefixed term URI of standardized variable for which all term instances should be retrieved.
    std_trm_vocab : list[dict]
        The vocabulary for the standardized variable, where each dictionary in the list corresponds to
        a vocabulary namespace and contains the namespace metadata and a list of standardized terms.
        Corresponds to the contents of the terms file for a specific standardized variable.

    Returns
    -------
    dict[str, list[dict]]
        Dictionary where the key is the standardized variable URI and the value is a list of dictionaries
        corresponding to the available (i.e. used) instances of that variable in the catalog datasets.
    """
    catalog_dataset_field = util.CATALOG_DATASET_TERM_FILTER_FIELDS.get(
        std_var_uri, {}
    ).get("catalog_field")

    # For variables we do not represent in catalog datasets (e.g., imaging metadata),
    # return an empty list since we have no record of used terms
    if not catalog_dataset_field:
        return {std_var_uri: []}

    all_available_instances = set()
    for catalog_dataset_metadata in env_settings.DATASETS_METADATA.values():
        # The default value here is a safeguard so that if the catalog dataset metadata is missing
        # the target variable field for some reason (e.g., if the variable wasn't annotated),
        # we don't error out
        dataset_instances = catalog_dataset_metadata.get(
            catalog_dataset_field, []
        )
        all_available_instances.update(dataset_instances)
    unique_instances = sorted(all_available_instances)

    term_metadata = []
    for prefixed_term in unique_instances:
        if not namespaces.is_term_namespace_in_context(
            prefixed_term, has_prefix=True
        ):
            logger.warning(
                f"The standardized term {prefixed_term} was found in a dataset but "
                "does not come from a vocabulary recognized by Neurobagel. "
                "This term will be ignored."
            )
            continue

        matched_term = util.get_term_from_vocab(
            prefixed_term, std_trm_vocab, has_prefix=True
        )

        term_entry = {
            "TermURL": prefixed_term,
            "Label": matched_term.get("name", None),
        }
        term_metadata.append(term_entry)

    return {std_var_uri: term_metadata}


async def get_standardized_variables() -> list:
    """
    Makes a POST query to the graph API for all Neurobagel classes representing standardized variable attributes.

    Parameters
    ----------

    Returns
    -------
    list
        List of TermURLs of all available standardized variables, with abbrieviated namespace prefixes.
    """
    attributes_query = """
    SELECT DISTINCT ?attribute
    WHERE {
        ?attribute rdfs:subClassOf nb:ControlledTerm .
    }
    """
    db_results = await post_query_to_graph(attributes_query)
    all_attributes = [
        util.replace_namespace_uri_with_prefix(result["attribute"])
        for result in db_results
    ]
    return all_attributes
