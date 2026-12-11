"""Authorization: Atlas's privileges, granted by four roles of the server's client (AUZ-01 to AUZ-03, DD-300).

What a user may do is decided in one place (ADR 038): the identity provider holds who has which role, and this
module what each role grants. The stores check a request as Atlas's do, through the request's authorizer; a
check refused is Atlas's ``UNAUTHORIZED_ACCESS``. The checks take the authorizer, which a route gets as a
dependency (SVC-02, DD-794).
"""

from aurelius_atlas_core.authorization import AtlasPrivilege, Granted
from fastapi import Request

from aurelius_atlas_server.authentication import User
from aurelius_atlas_server.tenancy import ClassificationManagers, Tenancy

__all__ = [
    "CLASSIFICATION_DEF_PRIVILEGES",
    "ROLE_PRIVILEGES",
    "STEWARD_ROLE",
    "AtlasPrivilege",
    "authorizer",
    "is_access_allowed",
    "privileges",
    "stewards_manage_classifications",
    "verify_access",
]

P = AtlasPrivilege
ROLE_PRIVILEGES: dict[str, frozenset[AtlasPrivilege]] = {
    "atlas-read": frozenset({P.TYPE_READ, P.ENTITY_READ, P.ENTITY_READ_CLASSIFICATION}),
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
    "atlas-admin": frozenset({P.ADMIN_EXPORT, P.ADMIN_IMPORT, P.ADMIN_PURGE, P.ADMIN_AUDITS}),
}
"""What each role of the server's client grants (AUZ-02, DD-300); ``atlas-types`` reads the types it may change,
as Atlas's simple authorizer adds ``TYPE_READ``."""

STEWARD_ROLE = "atlas-write"
"""The steward's role: where stewards manage classifications, it grants the three below too (CLD-14)."""

CLASSIFICATION_DEF_PRIVILEGES = frozenset(
    {P.CLASSIFICATION_DEF_CREATE, P.CLASSIFICATION_DEF_UPDATE, P.CLASSIFICATION_DEF_DELETE}
)
"""Creating, updating and deleting classification definitions, and no other kind (CLD-14, DD-1009)."""


def privileges(user: User | None, *, stewards_manage: bool = False) -> frozenset[AtlasPrivilege]:
    """Every privilege the user's roles grant; none without a user (AUZ-01, AUZ-02). Where ``stewards_manage``,
    ``atlas-write`` grants the classification definitions too (CLD-14).
    """  # noqa: D205 - one sentence
    if user is None:
        return frozenset()
    granted = frozenset(privilege for role in user.roles for privilege in ROLE_PRIVILEGES.get(role, ()))
    if stewards_manage and STEWARD_ROLE in user.roles:
        return granted | CLASSIFICATION_DEF_PRIVILEGES
    return granted


def stewards_manage_classifications(request: Request, user: User | None) -> bool:
    """Whether stewards manage classifications where the user acts: their tenant's choice while tenancy is on,
    else the deployment's (CLD-14).
    """  # noqa: D205 - one sentence
    tenancy: Tenancy | None = getattr(request.state, "tenancy", None)
    if tenancy is not None and user is not None and user.tenant is not None:
        return tenancy.stewards_manage_classifications(user.tenant)
    return request.app.state.settings.classification_managers is ClassificationManagers.STEWARDS


def authorizer(request: Request) -> Granted:
    """The authorizer of the request's stores: the privileges of its user, in its tenant (AUZ-03, AUZ-07 to
    AUZ-10, CLD-14).
    """  # noqa: D205 - one sentence
    user: User | None = getattr(request.state, "user", None)
    stewards = user is not None and stewards_manage_classifications(request, user)
    return Granted(None if user is None else user.name, privileges(user, stewards_manage=stewards))


def is_access_allowed(authorized: Granted, privilege: AtlasPrivilege) -> bool:
    """``isAccessAllowed``: whether the user holds the privilege (AUZ-02)."""
    return authorized.is_access_allowed(privilege)


def verify_access(authorized: Granted, privilege: AtlasPrivilege, *action: object) -> None:
    """``verifyAccess``: refuse without the privilege, naming the action (AUZ-03).

    Raises:
        AtlasError: ``UNAUTHORIZED_ACCESS``, ``<user> is not authorized to perform <action>``.
    """
    authorized.verify_access(privilege, *action)
