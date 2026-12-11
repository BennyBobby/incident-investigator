import re


class UnsafeQueryError(ValueError):
    """La requête est refusée par le garde-fou."""


# Mots interdits. Ce n'est pas la barrière principale (c'est le  rôle Postgres),
# mais ils permettent de refuser tôt, avec un message clair.
FORBIDDEN_WORDS = (
    "insert", "update", "delete", "drop", "alter", "create", "truncate",
    "grant", "revoke", "copy", "call", "do", "execute", "merge", "vacuum",
    "analyze", "refresh", "set", "reset", "listen", "notify", "lock",
    "comment", "into",
    "set_config", "pg_sleep", "pg_read_file", "pg_ls_dir",
    "pg_terminate_backend", "pg_cancel_backend", "dblink", "lo_import", "lo_export",
)  # fmt: skip

_FORBIDDEN = re.compile(r"\b(" + "|".join(FORBIDDEN_WORDS) + r")\b", re.IGNORECASE)
_STARTS_WITH_SELECT = re.compile(r"(select|with)\b", re.IGNORECASE)
_FORBIDDEN_MARKERS = ("--", "/*", "$", "\\")


def validate_select(sql: str) -> str:
    """Renvoie la requête nettoyée si c'est un SELECT simple, sinon lève UnsafeQueryError."""
    query = sql.strip().rstrip(";").strip()

    if not query:
        raise UnsafeQueryError("requête vide")
    if ";" in query:
        raise UnsafeQueryError("une seule instruction est autorisée")
    for marker in _FORBIDDEN_MARKERS:
        if marker in query:
            raise UnsafeQueryError(f"séquence interdite : {marker}")
    if not _STARTS_WITH_SELECT.match(query):
        raise UnsafeQueryError("la requête doit commencer par SELECT ou WITH")
    match = _FORBIDDEN.search(query)
    if match:
        raise UnsafeQueryError(f"mot-clé interdit : {match.group(1).lower()}")

    return query
