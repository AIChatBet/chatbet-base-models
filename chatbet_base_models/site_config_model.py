from __future__ import annotations

import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Optional, Any, Union, Annotated, Literal, List

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

logger = logging.getLogger(__name__)

# ==========================="
# Enums and basic types
# ==========================="


class OddType(str, Enum):
    AMERICAN = "american"
    DECIMAL = "decimal"


class ValidationMethod(str, Enum):
    PHONE = "phone"
    EMAIL = "email"


class TwilioAuthChannel(str, Enum):
    SMS = "sms"
    WHATSAPP = "whatsapp"
    EMAIL = "email"


class ChatbetVersion(str, Enum):
    V1 = "v1"
    V2 = "v2"


class HourFormat(str, Enum):
    H12 = "12h"
    H24 = "24h"


class AliasProbabilities(str, Enum):
    CUOTA = "cuota"
    MOMIO = "momio"
    ODD = "odd"


# ==========================="
# Mixins / Value Objects
# ==========================="


# Optional limits a config is stored without until the operator sets them. See
# MoneyLimits._drop_unset_recommendation_limits.
_OPTIONAL_RECOMMENDATION_LIMITS = (
    "min_recommended_leg_odds",
    "min_recommended_total_odds",
    "combo_default_legs",
)


class MoneyLimits(BaseModel):
    model_config = ConfigDict(extra="forbid")
    min_bet_amount: Decimal = Field(ge=0)
    max_bet_amount: Decimal = Field(gt=0)
    min_bet_allows_decimals: bool = Field(default=True)
    max_win_multiplier: Optional[Decimal] = Field(
        default=None,
        description="Maximum combined odds allowed on a single ticket. None/0 = no cap.",
    )
    max_potential_win: Optional[Decimal] = Field(
        default=None,
        description="Maximum absolute payout per ticket, in the operator's currency. None/0 = no cap.",
    )
    min_recommended_leg_odds: Optional[Decimal] = Field(
        default=None,
        description="Operator floor for the odds of each selection of a recommended combo. No recommendation style may go below it. None = no floor.",
    )
    min_recommended_total_odds: Optional[Decimal] = Field(
        default=None,
        description="Operator floor for the total odds of a recommended combo. No recommendation style may go below it. None = no floor.",
    )
    combo_default_legs: Optional[int] = Field(
        default=None,
        ge=1,
        description="How many matches a recommended combo has when the user does not say. None = the agent's default.",
    )

    @field_validator(
        "min_bet_amount",
        "max_bet_amount",
        "max_win_multiplier",
        "max_potential_win",
        "min_recommended_leg_odds",
        "min_recommended_total_odds",
        mode="before",
    )
    @classmethod
    def _to_decimal(cls, v):
        if v is None:
            return v
        if isinstance(v, Decimal):
            return v
        try:
            return Decimal(str(v))
        except (InvalidOperation, ValueError) as e:
            raise ValueError(f"Invalid amount: {v}") from e

    @field_validator("max_bet_amount")
    @classmethod
    def _max_gt_min(cls, v, info):
        min_val = info.data.get("min_bet_amount")
        if isinstance(min_val, Decimal) and v <= min_val:
            raise ValueError("max_bet_amount must be greater than min_bet_amount")
        return v

    @model_serializer(mode="wrap")
    def _drop_unset_recommendation_limits(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, Any]:
        # Every consumer validates this row with extra="forbid": writing these keys
        # as null on every save would break each service still on an older
        # base-models. They are stored only once the operator sets them.
        data = handler(self)
        for name in _OPTIONAL_RECOMMENDATION_LIMITS:
            if data.get(name) is None:
                data.pop(name, None)
        return data


class TestConfig(BaseModel):
    """The company's test account, for development and staging only: whoever logs in with these
    is let through without a real code or a real provider check."""

    model_config = ConfigDict(extra="forbid")
    phone_number: Optional[str] = None
    email: Optional[str] = None
    otp: Optional[str] = None
    user_key: Optional[str] = None
    username: Optional[str] = Field(
        default=None,
        description="Test username for the operator-login method (simulated login, never in production)",
    )
    password: Optional[str] = Field(
        default=None,
        repr=False,
        description="Test password for the operator-login method; kept out of repr and logs",
    )


class SessionConfig(BaseModel):
    """Configuration for user session management"""

    model_config = ConfigDict(extra="forbid")
    inactivity_threshold_minutes: int = Field(
        default=30,
        gt=0,
        description="User inactivity threshold in minutes",
    )


# ==========================="
# Integrations
# ==========================="


# Proveedor para WhatsApp
class WhatsAppProvider(str, Enum):
    WHAPI = "whapi"  # Proveedor WHAPI
    META = "meta"  # Meta/Cloud API oficial


class MeilisearchIndexPaths(BaseModel):
    model_config = ConfigDict(extra="ignore")
    fixtures: str


class MeilisearchConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: HttpUrl
    token: str
    index: MeilisearchIndexPaths


class TwilioConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = True
    verify_service_sid: str
    auth_token: str
    account_sid: str
    authentication_type: Optional[TwilioAuthChannel] = None


# What Telegram accepts as `secret_token` in setWebhook.
TELEGRAM_WEBHOOK_SECRET_PATTERN = r"^[A-Za-z0-9_-]{1,256}$"


class TelegramConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str
    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = Field(
        default=None,
        pattern=TELEGRAM_WEBHOOK_SECRET_PATTERN,
        description=(
            "Secret registered with setWebhook (CU-17tmdg7ny9q). Telegram repeats it in "
            "the X-Telegram-Bot-Api-Secret-Token header of every update. None = the "
            "webhook was registered without one."
        ),
    )

    @model_serializer(mode="wrap")
    def _drop_unset_webhook_secret(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, Any]:
        # Same reason as MoneyLimits._drop_unset_recommendation_limits: a null key
        # written on every save would break services on an older base-models.
        data = handler(self)
        if data.get("webhook_secret") is None:
            data.pop("webhook_secret", None)
        return data


# Configuración WHAPI
class WhapiConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: Literal["whapi"] = Field(
        default="whapi", description="Discriminador de proveedor"
    )
    api_url: HttpUrl
    token: str


# Configuración WhatsApp Cloud API (Meta)
class WhatsAppConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: Literal["meta"] = Field(
        default="meta", description="Discriminador de proveedor"
    )
    phone_id: Optional[str] = None
    auth_token: Optional[str] = None
    # Legacy fields (pre hub_verify_token migration) — kept Optional so existing
    # DynamoDB configs still validate while backoffice/bot migrate to the new
    # names. Remove once every stored config has been updated.
    connection_token: Optional[str] = None
    app_id: Optional[str] = None
    # Current fields for Meta webhook validation
    hub_verify_token: Optional[str] = None
    waba_id: Optional[str] = None
    webhook_url: Optional[str] = None
    # Embedded Signup wizard progress (chatbet-backoffice) — None means not
    # started via the wizard (e.g. a legacy manually-entered config); "shared"
    # means the WABA was shared with the Tech Provider's Business Portfolio but
    # the number isn't registered yet, so phone_id/auth_token may still be
    # unset at that point; "connected" means the full flow completed.
    connection_status: Optional[Literal["shared", "connected"]] = None


# Unión discriminada por el campo `provider`
WhatsAppUnion = Annotated[
    Union[WhapiConfig, WhatsAppConfig], Field(discriminator="provider")
]


# Wrapper con enable/disable + config
class WhatsAppIntegration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = True
    config: WhatsAppUnion


class BitlyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bitly_url: Optional[HttpUrl] = None
    access_token: Optional[str] = None
    phone_number: Optional[str] = None
    initial_message: Optional[str] = None


# Publishable key del widget (embebible)
class WebWidgetKey(BaseModel):
    """A publishable widget key for the embeddable web widget.

    The key is PUBLIC by design (like Stripe ``pk_`` or Intercom ``app_id``):
    it identifies the company from the browser without exposing the internal
    company slug. Security comes from revocability + origin allowlist +
    rate-limiting, NOT from secrecy — so the key is stored in plaintext, never
    hashed. Multiple non-revoked keys may be active at once to enable
    zero-downtime rotation.
    """

    model_config = ConfigDict(extra="forbid")
    key: str = Field(
        description="Opaque publishable key, e.g. 'wk_live_<token>' / 'wk_test_<token>'",
    )
    label: str = Field(
        default="",
        max_length=80,
        description="Human-readable label for the key (Backoffice UI)",
    )
    created_at: datetime
    revoked_at: Optional[datetime] = Field(
        default=None,
        description="When set, the key is revoked and MUST NOT resolve a company",
    )


# Configuración del canal Web (widget embebible)
class WebConfig(BaseModel):
    """Web chat widget channel configuration.

    The web channel is always-on per company and needs no external
    token/secret (unlike Telegram/WhatsApp). ``allowed_origins`` is the
    per-company CORS allowlist for the embeddable widget; an empty list
    means "no explicit origins configured" and is treated as a safe
    default by the consuming service.
    """

    model_config = ConfigDict(extra="forbid")
    enabled: bool = True
    allowed_origins: List[str] = Field(
        default_factory=list,
        description="Per-company CORS allowlist for the embeddable web widget",
    )

    # Connection hardening (additive with defaults so existing configs remain
    # valid under ``extra="forbid"``). ``widget_keys`` is the list of
    # publishable keys the widget embeds instead of the internal company slug;
    # ``enforce_hardening`` gates the consuming service's key/origin/rate-limit
    # enforcement (warn-then-enforce rollout — default False until backfilled).
    widget_keys: List[WebWidgetKey] = Field(
        default_factory=list,
        description="Publishable keys mapping the embed to this company",
    )
    enforce_hardening: bool = Field(
        default=False,
        description="When True, the web channel enforces key/origin/rate-limit checks",
    )

    # Widget customization (Backoffice Widget editor). Additive with defaults
    # so existing configs remain valid under ``extra="forbid"``.
    accent_color: str = Field(
        default="#7C46E7",
        pattern=r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$",
        description="Primary accent color for the widget (hex, 3 or 6 digits)",
    )
    persona_name: str = Field(
        default="ChatBet Concierge",
        max_length=40,
        description="Display name of the widget assistant persona",
    )
    logo_url: Optional[str] = None
    welcome_text: str = Field(
        default="Tell me what you need — how things work, your account, anything. I'll take it from here.",
        max_length=500,
        description="Welcome/intro message shown by the widget",
    )


class Integrations(BaseModel):
    model_config = ConfigDict(extra="forbid")
    telegram: Optional[TelegramConfig] = None
    twilio: Optional[TwilioConfig] = None
    meilisearch: Optional[MeilisearchConfig] = None
    bitly: Optional[BitlyConfig] = None

    # Canal web (widget embebible). Opcional para retro-compatibilidad:
    # configs sin la clave `web` siguen validando.
    web: Optional[WebConfig] = None

    # <-- CAMBIO: ahora `whatsapp`, no `whapi`
    whatsapp: Optional[WhatsAppIntegration] = None

    # Compat: si llega "whapi" en payloads viejos, lo mapeamos a "whatsapp"
    @model_validator(mode="before")
    @classmethod
    def _map_legacy_whapi(cls, values: Any) -> Any:
        if isinstance(values, dict) and "whapi" in values and "whatsapp" not in values:
            whapi_val = values.pop("whapi")
            # Aceptamos tanto forma simple como wrapper
            if whapi_val is None:
                values["whatsapp"] = None
            elif isinstance(whapi_val, dict) and (
                "enabled" in whapi_val or "config" in whapi_val
            ):
                # ya viene en formato wrapper
                values["whatsapp"] = whapi_val
            else:
                # lo envolvemos como enabled=True por defecto
                values["whatsapp"] = {"enabled": True, "config": whapi_val}
        return values


# ==========================="
# Personality Config
# ==========================="


class PersonalityArchetype(str, Enum):
    FRIENDLY_EXPERT = "friendly_expert"
    ENTHUSIASTIC_FAN = "enthusiastic_fan"
    COOL_ANALYST = "cool_analyst"
    MOTIVATIONAL_COACH = "motivational_coach"


class StatsLevel(str, Enum):
    """How much data the agent adds to justify a recommended pick (CU-17tmdg7mhxc)."""

    NONE = "none"
    ONE_PER_PICK = "one_per_pick"
    EXTENDED = "extended"


import re as _re

_HTML_PATTERN = _re.compile(r"<[^>]+>|javascript\s*:|on\w+\s*=", _re.IGNORECASE)


def _reject_html(value: str, field: str) -> str:
    if _HTML_PATTERN.search(value):
        raise ValueError(f"{field} must not contain HTML tags or scripts")
    return value


class PersonalityConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bot_name: str = Field(default="", max_length=20)
    formality_level: int = Field(default=2, ge=1, le=5)
    emoji_level: int = Field(default=2, ge=1, le=3)
    response_length: int = Field(default=1, ge=1, le=3)
    personality_archetype: PersonalityArchetype = Field(
        default=PersonalityArchetype.FRIENDLY_EXPERT
    )
    welcome_message: Optional[str] = Field(default=None, max_length=500)
    waiting_phrases: Optional[List[str]] = Field(default=None)
    stats_level: Optional[StatsLevel] = Field(
        default=None,
        description="Data shown with each recommended pick. None = the agent's default (none).",
    )

    @model_serializer(mode="wrap")
    def _drop_unset_stats_level(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, Any]:
        # Same reason as MoneyLimits._drop_unset_recommendation_limits: a null key
        # written on every save would break services on an older base-models.
        data = handler(self)
        if data.get("stats_level") is None:
            data.pop("stats_level", None)
        return data

    @field_validator("bot_name")
    @classmethod
    def _validate_bot_name(cls, v):
        return _reject_html(v, "bot_name")

    @field_validator("welcome_message")
    @classmethod
    def _validate_welcome_message(cls, v):
        if v is None:
            return v
        return _reject_html(v, "welcome_message")

    @field_validator("waiting_phrases")
    @classmethod
    def _validate_waiting_phrases(cls, v):
        if v is None:
            return v
        if not (3 <= len(v) <= 5):
            raise ValueError("waiting_phrases must have between 3 and 5 items")
        for phrase in v:
            if len(phrase) > 100:
                raise ValueError("Each waiting phrase must be at most 100 characters")
            _reject_html(phrase, "waiting_phrases")
        return v


# ==========================="
# Top-level sections
# ==========================="


class CompanyType(str, Enum):
    """What a company sells: sports bets or lottery tickets.

    A sportbook company has a ``sportbook_config`` row and the sports catalog. A
    lottery company has a ``lottery_config`` row, the lottery catalog and the
    ``lottery`` endpoint group, and no sportbook at all (no sports, fixtures, odds
    or bets).
    """

    SPORTBOOK = "sportbook"
    LOTTERY = "lottery"


class Identity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    site_name: str
    company_id: str
    site_url: HttpUrl
    company_type: CompanyType = Field(
        default=CompanyType.SPORTBOOK,
        description=(
            "What the company sells. Absent means 'sportbook', so every company "
            "stored before this field existed keeps working unchanged."
        ),
    )

    @model_serializer(mode="wrap")
    def _omit_default_company_type(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, Any]:
        # A sportbook company is serialized without `company_type`. Every consumer
        # validates this row with extra="forbid": if re-saving a sportbook company
        # (the back office writes the full dump) added the key, every service still
        # on an older base-models would fail to load that company. Only lottery
        # companies carry the field, and they need the new models anyway.
        data = handler(self)
        if self.company_type is CompanyType.SPORTBOOK:
            data.pop("company_type", None)
        return data


class LocaleConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    currency: str = Field(min_length=3, max_length=3, description="ISO-4217")
    currency_symbol: str = Field(min_length=1, max_length=3)
    language: str = Field(
        min_length=2, max_length=5, description="IETF BCP 47 e.g., 'en', 'es-MX'"
    )
    country: str = Field(min_length=2, max_length=2, description="ISO-3166-1 alpha-2")
    country_code: str = Field(
        min_length=2, max_length=4, description="Phone prefix e.g., +52"
    )
    time_zone: str
    default_amount: Optional[str] = None
    default_desired_profit: Optional[str] = None
    default_minimum_odds: Optional[str] = None
    minimum_odds_recommended_combo: Optional[str] = None

    @field_validator("currency")
    @classmethod
    def _upper_currency(cls, v: str) -> str:
        return v.upper()

    @field_validator("country")
    @classmethod
    def _upper_country(cls, v: str) -> str:
        return v.upper()

    @field_validator("language")
    @classmethod
    def _lower_lang(cls, v: str) -> str:
        return v.lower()


# Canonical ordering for ``FeaturesConfig.accepted_identifiers``.
#
# Anchored to the declaration order of ``ValidationMethod`` so the ordering has
# exactly one definition in this module and automatically covers any member
# added later. A fixed order matters for two reasons:
#   1. DynamoDB writes stay byte-stable — the same logical config always
#      serializes to the same item, so no spurious writes/diffs.
#   2. Consumers can compare the list with plain ``==`` without sorting first.
_IDENTIFIER_CANONICAL_ORDER = tuple(ValidationMethod)

# Floor used to honour the "never empty" contract of ``accepted_identifiers``
# in the (currently unreachable) case where no identifier can be derived.
# EMAIL matches the module-wide default already used by ``SiteConfig.features``.
_IDENTIFIER_FALLBACK = ValidationMethod.EMAIL

# Deprecation notice for ``FeaturesConfig.validation``.
_VALIDATION_DEPRECATION_MESSAGE = (
    "Use `accepted_identifiers` instead. `validation` holds a single method "
    "and cannot express operators that accept both email and phone."
)


class FeaturesConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    odd_type: OddType
    alias_probabilities: AliasProbabilities = Field(
        default=AliasProbabilities.ODD,
        description="Terminology for displaying odds/probabilities",
    )
    validation: ValidationMethod = Field(
        deprecated=_VALIDATION_DEPRECATION_MESSAGE,
        description=(
            "DEPRECATED — single login identifier for this operator. Kept for "
            "backward compatibility with stored configs; `accepted_identifiers` "
            "is the source of truth."
        ),
    )
    accepted_identifiers: list[ValidationMethod] = Field(
        default_factory=list,
        description=(
            "Login identifiers this operator accepts. Allowed values: 'email' "
            "and 'phone'. Order is not significant and is normalized to a "
            "canonical order. When empty it is derived from the deprecated "
            "`validation` field, so consumers can always read this field as the "
            "source of truth."
        ),
    )
    combos: bool = Field(description="Enable or disable combos in this configuration")
    chatbet_version: Optional[ChatbetVersion] = None
    multigames_response: Optional[bool] = Field(
        description="Enable or disable multi-games response"
    )
    see_in_combo: Optional[bool] = Field(description="Enable or disable combos")
    hour_format: HourFormat = Field(
        default=HourFormat.H24,
        description="Hour display format: '12h' or '24h'",
    )
    skip_pre_auth_validation: Optional[bool] = Field(
        default=False,
        description="Skip validate_user calls before OTP flow (for providers that need a token to validate, e.g. Plannatech)",
    )
    live: Optional[bool] = Field(
        default=False,
        description="Enable or disable live in this configuration",
    )
    whatsapp_detected_login: Optional[bool] = Field(
        default=False,
        description="Enable WhatsApp detected-number login confirm screen (per-company rollout). When False, WhatsApp users keep the type-the-number flow.",
    )
    minimal_buttons: Optional[bool] = Field(
        default=False,
        description="Minimal-buttons / conversational experiment (per-company rollout, Spike CU-86ahdec0v). When True, the agent replies text-first and channel-services renders no navigation buttons (only the bet-summary Confirmar button). When False, the standard button-driven flow is unchanged.",
    )
    dynamic_parlays: Optional[bool] = Field(
        default=None,
        description=(
            "Offer Dynamic Parlays (a combo that still pays with up to N losing legs) on "
            "this company: the frontend asks the operator for the dynamic quote "
            "(`dynamic: true` on the combo quote) and shows the option when the operator "
            "answers it eligible. None or False = never asked, never shown. Only an "
            "operator that implements the dynamic block can have it on."
        ),
    )

    share_bet: Optional[bool] = Field(
        default=None,
        description=(
            "Let people share a placed bet on this company: the receipt offers a share "
            "code (`SB:<code>`) and a code sent to the bot loads that bet. On only together "
            "with `platform_endpoints.bets.get_shared_bet`. None or False = no share button, "
            "codes are not read."
        ),
    )

    @model_serializer(mode="wrap")
    def _drop_unset_dynamic_parlays(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, Any]:
        # Same reason as MoneyLimits._drop_unset_recommendation_limits: a null key
        # written on every save would break services on an older base-models. The key
        # is stored only once an operator sets it (true or false).
        data = handler(self)
        for unset in ("dynamic_parlays", "share_bet"):
            if data.get(unset) is None:
                data.pop(unset, None)
        return data
    suggested_prompts: Optional[bool] = Field(
        default=False,
        description="Offer suggested questions under the bot's answers (per-company rollout, CU-17tmdg7mhkd). The questions come from the company's `suggested_prompts` record, or from the agent's default catalog when there is none.",
    )
    answer_feedback: Optional[bool] = Field(
        default=False,
        description="Ask the user to rate the bot's answers with thumbs up / thumbs down (per-company rollout, CU-17tmdg7mhkd).",
    )
    fixture_range_days: Optional[int] = Field(
        default=7,
        ge=1,
        le=365,
        description=(
            "Window in days for DynamoDB fixture listing queries. "
            "Wider values let long-horizon tournaments (e.g. World Cup) "
            "surface earlier; narrower values keep result sets smaller. "
            "Default 7 preserves legacy behavior."
        ),
    )

    @model_validator(mode="after")
    def _normalize_accepted_identifiers(self) -> "FeaturesConfig":
        """Derive, de-duplicate and canonically order ``accepted_identifiers``.

        Post-conditions guaranteed to consumers:
          * ``accepted_identifiers`` is never empty.
          * It contains no duplicates.
          * It follows ``_IDENTIFIER_CANONICAL_ORDER``, so equal configs compare
            equal and serialize identically.

        This validator NEVER raises. If the deprecated ``validation`` field and
        ``accepted_identifiers`` disagree, the list wins and we only log a
        warning. Rationale: raising here turns a single malformed DynamoDB
        record into a crash at service startup — that exact failure mode already
        took a downstream service down for a week. Divergence is also expected
        to become normal after the planned backfill: an operator accepting both
        identifiers will still carry a single-valued ``validation``, so the two
        fields differing is legitimate data, not an error.
        """
        # Read the raw stored value rather than ``self.validation``: that
        # attribute is deprecated, and touching it here would make every single
        # validation emit a DeprecationWarning — including for callers that
        # never go near the deprecated field.
        legacy = self.__dict__.get("validation")

        declared = self.accepted_identifiers
        if declared:
            source = declared
        elif legacy is not None:
            source = [legacy]
        else:
            source = []

        # Single pass over the canonical order both de-duplicates and sorts.
        normalized = [
            method for method in _IDENTIFIER_CANONICAL_ORDER if method in source
        ]

        if not normalized:
            # Unreachable while ``validation`` is required, but the never-empty
            # guarantee is part of this field's contract, so keep an explicit
            # floor instead of letting an empty list escape to consumers.
            normalized = [_IDENTIFIER_FALLBACK]

        if declared and legacy is not None and legacy not in normalized:
            logger.warning(
                "FeaturesConfig: deprecated 'validation' (%s) is not present in "
                "'accepted_identifiers' (%s); 'accepted_identifiers' wins.",
                getattr(legacy, "value", legacy),
                [method.value for method in normalized],
            )

        # Plain assignment is safe: this model does not enable
        # `validate_assignment`, so it writes through without re-triggering
        # validation (which would recurse into this very validator).
        self.accepted_identifiers = normalized
        return self


class Meta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str = "1.0.0"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ==========================="
# Auth Config
# ==========================="


class AuthConfig(BaseModel):
    """Operator-level authentication configuration.

    Defaults to OTP for backward compatibility with existing operators.
    When ``method == "password"``, ``flow_id`` is required and the
    operator's WhatsApp provider must be ``meta`` (Cloud API). The
    provider compatibility check lives on ``SiteConfig`` because it
    needs access to the sibling ``integrations`` block.
    """

    model_config = ConfigDict(extra="forbid")

    method: Literal["otp", "password"] = Field(
        default="otp",
        description="Auth method: 'otp' (legacy default) or 'password' (WhatsApp Flow form)",
    )
    flow_id: str | None = Field(
        default=None,
        description="Meta WhatsApp Flow ID (required when method='password')",
    )
    forgot_password_url: HttpUrl | None = Field(
        default=None,
        description="Optional forgot-password URL — reserved for Phase 2 (deferred).",
    )
    require_login: bool = Field(
        default=False,
        description=(
            "Require an authenticated session before the bot answers anything. "
            "When False (the default, and every existing operator) auth is only "
            "requested just-in-time at bet confirmation. When True the user is "
            "sent into the login flow on their first message and cannot browse, "
            "bet or chat until the session is active — the login conversation "
            "itself and the registration/support links stay reachable."
        ),
    )


# ==========================="
# Recommendation style
# ==========================="

RecommendationStyleKey = Literal["safe", "balanced", "high_value"]

_MARKETS_DESCRIPTION = (
    "Allowed market types by sport id. A sport that is not listed has no restriction."
)


class SingleBetStyleRules(BaseModel):
    """What a recommendation style allows in a single bet. An unset value means
    the agent's default for that style."""

    model_config = ConfigDict(extra="forbid")
    odds_min: Optional[Decimal] = Field(default=None, description="Lowest odds of a pick.")
    odds_max: Optional[Decimal] = Field(default=None, description="Highest odds of a pick.")
    options_min: Optional[int] = Field(
        default=None, description="Fewest picks offered in one answer."
    )
    options_max: Optional[int] = Field(
        default=None, description="Most picks offered in one answer."
    )
    markets: dict[str, list[str]] = Field(
        default_factory=dict, description=_MARKETS_DESCRIPTION
    )


class ComboStyleRules(BaseModel):
    """What a recommendation style allows in a combo. An unset value means the
    agent's default for that style."""

    model_config = ConfigDict(extra="forbid")
    leg_odds_min: Optional[Decimal] = Field(
        default=None, description="Lowest odds of each selection."
    )
    leg_odds_max: Optional[Decimal] = Field(
        default=None, description="Highest odds of each selection."
    )
    total_odds_min: Optional[Decimal] = Field(
        default=None, description="Lowest total odds of the combo."
    )
    total_odds_max: Optional[Decimal] = Field(
        default=None, description="Highest total odds of the combo."
    )
    legs_min: Optional[int] = Field(default=None, description="Fewest matches in the combo.")
    legs_max: Optional[int] = Field(default=None, description="Most matches in the combo.")
    markets: dict[str, list[str]] = Field(
        default_factory=dict, description=_MARKETS_DESCRIPTION
    )


class RecommendationStyleProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = Field(
        default=True,
        description=(
            "A disabled style is never used, even when the user asks for it. The "
            "first style of a priority list stays active whatever this says."
        ),
    )
    single: SingleBetStyleRules = Field(default_factory=SingleBetStyleRules)
    combo: ComboStyleRules = Field(default_factory=ComboStyleRules)


class RecommendationStyles(BaseModel):
    model_config = ConfigDict(extra="forbid")
    safe: RecommendationStyleProfile = Field(default_factory=RecommendationStyleProfile)
    balanced: RecommendationStyleProfile = Field(
        default_factory=RecommendationStyleProfile
    )
    high_value: RecommendationStyleProfile = Field(
        default_factory=RecommendationStyleProfile
    )


class RecommendationStyleConfig(BaseModel):
    """How the agent recommends bets for this operator (CU-17tmdg7mhxc).

    Ranges are not cross-checked here on purpose: the agent falls back to its own
    default for a missing or inconsistent value, while a validation error would
    make every service fail to load the whole company. The back office validates
    them before saving.
    """

    model_config = ConfigDict(extra="forbid")
    priority_combo: list[RecommendationStyleKey] = Field(
        default_factory=list,
        description="Styles in order of preference for combos. The first one is the default.",
    )
    priority_single: list[RecommendationStyleKey] = Field(
        default_factory=list,
        description="Styles in order of preference for single bets. The first one is the default.",
    )
    styles: RecommendationStyles = Field(default_factory=RecommendationStyles)


# ==========================="
# General Config (no core wrapper)
# ==========================="


class SiteConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = Field(
        default=True,
        description=(
            "Company-level kill switch. When False, channel-services rejects "
            "ALL inbound (Telegram + WhatsApp) for this operator BEFORE "
            "building the orchestrator or calling the LLM. Used to "
            "decommission a client without deleting its config. Defaults True "
            "so existing operators stay live. For a WhatsApp-only switch use "
            "integrations.whatsapp.enabled instead."
        ),
    )
    identity: Identity
    locale: LocaleConfig = Field(
        default_factory=lambda: LocaleConfig(
            currency="USD",
            currency_symbol="$",
            language="en",
            country="US",
            country_code="+1",
            time_zone="UTC",
            default_amount="",
            default_desired_profit="",
            default_minimum_odds="",
            minimum_odds_recommended_combo="",
        )
    )
    features: FeaturesConfig = Field(
        default_factory=lambda: FeaturesConfig(
            odd_type=OddType.DECIMAL,
            alias_probabilities=AliasProbabilities.ODD,
            validation=ValidationMethod.EMAIL,
            accepted_identifiers=[ValidationMethod.EMAIL],
            combos=False,
            chatbet_version=ChatbetVersion.V1,
            multigames_response=False,
            see_in_combo=False,
            hour_format=HourFormat.H24,
            skip_pre_auth_validation=False,
            live=False,
            whatsapp_detected_login=False,
            minimal_buttons=False,
            fixture_range_days=7,
        )
    )
    limits: MoneyLimits = Field(
        default_factory=lambda: MoneyLimits(
            min_bet_amount=Decimal("1.00"), max_bet_amount=Decimal("1000.00")
        )
    )
    test: Optional[TestConfig] = Field(
        default_factory=lambda: TestConfig(
            phone_number="", email="", otp="123456", user_key="testuser"
        )
    )
    session: SessionConfig = Field(
        default_factory=SessionConfig, description="Session configuration settings"
    )
    personality: Optional[PersonalityConfig] = Field(default_factory=PersonalityConfig)
    integrations: Integrations = Field(
        default_factory=lambda: Integrations(
            telegram=TelegramConfig(token=""),
            twilio=TwilioConfig(verify_service_sid="", auth_token="", account_sid=""),
            whatsapp=WhatsAppIntegration(
                enabled=True,
                config=WhapiConfig(api_url="https://placeholder.com", token=""),
            ),
            meilisearch=MeilisearchConfig(
                url="https://placeholder.com",
                token="",
                index=MeilisearchIndexPaths(fixtures="fixtures_index"),
            ),
            bitly=BitlyConfig(
                bitly_url="https://api-ssl.bitly.com/v4",
                access_token="",
                phone_number="",
                initial_message="",
            ),
        )
    )
    api_key: Optional[str] = Field(
        default=None, description="API key for public endpoints"
    )
    auth: AuthConfig = Field(
        default_factory=AuthConfig,
        description=(
            "Operator-level auth configuration. Default factory ⇒ method='otp' so "
            "operators without an explicit auth block keep the legacy OTP path."
        ),
    )
    recommendation_style: Optional[RecommendationStyleConfig] = Field(
        default=None,
        description="Recommendation styles set by the operator. None = the agent's defaults.",
    )

    @model_serializer(mode="wrap")
    def _drop_unset_recommendation_style(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, Any]:
        # Same reason as MoneyLimits._drop_unset_recommendation_limits: a null key
        # written on every save would break services on an older base-models.
        data = handler(self)
        if data.get("recommendation_style") is None:
            data.pop("recommendation_style", None)
        return data

    @model_validator(mode="after")
    def _validate_auth_compatibility(self) -> "SiteConfig":
        """Cross-field validation between ``auth`` and ``integrations``.

        Two rules:
        1. ``auth.method == 'password'`` requires ``auth.flow_id`` to be set
           (Meta WhatsApp Flows cannot be sent without a published flow id).
        2. ``auth.method == 'password'`` is incompatible with WhatsApp
           provider ``whapi`` — Flow messages (``interactive.type='flow'``)
           require Cloud API (``provider='meta'``). Skipped when no
           WhatsApp integration is configured at all.
        """
        if self.auth.method != "password":
            return self

        if self.auth.flow_id is None:
            raise ValueError(
                "auth.method='password' requires auth.flow_id to be set"
            )

        whatsapp = self.integrations.whatsapp if self.integrations else None
        if whatsapp is None:
            # No WhatsApp configured — nothing to validate against.
            return self

        provider = getattr(whatsapp.config, "provider", None)
        if provider == "whapi":
            raise ValueError(
                "auth.method='password' is incompatible with WhatsApp "
                "provider 'whapi' — Flows require WhatsApp Cloud API "
                "(provider='meta')"
            )

        return self

    @classmethod
    def default_factory(cls, site_name: str, company_id: str) -> SiteConfig:
        identity = Identity(
            site_name=site_name, company_id=company_id, site_url="https://default.url"
        )
        return cls(identity=identity)


class SiteConfigDB(SiteConfig):
    PK: Optional[str] = Field(default=None, description="Partition key")
    SK: Optional[str] = Field(default=None, description="Sort key")
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    @classmethod
    def default_factory(cls, site_name: str, company_id: str) -> SiteConfigDB:
        base = SiteConfig.default_factory(site_name, company_id)
        return cls(**base.model_dump(), PK=f"company#{company_id}", SK="site_config")

    def to_dynamodb_item(self) -> dict:
        def serialize(obj: Any) -> Any:
            if isinstance(obj, datetime):
                return obj.isoformat()
            if isinstance(obj, HttpUrl):
                return str(obj)
            if isinstance(obj, Enum):
                return obj.value
            if hasattr(obj, "model_dump"):
                return serialize(obj.model_dump())
            if isinstance(obj, dict):
                return {k: serialize(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [serialize(v) for v in obj]
            return obj  # primitive types

        return serialize(self.model_dump())
