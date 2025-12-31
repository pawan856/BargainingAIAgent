from indian_bargaining_agent.config import BargainingConfig, Urgency, MarketType
from indian_bargaining_agent.agent import RameshAgent

def run_scenario(scenario_name: str, config: BargainingConfig, seller_moves: list):
    print(f"\n--- SCENARIO: {scenario_name} ---")
    print(f"Item: {config.item_name} | Ask: {config.initial_seller_ask} | Target: {config.buyer_target_price}")
    
    agent = RameshAgent(config)
    
    # 1. Opening Line
    print(f"Ramesh: {agent.get_opening_line()}")
    print(f"[Confidence: {agent.get_confidence_score()}]")
    
    # 2. Simulation Loop
    for move in seller_moves:
        price = move['price']
        msg = move['msg']
        
        print(f"Seller: {msg} (Price: {price})")
        
        # Check if we need to manually trigger re-entry (simulating callback)
        if agent.state.is_negotiation_over and agent.state.has_walked_away:
            print("\n... [Seller calls back] ...")
        
        reply = agent.respond(msg, price)
        print(f"Ramesh: {reply}")
        print(f"[Confidence: {agent.get_confidence_score()}]")
        
        if agent.state.is_negotiation_over and not agent.state.has_walked_away:
            # Deal done or walked away permanently
            break

def main():
    # Scenario 1: The "Urgent" Seller (Mobile Shop)
    config_mobile = BargainingConfig(
        item_name="iPhone 15 Case",
        initial_seller_ask=2000,
        buyer_target_price=1200,
        urgency=Urgency.HIGH,
        market_type=MarketType.MALL
    )
    moves_mobile = [
        {'price': 1800, 'msg': "Okay sir, 1800 de do. Jaldi shop band karni hai."},
        {'price': 1500, 'msg': "Cash hai toh abhi le jao. 1500 final."},
        {'price': 1300, 'msg': "Achha last 1300. Abhi pack karu?"}
    ] 
    run_scenario("Urgent Mobile Accessory Shop", config_mobile, moves_mobile)

    # Scenario 2: The "Rigid" Seller (Walk Away & Re-entry)
    config_furn = BargainingConfig(
        item_name="Wooden Chair",
        initial_seller_ask=4500,
        buyer_target_price=2000,
        urgency=Urgency.LOW,
        market_type=MarketType.LOCAL_STREET
    )
    moves_furn = [
        {'price': 4000, 'msg': "Fixed price hai sir. 4000 se kam nahi hoga."},
        {'price': 3800, 'msg': "Store policy hai. Isse kam nahi."},
        {'price': 3800, 'msg': "Aap time waste kar rahe ho."},
        # Agent should WALK AWAY here.
        # Simulating Callback:
        {'price': 2500, 'msg': "Arre sahab ruko! Chalo 2500 de do. Loss hai mera par le lo."} 
    ] 
    run_scenario("Stubborn Furniture Seller", config_furn, moves_furn)

if __name__ == "__main__":
    main()
