"""Dynamic Parlays per company: the feature flag and the optional endpoint group."""

import pytest
from pydantic import ValidationError

from chatbet_base_models import (
    APIEndpoints,
    APIEndpointsDB,
    ChatbetVersion,
    DynamicParlaysEndpoints,
    FeaturesConfig,
    OddType,
    ValidationMethod,
)

MOCK_URL = "https://mock.example.com"


def _features(**extra) -> FeaturesConfig:
    return FeaturesConfig(
        odd_type=OddType.DECIMAL,
        validation=ValidationMethod.EMAIL,
        combos=True,
        chatbet_version=ChatbetVersion.V2,
        multigames_response=True,
        see_in_combo=True,
        **extra,
    )


class TestDynamicParlaysFlag:
    def test_a_stored_config_without_the_field_is_off(self):
        # GIVEN every company stored before the field existed WHEN loaded THEN off, no migration
        assert _features().dynamic_parlays is None

    def test_off_is_not_written_back(self):
        # GIVEN a company that never set it WHEN re-saved (the back office writes the full
        # dump) THEN the key is absent: a service on an older base-models (extra="forbid")
        # still loads the row
        assert "dynamic_parlays" not in _features().model_dump()
        assert "dynamic_parlays" not in _features().model_dump(mode="json")

    @pytest.mark.parametrize("value", [True, False])
    def test_a_set_value_round_trips(self, value):
        features = _features(dynamic_parlays=value)
        dumped = features.model_dump()
        assert dumped["dynamic_parlays"] is value
        assert FeaturesConfig.model_validate(dumped).dynamic_parlays is value

    def test_the_other_flags_are_untouched_by_the_serializer(self):
        dumped = _features(dynamic_parlays=True).model_dump()
        assert dumped["minimal_buttons"] is False and dumped["combos"] is True


class TestDynamicParlaysEndpoints:
    def test_an_operator_with_routes_of_its_own(self):
        endpoints = APIEndpoints(
            combos={
                "place_combo": {
                    "endpoint": f"{MOCK_URL}/place-combo-bet",
                    "method": "POST",
                }
            },
            dynamic_parlays={
                "get_quote": {
                    "endpoint": f"{MOCK_URL}/dynamic/quote",
                    "method": "POST",
                },
                "place": {"endpoint": f"{MOCK_URL}/dynamic/place", "method": "POST"},
            },
        )
        assert endpoints.dynamic_parlays.get_quote.method == "POST"
        assert endpoints.dynamic_parlays.get_bet is None

    def test_an_operator_on_its_combo_routes_needs_no_group(self):
        # GIVEN platform_endpoints stored before the group existed (every company today)
        endpoints = APIEndpoints.model_validate(
            {
                "combos": {
                    "place_combo": {
                        "endpoint": f"{MOCK_URL}/place-combo-bet",
                        "method": "POST",
                    }
                }
            }
        )
        assert endpoints.dynamic_parlays is None

    def test_unknown_dynamic_parlays_endpoint_is_rejected(self):
        with pytest.raises(ValidationError):
            DynamicParlaysEndpoints(settle={"endpoint": MOCK_URL})

    def test_defaults_have_no_dynamic_parlays_group(self):
        assert APIEndpointsDB.default_factory("x").dynamic_parlays is None
