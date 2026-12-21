from . import env_settings


def split_uri_into_recognized_namespace_and_term_id(
    term: str, has_prefix: bool = False
) -> tuple[str | None, str]:
    """
    For a given term URI, if its namespace is recognized, splits it into its namespace URL (or prefix) and the term ID.

    Parameters
    ----------
    term : str
        A standardized term URI.
    has_prefix : bool, optional
        Whether the term URI includes a namespace prefix (as opposed to the full namespace URL), by default False.

    Returns
    -------
    tuple[str | None, str]
        The stripped namespace URL/prefix and the term ID.
    """
    if has_prefix:
        term_prefix, term_id = term.split(":", 1)
        if term_prefix in env_settings.CONTEXT:
            return term_prefix, term_id
    else:
        for term_url in env_settings.CONTEXT.values():
            if term.startswith(term_url):
                return term_url, term[len(term_url) :]

    # If no match found within the context, return original term
    return None, term


def is_term_namespace_in_context(
    term_url: str, has_prefix: bool = False
) -> bool:
    """
    Performs basic check for if a term URL contains a namespace URI from the context.

    Parameters
    ----------
    term_url : str
        A standardized term URI.

    has_prefix : bool, optional
        Whether the term URI includes a namespace prefix (as opposed to the full namespace URL).

    Returns
    -------
    bool
        True if the term URL contains a namespace URI from the context, False otherwise.
    """
    recognized_namespace, _ = split_uri_into_recognized_namespace_and_term_id(
        term_url, has_prefix=has_prefix
    )
    return recognized_namespace is not None
