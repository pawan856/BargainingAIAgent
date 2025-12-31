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

        # Adaptive Responses
        if seller_type == SellerType.URGENT:
             return f"Dekho mujhe bhi jaldi hai. {price} cash abhi deta hoon. Pack karo."
        
        if seller_type == SellerType.EMOTIONAL:
             return f"Main samajhta hoon aapki mehnat, par mera haath bhi tang hai bhai. {price} best hai."

        if seller_type == SellerType.RIGID or resistance == ResistanceLevel.HIGH:
            return f"Aise toh business nahi hoga boss. Thoda toh adjust karo. {price} last dunga."

        if seller_type == SellerType.FLEXIBLE:
             return f"Aap dil ke acche ho, isliye {price} bol raha hoon. Done kar do na."

        templates = [
            f"Arre nahi boss, {price} sahi rate hai. De do.",
            f"Na aapka na mera, {price} done karte hain.",
            f"Bhaisaab, purane customer hain, {price} laga lo na."
        ]
        return random.choice(templates)

    def get_confidence_score(self) -> str:
        """Returns the current confidence probability."""
        return self.engine.calculate_confidence(self.config, self.state)
