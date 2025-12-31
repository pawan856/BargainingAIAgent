from .config import BargainingConfig, NegotiationState, Urgency, MarketType, ResistanceLevel, SellerType

class BargainingEngine:
    def calculate_opening_offer(self, config: BargainingConfig) -> float:
        """
        Calculates the initial low-ball offer based on urgency and market type.
        """
        ratio = 0.45 
        if config.urgency == Urgency.HIGH or config.market_type == MarketType.MALL:
            ratio = 0.75
        elif config.urgency == Urgency.MEDIUM:
            ratio = 0.55
        
        opening_offer = config.initial_seller_ask * ratio
        return self._round_price(opening_offer)

    def analyze_resistance(self, seller_message: str, state: NegotiationState) -> ResistanceLevel:
        """Analyzes seller's text to determine resistance."""
        text = seller_message.lower()
        
        # 1. Immediate Detection
        level = ResistanceLevel.LOW
        if any(w in text for w in ["fixed", "no bargaining", "policy", "store price"]):
            level = ResistanceLevel.HIGH
        elif any(w in text for w in ["last", "final", "cannot", "loss", "margin"]):
            level = ResistanceLevel.MEDIUM
            
        # 2. History Check (Reinforcement)
        # If they said "Final" twice in a row, escalate to HIGH
        if level == ResistanceLevel.MEDIUM:
            # Check previous seller message
            recent_seller_msgs = [m for m in state.conversation_history if m['role'] == 'seller']
            if len(recent_seller_msgs) >= 1:
                last_msg = recent_seller_msgs[-1]['text'].lower()
                if any(w in last_msg for w in ["last", "final", "cannot"]):
                    return ResistanceLevel.HIGH # They are serious.
        
        return level

    def analyze_seller_type(self, seller_message: str, state: NegotiationState) -> SellerType:
        """
        Classifies seller based on text and price movement history.
        """
        text = seller_message.lower()
        
        # 1. Textual Cues
        if any(w in text for w in ["jaldi", "closing", "band", "cash", "abhi"]):
            return SellerType.URGENT
        if any(w in text for w in ["bachche", "family", "pet", "roti", "nuqsan", "loot"]):
            return SellerType.EMOTIONAL
        
        # 2. Price Movement Cues (if history exists)
        if len(state.seller_price_history) >= 2:
            prev_price = state.seller_price_history[-2]
            curr_price = state.seller_price_history[-1]
            drop_percentage = (prev_price - curr_price) / prev_price
            
            if drop_percentage > 0.10: # >10% drop
                return SellerType.FLEXIBLE
            if drop_percentage < 0.02 and drop_percentage >= 0: # Tiny drop
                return SellerType.RIGID

        if state.detected_seller_type != SellerType.UNKNOWN:
             return state.detected_seller_type
             
        return SellerType.UNKNOWN

    def calculate_next_offer(self, config: BargainingConfig, state: NegotiationState, current_seller_price: float) -> str:
        """
        Determines the next counter-offer using advanced logic.
        """
        if current_seller_price <= state.my_last_offer:
            return str(current_seller_price)

        # Strategy A: Rigid/High Resistance -> Jump to Target or Walk
        if state.current_resistance == ResistanceLevel.HIGH or state.detected_seller_type == SellerType.RIGID:
            if state.my_last_offer >= config.buyer_target_price:
                 return "WALK AWAY" # Can't go higher against a wall
            else:
                 return str(config.buyer_target_price) # Last shot
        
        # Strategy B: Urgent -> Hold Price or Tiny Increment
        if state.detected_seller_type == SellerType.URGENT:
             increment_ratio = 0.02 # 2% increment only
             
             if (current_seller_price - state.my_last_offer) < (config.buyer_target_price * 0.1):
                 return str(state.my_last_offer)
        
        # Strategy C: Emotional -> Careful increment
        elif state.detected_seller_type == SellerType.EMOTIONAL:
            increment_ratio = 0.08
            
        else:
            # Standard Flexible / Unknown
            increment_ratio = 0.10 
            if config.urgency == Urgency.HIGH:
                increment_ratio = 0.20
            if state.current_resistance == ResistanceLevel.MEDIUM:
                increment_ratio = 0.05

        # Calculate Increment
        gap = current_seller_price - state.my_last_offer
        increment = gap * increment_ratio
        next_offer = state.my_last_offer + increment
        
        # Cap Logic
        if config.urgency == Urgency.LOW:
            if next_offer > config.buyer_target_price:
                 walk_limit = config.buyer_target_price * 1.2
                 if current_seller_price > walk_limit and state.round_number >= 3:
                     return "WALK AWAY"
                 next_offer = config.buyer_target_price
        else:
            max_limit = config.buyer_target_price * 1.10
            if next_offer > max_limit:
                 if state.round_number > 5: return "WALK AWAY"
                 next_offer = max_limit

        return str(self._round_price(next_offer))

    def _round_price(self, price: float) -> int:
        return int(round(price / 10.0) * 10)

    def calculate_confidence(self, config: BargainingConfig, state: NegotiationState) -> str:
        """
        Calculates the win probability score (0-100%).
        Formula: (GapClosure * 40%) + (Flexibility * 30%) - (UrgencyPenalty) - (ResistancePenalty)
        """
        if state.round_number == 0:
            return "100% (Just started)"
            
        # 1. Gap Closure (40%)
        # How close is SellerLastPrice to BuyerTarget?
        # Ideally, we want SellerPrice <= Target.
        # But for progress, we measure how much they dropped from InitialAsk.
        total_gap = config.initial_seller_ask - config.buyer_target_price
        current_gap = state.seller_last_price - config.buyer_target_price
        
        if total_gap <= 0: total_gap = 1 # Avoid div/0
        
        gap_closed_ratio = 1.0 - (current_gap / total_gap)
        if gap_closed_ratio < 0: gap_closed_ratio = 0
        if gap_closed_ratio > 1: gap_closed_ratio = 1
        
        score_gap = gap_closed_ratio * 40
        
        # 2. Flexibility (30%)
        # Check last 3 moves. Did they drop?
        drops = 0
        history = state.seller_price_history
        if len(history) > 1:
            for i in range(1, min(4, len(history))):
                if history[-i] < history[-(i+1)]:
                    drops += 1
            flex_ratio = drops / (min(4, len(history)) - 1)
        else:
            flex_ratio = 1.0 # Give benefit of doubt initially
            
        score_flex = flex_ratio * 30
        
        # 3. Penalties
        penalty = 0
        if config.urgency == Urgency.HIGH:
            penalty += 15
        
        if state.current_resistance == ResistanceLevel.HIGH:
            penalty += 20
        elif state.current_resistance == ResistanceLevel.MEDIUM:
            penalty += 10
            
        final_score = int(score_gap + score_flex - penalty + 30) # +30 Base optimism
        
        # Clamp
        if final_score > 99: final_score = 99
        if final_score < 5: final_score = 5
        
        if state.is_negotiation_over and not state.has_walked_away:
             # If over and not walked away -> Deal done logic handled in agent? 
             # Or if walked away -> 0%.
             pass
             
        explanation = []
        if gap_closed_ratio > 0.5: explanation.append("Good price movement")
        if state.current_resistance == ResistanceLevel.HIGH: explanation.append("Stubborn seller")
        if config.urgency == Urgency.HIGH: explanation.append("High urgency reduced leverage")
        
        reason = ", ".join(explanation) if explanation else "Standard negotiation"
        
        return f"{final_score}% ({reason})"
