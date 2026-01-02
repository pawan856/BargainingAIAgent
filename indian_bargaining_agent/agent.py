import random
from .config import BargainingConfig, NegotiationState, ResistanceLevel, SellerType
from .strategy import BargainingEngine

class RameshAgent:
    def __init__(self, config: BargainingConfig):
        self.config = config
        self.state = NegotiationState()
        self.engine = BargainingEngine()
        
        initial_offer = self.engine.calculate_opening_offer(self.config)
        self.state.my_last_offer = initial_offer
        self.state.offer_history.append(initial_offer)

    def get_opening_line(self) -> str:
        offer = self.state.my_last_offer
        response = self._mock_llm_response(str(offer), is_start=True)
        self.state.conversation_history.append({'role': 'agent', 'text': response})
        return response

    def respond(self, seller_message: str, seller_price: float) -> str:
        # FIX 1: Deal Acceptance Detection
        # Check if seller accepted the deal
        msg_lower = seller_message.lower().strip()
        acceptance_phrases = [
            "ok", "okay", "theek hai", "thik hai", "done", "le lo", "pack kar do", "pack karu", "le jaao"
        ]
        # "final" is often ambiguous ("final price" vs "deal final"). 
        # If msg is JUST "final" or "done final", it's likely acceptance. 
        # If "final price is 200", it's resistance.
        # Given user instructions, we'll treat strict matches carefully or check context.
        # But for "pack kar do", "theek hai", it's clear.
        
        is_acceptance = False
        if any(phrase in msg_lower for phrase in acceptance_phrases):
             is_acceptance = True
        
        # Special check for "final" to avoid false positives logic like "This is final price"
        # User explicitly asked to include "final". We will trust the override or simplistic measure for now.
        if "final" in msg_lower and len(msg_lower) < 20: 
             is_acceptance = True

        if is_acceptance:
            self.state.is_negotiation_over = True
            self.state.offer_history.append(self.state.my_last_offer) # Confirm last offer
            return "Chalo badhiya. Theek hai, deal done. Laao pack kar do."

        # Check for Re-entry
        is_reentry = False
        if self.state.is_negotiation_over and self.state.has_walked_away:
            # We walked away, but respond() was called -> Seller called back!
            self.state.is_negotiation_over = False # Resume
            is_reentry = True
        
        self.state.round_number += 1
        self.state.seller_last_price = seller_price
        self.state.seller_price_history.append(seller_price)
        self.state.conversation_history.append({'role': 'seller', 'text': seller_message})
        
        # Analyze
        self.state.current_resistance = self.engine.analyze_resistance(seller_message, self.state)
        self.state.detected_seller_type = self.engine.analyze_seller_type(seller_message, self.state)
        
        # Strategy Decision
        if is_reentry:
             # On re-entry, we HOLD our last price initially or move very slightly
             # Usually, we say: "I came back, but price is same."
             decision = str(self.state.my_last_offer) 
        else:
            decision = self.engine.calculate_next_offer(
                self.config, 
                self.state, 
                seller_price
            )
        
        # Update State
        if decision != "WALK AWAY":
            self.state.my_last_offer = float(decision)
            self.state.offer_history.append(self.state.my_last_offer)
        else:
            self.state.is_negotiation_over = True
            self.state.has_walked_away = True # Mark that we walked
            
        # Generate Response
        response_text = self._mock_llm_response(
            decision, 
            seller_msg=seller_message, 
            resistance=self.state.current_resistance,
            seller_type=self.state.detected_seller_type,
            is_reentry=is_reentry
        )
        
        self.state.conversation_history.append({'role': 'agent', 'text': response_text})
        
        return response_text

    def _mock_llm_response(self, price_decision: str, is_start: bool = False, seller_msg: str = "", 
                           resistance: ResistanceLevel = ResistanceLevel.LOW, 
                           seller_type: SellerType = SellerType.UNKNOWN,
                           is_reentry: bool = False) -> str:
        
        if price_decision == "WALK AWAY":
            return "Rehne do bhaisaab. Mere budget se bahar hai. Main chalta hoon."
        
        price = price_decision
        
        # Re-entry Logic (Step 14)
        if is_reentry:
            return f"Haan bhaiya, bolo? Main toh chala gaya tha. Dekho, wapas aaya hoon izzat rakhne ke liye. Rate wahi rahega {price}. Pack karna hai?"

        if is_start:
            return f"Bhaiya, ye {self.config.item_name} kitne ka diya? {self.config.initial_seller_ask} toh bohat zyada hai. {price} laga lo."

        # Compare with previous offer to check if we are "holding" price
        is_holding_price = False
        if len(self.state.offer_history) >= 2:
             # self.state.my_last_offer is the CURRENT one (appended in respond)
             # offer_history[-1] is current, [-2] is previous.
             current_offer_val = self.state.offer_history[-1]
             prev_offer_val = self.state.offer_history[-2]
             if current_offer_val == prev_offer_val:
                 is_holding_price = True

        # Rule 3: High Urgency -> Decisive, not argumentative
        if seller_type == SellerType.URGENT or self.config.urgency == Urgency.HIGH:
             if is_holding_price:
                 return f"Dekho, time mat lagao. {price} final hai. Pack karna hai toh bolo."
             else:
                 return f"Jaldi pack karo. {price} cash abhi nikaal raha hoon."
        
        # Rule 1 & 2: Holding Price -> Emphasize limit, NO pressure to adjust
        if is_holding_price:
            return random.choice([
                f"Bhaisaab, mera budget yahi lock hai. {price} se upar nahi de paunga.",
                f"Isse zyada possible nahi hai mere liye. {price} final samjho.",
                f"Bas yahi last offer hai. {price} done karna hai toh batao."
            ])

        if seller_type == SellerType.EMOTIONAL:
             return f"Main majburi samajhta hoon, par {price} se zyada nahi ho payega."

        if seller_type == SellerType.RIGID or resistance == ResistanceLevel.HIGH:
            # Rule 5: Calm confidence
            return f"Bhaiya, isse zyada mushkil hai. {price} final."

        if seller_type == SellerType.FLEXIBLE:
             return f"Abhi le jaunga, {price} pe hi done kar dete hain."

        # Rule 4 & 5: Standard -> Calm confidence, no "please adjust" if changing price
        templates = [
            f"Likho {price}. Na aapka na mera, baat khatam.",
            f"{price} sahi dam hai. Pack kar do.",
            f"Bhaisaab, {price} theek hai purane customer ke liye."
        ]
        return random.choice(templates)

    def get_confidence_score(self) -> str:
        """Returns the current confidence probability."""
        return self.engine.calculate_confidence(self.config, self.state)
