"""
ChatBet Base Models

Reusable Pydantic base models for ChatBet applications.
This package centralizes common data models used across
multiple ChatBet projects.
"""

__version__ = "1.1.0"

import importlib
from typing import Any

# Message Templates
from .message_template import (
    ButtonDestination,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MessageItem,
    OnboardingMessages,
    ValidationMessages,
    RegistrationMessages,
    MenuMessages,
    BetsMessages,
    CombosMessages,
    ErrorMessages,
    ConfirmationMessages,
    LabelMessages,
    EndMessages,
    GuidanceMessages,
    MessageTemplates,
    MessageTemplatesDB,
    LinkItem,
    LinksMessages,
    DEFAULT_ACCOUNT_STATE,
)

# Message Catalog (dynamic message templates)
from .message_catalog import (
    CatalogEntry,
    ClientMessages,
    LegacyConversion,
    MessageCatalog,
    MessageContent,
    legacy_to_client_messages,
)

# Message Destinations (button targets)
from .message_destinations import (
    DestinationCatalog,
    DestinationDef,
    ParamDef,
    RAW_DESTINATION_ID,
    RAW_PARAM_NAME,
    URL_DESTINATION_ID,
    URL_PARAM_NAME,
    RenderedAction,
    callback_candidates,
    find_destination_problems,
    match_destination,
    render_destination,
)

# Message Flow (event -> message routes)
from .message_flow import (
    ClientFlow,
    EventCatalog,
    EventDef,
    find_event_catalog_problems,
    find_flow_problems,
)

# Flow Rules (what the channel code can do, and what may be configured)
from .flow_rules import (
    CapabilityDef,
    ConfigError,
    CopyRequirements,
    FactDef,
    FlowCatalog,
    FlowConfig,
    FlowDef,
    FlowPolicy,
    FlowRef,
    OutcomeDef,
    StepDef,
    StrategyDef,
    catalog_drift,
    catalog_from_registry,
    find_catalog_problems,
    find_policy_problems,
    policy_from_registry,
    render_generated_module,
    required_copy,
    validate_facts,
    validate_policy,
)

# Platform Endpoints
from .platform_endpoints import (
    HTTPMethod,
    Endpoint,
    AuthEndpoints,
    UsersEndpoints,
    SportsEndpoints,
    FixturesEndpoints,
    TournamentsEndpoints,
    OddsEndpoints,
    BetsEndpoints,
    CombosEndpoints,
    MarketsEndpoints,
    SportCatalogEndpoints,
    LotteryEndpoints,
    DynamicParlaysEndpoints,
    APIEndpoints,
    APIEndpointsDB,
)

# Site Configuration
from .site_config_model import (
    OddType,
    ValidationMethod,
    TwilioAuthChannel,
    ChatbetVersion,
    HourFormat,
    AliasProbabilities,
    MoneyLimits,
    TestConfig,
    SessionConfig,
    WhatsAppProvider,
    MeilisearchIndexPaths,
    MeilisearchConfig,
    TwilioConfig,
    TelegramConfig,
    WhapiConfig,
    WhatsAppConfig,
    WhatsAppUnion,
    WhatsAppIntegration,
    WebWidgetKey,
    WebConfig,
    Integrations,
    CompanyType,
    Identity,
    LocaleConfig,
    FeaturesConfig,
    Meta,
    AuthConfig,
    RecommendationStyleConfig,
    SiteConfig,
    SiteConfigDB,
)

# Sportbook Configuration
from .sportbook_config import (
    Competition,
    Region,
    Tournament,
    Betsw3Config,
    DigitainConfig,
    PhoenixBasicAuth,
    PhoenixConfig,
    KambiOffering,
    KambiPlayer,
    KambiConfig,
    PlannatechConfig,
    IsolutionsConfig,
    BetbyConfig,
    VelisportsBasicAuth,
    VelisportsConfig,
    ConfigUnion,
    StakeType,
    SportbookConfig,
    SportbookConfigDB,
    SportsS3Reference,
)

# Lottery Configuration
from .lottery_config import (
    MockLotteryConfig,
    LotteryRules,
    LotteryConfig,
    LotteryConfigDB,
)

# Promotion Configuration
from .promotion_config import (
    PromotionButton,
    PromotionItem,
    PromotionsConfig,
    PromotionsConfigDB,
)

# Tutorial
from .tutorial import (
    TutorialItemDB,
    TutorialsDB,
    TutorialVideo,
    GetTutorialVideosResponse,
    UploadTutorialVideoResponse,
    DeleteTutorialVideoResponse,
)

# Onboarding Questions
from .onboarding_questions import (
    ALLOWED_STORAGE_ROOTS,
    OnboardingPhase,
    OnboardingQuestionItem,
    OnboardingQuestions,
    OnboardingQuestionsDB,
)

__all__ = [
    # Version
    "__version__",
    # Message Templates
    "ButtonDestination",
    "InlineKeyboardButton",
    "InlineKeyboardMarkup",
    "MessageItem",
    "OnboardingMessages",
    "ValidationMessages",
    "RegistrationMessages",
    "MenuMessages",
    "BetsMessages",
    "CombosMessages",
    "ErrorMessages",
    "ConfirmationMessages",
    "LabelMessages",
    "EndMessages",
    "GuidanceMessages",
    "MessageTemplates",
    "MessageTemplatesDB",
    "LinkItem",
    "LinksMessages",
    "DEFAULT_ACCOUNT_STATE",
    # Message Catalog
    "CatalogEntry",
    "ClientMessages",
    "LegacyConversion",
    "MessageCatalog",
    "MessageContent",
    "legacy_to_client_messages",
    # Message Destinations
    "ParamDef",
    "DestinationDef",
    "DestinationCatalog",
    "RenderedAction",
    "render_destination",
    "find_destination_problems",
    "RAW_DESTINATION_ID",
    "URL_DESTINATION_ID",
    "RAW_PARAM_NAME",
    "URL_PARAM_NAME",
    "callback_candidates",
    "match_destination",
    # Message Flow
    "EventDef",
    "EventCatalog",
    "ClientFlow",
    "find_event_catalog_problems",
    "find_flow_problems",
    # Platform Endpoints
    "HTTPMethod",
    "Endpoint",
    "AuthEndpoints",
    "UsersEndpoints",
    "SportsEndpoints",
    "FixturesEndpoints",
    "TournamentsEndpoints",
    "OddsEndpoints",
    "BetsEndpoints",
    "CombosEndpoints",
    "MarketsEndpoints",
    "SportCatalogEndpoints",
    "LotteryEndpoints",
    "DynamicParlaysEndpoints",
    "APIEndpoints",
    "APIEndpointsDB",
    # Site Configuration
    "OddType",
    "ValidationMethod",
    "TwilioAuthChannel",
    "ChatbetVersion",
    "HourFormat",
    "AliasProbabilities",
    "MoneyLimits",
    "TestConfig",
    "SessionConfig",
    "WhatsAppProvider",
    "MeilisearchIndexPaths",
    "MeilisearchConfig",
    "TwilioConfig",
    "TelegramConfig",
    "WhapiConfig",
    "WhatsAppConfig",
    "WhatsAppUnion",
    "WhatsAppIntegration",
    "WebWidgetKey",
    "WebConfig",
    "Integrations",
    "CompanyType",
    "Identity",
    "LocaleConfig",
    "FeaturesConfig",
    "Meta",
    "AuthConfig",
    "RecommendationStyleConfig",
    "SiteConfig",
    "SiteConfigDB",
    # Sportbook Configuration
    "Competition",
    "Region",
    "Tournament",
    "Betsw3Config",
    "DigitainConfig",
    "PhoenixBasicAuth",
    "PhoenixConfig",
    "KambiOffering",
    "KambiPlayer",
    "KambiConfig",
    "PlannatechConfig",
    "IsolutionsConfig",
    "BetbyConfig",
    "VelisportsBasicAuth",
    "VelisportsConfig",
    "ConfigUnion",
    "StakeType",
    "SportbookConfig",
    "SportbookConfigDB",
    "SportsS3Reference",
    # Lottery Configuration
    "MockLotteryConfig",
    "LotteryRules",
    "LotteryConfig",
    "LotteryConfigDB",
    # Promotion Configuration
    "PromotionButton",
    "PromotionItem",
    "PromotionsConfig",
    "PromotionsConfigDB",
    # Tutorial
    "TutorialItemDB",
    "TutorialsDB",
    "TutorialVideo",
    "GetTutorialVideosResponse",
    "UploadTutorialVideoResponse",
    "DeleteTutorialVideoResponse",
    # Onboarding Questions
    "ALLOWED_STORAGE_ROOTS",
    "OnboardingPhase",
    "OnboardingQuestionItem",
    "OnboardingQuestions",
    "OnboardingQuestionsDB",
    # Flow Rules
    "CapabilityDef",
    "ConfigError",
    "CopyRequirements",
    "DEFAULT_FLOW_POLICY",
    "FLOW_CATALOG",
    "FactDef",
    "FlowCatalog",
    "FlowConfig",
    "FlowDef",
    "FlowPolicy",
    "FlowRef",
    "OutcomeDef",
    "StepDef",
    "StrategyDef",
    "catalog_drift",
    "catalog_from_registry",
    "find_catalog_problems",
    "find_policy_problems",
    "policy_from_registry",
    "render_generated_module",
    "required_copy",
    "validate_facts",
    "validate_policy",
]


def __getattr__(name: str) -> Any:
    """Resolve the shipped flow defaults on first use (see ``flow_rules``)."""
    if name in ("DEFAULT_FLOW_POLICY", "FLOW_CATALOG"):
        return getattr(importlib.import_module(".flow_rules", __name__), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
