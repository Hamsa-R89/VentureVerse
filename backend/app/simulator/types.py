"""Typed Decimal data structures for the deterministic VentureVerse simulation engine."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class SimulationConfig:
    """Scenario-level economic and operational parameters."""

    base_fixed_overhead: Decimal = Decimal("65000.00")
    default_average_order_value: Decimal = Decimal("320.00")
    platform_commission_rate: Decimal = Decimal("0.22")
    delivery_fee_per_order: Decimal = Decimal("25.00")
    base_variable_delivery_cost: Decimal = Decimal("38.00")
    min_variable_delivery_cost: Decimal = Decimal("24.00")
    orders_per_active_customer: Decimal = Decimal("2.20")
    total_addressable_orders_per_turn: int = 15000
    delivery_capacity_cost_per_unit: Decimal = Decimal("250.00")
    team_capacity_cost_per_unit: Decimal = Decimal("300.00")
    allow_negative_cash: bool = False

    @classmethod
    def from_dict(cls, config: dict[str, Any] | None) -> "SimulationConfig":
        """Build a SimulationConfig from Scenario.initial_state_config with safe defaults."""
        if not config:
            return cls()
        return cls(
            base_fixed_overhead=Decimal(str(config.get("base_fixed_overhead", "65000.00"))),
            default_average_order_value=Decimal(str(config.get("default_average_order_value", "320.00"))),
            platform_commission_rate=Decimal(str(config.get("platform_commission_rate", "0.22"))),
            delivery_fee_per_order=Decimal(str(config.get("delivery_fee_per_order", "25.00"))),
            base_variable_delivery_cost=Decimal(str(config.get("base_variable_delivery_cost", "38.00"))),
            min_variable_delivery_cost=Decimal(str(config.get("min_variable_delivery_cost", "24.00"))),
            orders_per_active_customer=Decimal(str(config.get("orders_per_active_customer", "2.20"))),
            total_addressable_orders_per_turn=int(config.get("total_addressable_orders_per_turn", 15000)),
            delivery_capacity_cost_per_unit=Decimal(str(config.get("delivery_capacity_cost_per_unit", "250.00"))),
            team_capacity_cost_per_unit=Decimal(str(config.get("team_capacity_cost_per_unit", "300.00"))),
            allow_negative_cash=bool(config.get("allow_negative_cash", False)),
        )


@dataclass(frozen=True)
class SimulationState:
    """Snapshot of business state entering a simulation turn."""

    turn_number: int
    cash_balance: Decimal
    cumulative_revenue: Decimal
    cumulative_expenses: Decimal
    active_customers: int
    total_orders: int
    average_order_value: Decimal
    customer_acquisition_cost: Decimal
    customer_retention_rate: Decimal
    brand_reputation: Decimal
    market_share: Decimal
    delivery_capacity: int
    team_capacity: int
    team_morale: Decimal
    customer_satisfaction: Decimal
    tech_efficiency_score: Decimal


@dataclass(frozen=True)
class TurnDecisionInput:
    """Validated learner decision parameters for a single simulation turn."""

    marketing_spend: Decimal = Decimal("0.00")
    delivery_capacity_investment: Decimal = Decimal("0.00")
    team_investment: Decimal = Decimal("0.00")
    tech_investment: Decimal = Decimal("0.00")
    price_per_order: Decimal = Decimal("320.00")
    discount_percent: Decimal = Decimal("0.00")
    external_acquired_customers: int | None = None
    external_campaign_demand: int | None = None


@dataclass(frozen=True)
class TurnSimulationResult:
    """Complete deterministic outcome produced by simulating one turn."""

    new_turn_number: int
    starting_cash: Decimal
    ending_cash: Decimal
    turn_revenue: Decimal
    fixed_expenses: Decimal
    variable_expenses: Decimal
    operating_expenses: Decimal
    discretionary_spend: Decimal
    total_expenses: Decimal
    net_profit: Decimal
    cumulative_revenue: Decimal
    cumulative_expenses: Decimal
    monthly_burn_rate: Decimal
    marketing_spend: Decimal
    marketing_roi: Decimal
    effective_cac: Decimal
    acquired_customers: int
    retained_customers: int
    new_active_customers: int
    demand_orders: int
    orders_fulfilled: int
    unfulfilled_orders: int
    total_orders: int
    delivery_capacity: int
    team_capacity: int
    fulfilment_rate: Decimal
    delivery_utilization: Decimal
    team_utilization: Decimal
    delivery_performance: Decimal
    customer_satisfaction: Decimal
    customer_retention_rate: Decimal
    brand_reputation: Decimal
    team_morale: Decimal
    market_share: Decimal
    net_average_order_value: Decimal
    tech_efficiency_score: Decimal
    variable_cost_per_order: Decimal

    def to_extra_metrics(self) -> dict[str, Any]:
        """Serialize extended operational and marketing KPIs for JSONB persistence."""
        return {
            "marketing_spend": str(self.marketing_spend),
            "marketing_roi": str(self.marketing_roi),
            "acquired_customers": self.acquired_customers,
            "retained_customers": self.retained_customers,
            "demand_orders": self.demand_orders,
            "orders_fulfilled": self.orders_fulfilled,
            "unfulfilled_orders": self.unfulfilled_orders,
            "delivery_capacity": self.delivery_capacity,
            "team_capacity": self.team_capacity,
            "fulfilment_rate": str(self.fulfilment_rate),
            "delivery_utilization": str(self.delivery_utilization),
            "team_utilization": str(self.team_utilization),
            "delivery_performance": str(self.delivery_performance),
            "customer_satisfaction": str(self.customer_satisfaction),
            "tech_efficiency_score": str(self.tech_efficiency_score),
            "fixed_expenses": str(self.fixed_expenses),
            "variable_expenses": str(self.variable_expenses),
            "operating_expenses": str(self.operating_expenses),
            "discretionary_spend": str(self.discretionary_spend),
            "variable_cost_per_order": str(self.variable_cost_per_order),
        }
