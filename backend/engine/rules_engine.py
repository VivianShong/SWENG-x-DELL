"""Rules engine for user persona identification."""

from typing import List, Dict, Any, Set
from collections import defaultdict


class PersonaRule:
    """Base class for persona identification rules."""

    def __init__(self, persona_name: str):
        self.persona_name = persona_name

    def evaluate(self, events: List[Dict[str, Any]]) -> bool:
        """Evaluate if the rule matches the given events."""
        raise NotImplementedError


class DellLoyalCustomerRule(PersonaRule):
    """Rule: If 80% of user clicks are on Dell products."""

    def __init__(self):
        super().__init__("dell loyal customer")

    def evaluate(self, events: List[Dict[str, Any]]) -> bool:
        if len(events) == 0:
            return False

        dell_count = sum(1 for event in events if event.get("brand", "").lower() == "dell")
        percentage = (dell_count / len(events)) * 100

        return percentage >= 80


class HighValueCustomerRule(PersonaRule):
    """Rule: If user clicks at least 5 times on items >2000 euros."""

    def __init__(self):
        super().__init__("high value customer")

    def evaluate(self, events: List[Dict[str, Any]]) -> bool:
        high_value_clicks = sum(
            1 for event in events
            if event.get("price", 0) > 2000
        )

        return high_value_clicks >= 5


class GamerRule(PersonaRule):
    """Rule: If user clicks at least 5 times on items with 'gaming' in description."""

    def __init__(self):
        super().__init__("gamer")

    def evaluate(self, events: List[Dict[str, Any]]) -> bool:
        gaming_clicks = sum(
            1 for event in events
            if "gaming" in event.get("product_details", {}).get("description", "").lower()
        )

        return gaming_clicks >= 5


class RulesEngine:
    """Rules engine to evaluate user events and determine personas."""

    def __init__(self):
        self.rules: List[PersonaRule] = [
            DellLoyalCustomerRule(),
            HighValueCustomerRule(),
            GamerRule(),
        ]
        # Store events per user session
        self.user_events: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    def add_event(self, event: Dict[str, Any]) -> None:
        """Add an event for a user session."""
        user_session = event.get("user_session")
        if not user_session:
            return

        self.user_events[user_session].append(event)

    def get_user_events(self, user_session: str) -> List[Dict[str, Any]]:
        """Get all events for a user session."""
        return self.user_events.get(user_session, [])

    def identify_personas(self, user_session: str) -> Set[str]:
        """Identify all personas that match for a user session."""
        events = self.get_user_events(user_session)

        personas = set()
        for rule in self.rules:
            if rule.evaluate(events):
                personas.add(rule.persona_name)

        return personas

    def get_user_summary(self, user_session: str) -> Dict[str, Any]:
        """Get a summary of user activity and identified personas."""
        events = self.get_user_events(user_session)
        personas = self.identify_personas(user_session)

        # Calculate statistics
        brand_counts = defaultdict(int)
        category_counts = defaultdict(int)
        total_value = 0
        high_value_count = 0

        for event in events:
            brand = event.get("brand", "unknown")
            brand_counts[brand] += 1

            category = event.get("category_code", "unknown")
            category_counts[category] += 1

            price = event.get("price", 0)
            total_value += price
            if price > 2000:
                high_value_count += 1

        return {
            "user_session": user_session,
            "user_id": events[0].get("user_id") if events else None,
            "total_events": len(events),
            "personas": list(personas),
            "statistics": {
                "brand_distribution": dict(brand_counts),
                "category_distribution": dict(category_counts),
                "total_product_value_viewed": total_value,
                "high_value_products_viewed": high_value_count,
                "average_product_price": total_value / len(events) if events else 0,
            }
        }
