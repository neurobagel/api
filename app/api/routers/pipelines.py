from fastapi import APIRouter

from .. import crud
from .. import utility as util
from ..env_settings import settings
from ..logger import get_logger
from ..models import StandardizedIdentifier
from . import route_factory

logger = get_logger(__name__)

router = APIRouter(prefix="/pipelines", tags=["pipelines"])

router.add_api_route(
    path="",
    endpoint=route_factory.create_get_instances_handler(
        std_var_uri="nb:Pipeline"
    ),
    methods=["GET"],
)


@router.get("/{pipeline_term}/versions")
async def get_pipeline_versions(pipeline_term: StandardizedIdentifier):
    """
    When a GET request is sent, return a dict keyed on the specified pipeline resource, where the value is
    list of pipeline versions available in the graph for that pipeline.
    """
    # TODO: Update if we support imaging metadata in catalog datasets
    if settings.catalog_mode:
        return {pipeline_term: []}

    if pipeline_term not in util.get_known_pipeline_versions_by_name():
        logger.info(f"Pipeline term not recognized: {pipeline_term}.")
        return {pipeline_term: []}

    db_results = await crud.post_query_to_graph(
        util.create_pipeline_versions_query(pipeline_term)
    )
    versions_for_pipeline = {
        pipeline_term: [res["pipeline_version"] for res in db_results]
    }

    return versions_for_pipeline
