"""Rules engine for user persona identification."""

from typing import List, Dict, Any, Set
from collections import defaultdict

# TODO: Configure rules to read from session state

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

    def evaluate(self, user_stats: Dict[str, Any]) -> bool:
        event_count = user_stats.get("event_count", 0)
        if event_count == 0:
            return False
        dell_clicks = user_stats.get("dell_clicks", 0)
        percentage = (dell_clicks / event_count) * 100

        return percentage >= 80


class HighValueCustomerRule(PersonaRule):
    """Rule: If user clicks at least 5 times on items >2000 euros."""

    def __init__(self):
        super().__init__("high value customer")

    def evaluate(self, user_stats: Dict[str, Any]) -> bool:
        HIGH_VALUE_CLICK_THRESHOLD = 5
        return user_stats.get("high_value_clicks", 0) >= HIGH_VALUE_CLICK_THRESHOLD


class GamerRule(PersonaRule):
    """Rule: If user clicks at least 5 times on items with 'gaming' in description."""

    def __init__(self):
        super().__init__("gamer")

    def evaluate(self, user_stats: Dict[str, Any]) -> bool:
        GAMING_CLICK_THRESHOLD = 5
        return user_stats.get("gaming_clicks", 0) >= GAMING_CLICK_THRESHOLD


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

    # Deprecated? (Engine takes user_stats now)
    def add_event(self, event: Dict[str, Any]) -> None:
        """Add an event for a user session."""
        user_session = event.get("user_session")
        if not user_session:
            return

        self.user_events[user_session].append(event)

    # Deprecated? (Engine takes user_stats now)
    def get_user_events(self, user_session: str) -> List[Dict[str, Any]]:
        """Get all events for a user session."""
        return self.user_events.get(user_session, [])

    def identify_personas(self, user_stats: Dict[str, Any]) -> Set[str]:
        """Identify all personas that match for a user session."""
        personas = set()
        for rule in self.rules:
            if rule.evaluate(user_stats):
                personas.add(rule.persona_name)

        return personas

    # Deprecated? (Replaced by reducer?)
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
