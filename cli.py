from indian_bargaining_agent.agent import RameshAgent
from indian_bargaining_agent.config import BargainingConfig, Urgency, MarketType

def ask_enum(label, enum_cls):
    values = [e.value for e in enum_cls]
    while True:
        val = input(f"{label} {values}: ").strip().lower()
        for e in enum_cls:
            if e.value == val:
                return e
        print("Invalid input. Try again.")

def ask_float(label):
    while True:
        try:
            return float(input(label))
        except ValueError:
            print("Please enter a number.")

def main():
    print("=" * 45)
    print("  Indian Bargaining AI – CLI Mode")
    print("=" * 45)

    item = input("Item name: ")
    seller_price = ask_float("Seller asking price: ")
    target_price = ask_float("Your target price: ")

    urgency = ask_enum("Urgency", Urgency)
    market = ask_enum("Market type", MarketType)

    config = BargainingConfig(
        item_name=item,
        initial_seller_ask=seller_price,
        buyer_target_price=target_price,
        urgency=urgency,
        market_type=market
    )

    agent = RameshAgent(config)

    print("\n--- AGENT OPENING ---")
    print(agent.get_opening_line())
    print(f"Confidence: {agent.get_confidence_score()}")
    print("\n(Press ENTER after seller responds)")

    current_seller_price = seller_price

    while not agent.state.is_negotiation_over:
        seller_msg = input("\nSeller says: ").strip()

        if seller_msg.lower() in ("q", "quit", "exit"):
            print("Negotiation stopped by user.")
            break

        # Ask seller price only if seller mentions a new number
        price_input = input("Seller quoted price (ENTER if unchanged): ").strip()
        if price_input:
            try:
                current_seller_price = float(price_input)
            except ValueError:
                # FIX 2: Handle non-numeric input (e.g., 'done', 'final')
                # If it looks like acceptance, we'll let the next loop/message handle it, 
                # but we won't crash. We just ignore the price update to be safe.
                pass

        reply = agent.respond(seller_msg, current_seller_price)

        print("\n--- AGENT ---")
        print(reply)
        print(f"Confidence: {agent.get_confidence_score()}")

        # FIX 3: Clean Exit
        if agent.state.is_negotiation_over:
            print("\n=== DEAL CLOSED ===")
            print(f"Final Price: {agent.state.my_last_offer}")
            break

    if not agent.state.is_negotiation_over:
        print("\n=== NEGOTIATION STOPPED ===")

if __name__ == "__main__":
    main()
