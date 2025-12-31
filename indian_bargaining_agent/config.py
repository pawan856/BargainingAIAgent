from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict

class Urgency(Enum):
    LOW = "chill"
    MEDIUM = "medium"
    HIGH = "high"

class MarketType(Enum):
    LOCAL_STREET = "local_street"
    MALL = "mall"
    ONLINE_CLASSIFIEDS = "online_classifieds"

class ResistanceLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class SellerType(Enum):
    UNKNOWN = "unknown"
    FLEXIBLE = "flexible"
    RIGID = "rigid"
    EMOTIONAL = "emotional"
    URGENT = "urgent"

@dataclass
class BargainingConfig:
    item_name: str
    initial_seller_ask: float
    buyer_target_price: float
    urgency: Urgency
    market_type: MarketType
    seller_behavior: str = "neutral"

@dataclass
class NegotiationState:
    round_number: int = 0
    my_last_offer: float = 0.0
    seller_last_price: float = 0.0
    
    # Quantitative History
    offer_history: List[float] = field(default_factory=list)
    seller_price_history: List[float] = field(default_factory=list)
    
    # Textual History
    conversation_history: List[Dict[str, str]] = field(default_factory=list)
    
    is_negotiation_over: bool = False
    has_walked_away: bool = False  # Track if we previously walked away
    
    current_resistance: ResistanceLevel = ResistanceLevel.LOW
    detected_seller_type: SellerType = SellerType.UNKNOWN
