"""Authorization: privileges granted by six roles of the server's client (AUZ-01 to AUZ-03, DD-300).

What a user may do is decided in one place (ADR 038): the identity provider holds who has which role, and this
module what each role grants. The stores check a request as Atlas's do, through the request's authorizer; a
check refused is Atlas's ``UNAUTHORIZED_ACCESS``. The checks take the authorizer, which a route gets as a
dependency (SVC-02, DD-794).
"""

from aurelius_atlas_core.authorization import AtlasPrivilege, Granted
from fastapi import Request

from aurelius_atlas_server.authentication import User

__all__ = ["ROLE_PRIVILEGES", "AtlasPrivilege", "authorizer", "is_access_allowed", "privileges", "verify_access"]

P = AtlasPrivilege
ROLE_PRIVILEGES: dict[str, frozenset[AtlasPrivilege]] = {
    "atlas-read": frozenset({P.TYPE_READ, P.ENTITY_READ, P.ENTITY_READ_CLASSIFICATION, P.TYPE_ALIAS_READ}),
    "atlas-write": frozenset(
        {
            P.ENTITY_CREATE,
            P.ENTITY_UPDATE,
            P.ENTITY_DELETE,
            P.ENTITY_ADD_CLASSIFICATION,
            P.ENTITY_UPDATE_CLASSIFICATION,
            P.ENTITY_REMOVE_CLASSIFICATION,
            P.ENTITY_ADD_LABEL,
            P.ENTITY_REMOVE_LABEL,
            P.ENTITY_UPDATE_BUSINESS_METADATA,
            P.RELATIONSHIP_ADD,
            P.RELATIONSHIP_UPDATE,
            P.RELATIONSHIP_REMOVE,
        }
    ),
    "atlas-types": frozenset({P.TYPE_CREATE, P.TYPE_UPDATE, P.TYPE_DELETE, P.TYPE_READ}),
    # atlas-types changes every kind except classification definitions: those need atlas-classifications (CLD-14).
    "atlas-admin": frozenset({P.ADMIN_EXPORT, P.ADMIN_IMPORT, P.ADMIN_PURGE, P.ADMIN_AUDITS, P.SEARCH_RANKING_MANAGE}),
    "atlas-classifications": frozenset(
        {P.CLASSIFICATION_DEF_CREATE, P.CLASSIFICATION_DEF_UPDATE, P.CLASSIFICATION_DEF_DELETE, P.TYPE_READ}
    ),
    "atlas-aliases": frozenset({P.TYPE_ALIAS_READ, P.TYPE_ALIAS_CREATE, P.TYPE_ALIAS_UPDATE, P.TYPE_ALIAS_DELETE}),
}
"""What each role of the server's client grants (AUZ-02, DD-300); ``atlas-types`` reads the types it may change,
as Atlas's simple authorizer adds ``TYPE_READ``. ``atlas-classifications`` is Aurelius's own: it changes
classification definitions and no other kind (CLD-14, DD-1009, DV-213), and it alone grants those changes —
``atlas-types`` changes every other kind. ``atlas-read`` also grants vocabulary reads, and
``atlas-aliases`` grants vocabulary changes (7.72, TAL-06)."""


def privileges(user: User | None) -> frozenset[AtlasPrivilege]:
    """Every privilege the user's roles grant; none without a user (AUZ-01, AUZ-02)."""
    if user is None:
        return frozenset()
    return frozenset(privilege for role in user.roles for privilege in ROLE_PRIVILEGES.get(role, ()))


def authorizer(request: Request) -> Granted:
    """The authorizer of the request's stores: the privileges of its user (AUZ-03, AUZ-07 to AUZ-10)."""
    user: User | None = getattr(request.state, "user", None)
    return Granted(None if user is None else user.name, privileges(user))


def is_access_allowed(authorized: Granted, privilege: AtlasPrivilege) -> bool:
    """``isAccessAllowed``: whether the user holds the privilege (AUZ-02)."""
    return authorized.is_access_allowed(privilege)


def verify_access(authorized: Granted, privilege: AtlasPrivilege, *action: object) -> None:
    """``verifyAccess``: refuse without the privilege, naming the action (AUZ-03).

    Raises:
        AtlasError: ``UNAUTHORIZED_ACCESS``, ``<user> is not authorized to perform <action>``.
    """
    authorized.verify_access(privilege, *action)
